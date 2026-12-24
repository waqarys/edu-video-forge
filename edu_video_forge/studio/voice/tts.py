"""Script-driven narration. Providers are tried in cfg.voice.tts_providers order; the first that initialises wins.

  elevenlabs  your cloned voice (ELEVENLABS_API_KEY + ELEVENLABS_VOICE_ID). Best quality; costs credits.
  kokoro      Local Kokoro-82M via kokoro-onnx: CUDA (onnxruntime-gpu) on the RTX laptop, else CPU;
              mlx-audio (Metal) on Apple Silicon.
  edge        Microsoft neural voices via edge-tts (free, online; what `edu-video-forge generate` uses).
  sapi        Windows built-in System.Speech (offline, zero download) — last resort on Windows.
  say         macOS `say` (zero download) — last resort on the Mac.
  espeak      Linux/CI fallback so the whole pipeline renders without any model.
All return mono float32 at 48 kHz.
"""
from __future__ import annotations

import io
import json
import os
import re
import tempfile
import urllib.request
from pathlib import Path

import numpy as np
import soundfile as sf

from ..util import LOG, run, which

SR = 48000


def apply_pronunciation(text: str, table: dict | None) -> str:
    """Replace course glossary keys (BPE, GPT-2, LoRA) before TTS. Longer keys win, so GPT-2 is not split."""
    if not table:
        return text
    for key in sorted(table, key=len, reverse=True):
        spoken = str(table[key]).strip()
        if not spoken:
            continue
        text = re.sub(rf"(?<!\w){re.escape(str(key))}(?!\w)", spoken, text)
    return text


def speakable(text: str) -> str:
    """Make code-ish narration pronounceable: O(n²) -> 'order n squared', != -> 'not equal', etc."""
    t = text
    t = re.sub(r"O\(n²\)|O\(n\^2\)", "order n squared", t)
    t = re.sub(r"O\(n log n\)", "order n log n", t)
    t = re.sub(r"O\((\w+)\)", r"order \1", t)
    for a, b in (("²", " squared"), ("!=", " not equal to "), ("==", " equals "), ("->", " to "), ("→", " to "),
                 ("&&", " and "), ("||", " or "), ("—", ", "), ("…", "..."), ("e.g.", "for example"), ("i.e.", "that is")):
        t = t.replace(a, b)
    return " ".join(t.split())


def to48k(a: np.ndarray, sr: int) -> np.ndarray:
    if sr == SR:
        return a.astype(np.float32)
    n = int(round(len(a) * SR / sr))
    x = np.linspace(0, len(a) - 1, n)
    return np.interp(x, np.arange(len(a)), a).astype(np.float32)


def trim(a: np.ndarray, thr: float = 0.008, pad: float = 0.04) -> np.ndarray:
    idx = np.where(np.abs(a) > thr)[0]
    if not len(idx):
        return a
    p = int(pad * SR)
    return a[max(0, idx[0] - p): idx[-1] + p]


class ElevenLabs:
    name = "elevenlabs"

    def __init__(self, cfg):
        self.key = os.environ.get("ELEVENLABS_API_KEY")
        self.voice = os.environ.get("ELEVENLABS_VOICE_ID") or cfg["voice"].get("elevenlabs_voice_id")
        if not (self.key and self.voice):
            raise RuntimeError("ELEVENLABS_API_KEY / ELEVENLABS_VOICE_ID not set")
        self.model = cfg["voice"].get("elevenlabs_model", "eleven_multilingual_v2")
        self.settings = cfg["voice"].get("elevenlabs_settings") or {"stability": 0.45, "similarity_boost": 0.85,
                                                                     "style": 0.15, "use_speaker_boost": True}
        self.id = f"{self.name}:{self.voice}:{self.model}"

    def say(self, text: str, prev: str = "", nxt: str = "") -> np.ndarray:
        body = {"text": text, "model_id": self.model, "voice_settings": self.settings}
        if prev:
            body["previous_text"] = prev        # prosody continuity across line-by-line synthesis
        if nxt:
            body["next_text"] = nxt
        req = urllib.request.Request(
            f"https://api.elevenlabs.io/v1/text-to-speech/{self.voice}?output_format=pcm_44100",
            data=json.dumps(body).encode(), headers={"xi-api-key": self.key, "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=120) as r:
            pcm = np.frombuffer(r.read(), dtype="<i2").astype(np.float32) / 32768
        return to48k(pcm, 44100)


class Kokoro:
    name = "kokoro"

    def __init__(self, cfg):
        v = cfg["voice"]
        self.voice, self.speed = v.get("kokoro_voice", "am_michael"), float(v.get("kokoro_speed", 1.0))
        self.backend = None
        try:                                             # Apple Silicon: mlx-audio on Metal
            import platform
            if platform.system() != "Darwin":
                raise ImportError("mlx is Apple-Silicon only")
            from mlx_audio.tts.utils import load_model
            self.model = load_model(v.get("kokoro_mlx_model", "prince-canuma/Kokoro-82M"))
            self.backend = "mlx"
        except Exception:
            import logging
            logging.getLogger("kokoro_onnx").setLevel(logging.ERROR)
            from kokoro_onnx import Kokoro as K
            d = kokoro_dir()
            m, vb = d / "kokoro-v1.0.onnx", d / "voices-v1.0.bin"
            if not (m.exists() and vb.exists()):
                raise RuntimeError(f"kokoro-onnx model files missing in {d} (run scripts/fetch_models.ps1 / .sh)")
            want = v.get("kokoro_device", "auto")
            from ..gpu import ort_cuda
            if want in ("auto", "cuda") and ort_cuda():
                import onnxruntime as ort
                sess = ort.InferenceSession(str(m), providers=["CUDAExecutionProvider", "CPUExecutionProvider"])
                self.model = K.from_session(sess, str(vb))
                self.backend = "onnx-cuda"
            else:
                if want == "cuda":
                    LOG.warning("kokoro_device: cuda requested but onnxruntime has no CUDAExecutionProvider; using CPU")
                self.model = K(str(m), str(vb))
                self.backend = "onnx-cpu"
        self.id = f"{self.name}:{self.backend}:{self.voice}:{self.speed}"

    def say(self, text: str, prev: str = "", nxt: str = "") -> np.ndarray:
        if self.backend == "mlx":
            parts = [np.asarray(r.audio, dtype=np.float32).reshape(-1)
                     for r in self.model.generate(text=text, voice=self.voice, speed=self.speed, lang_code="a", verbose=False)]
            return to48k(np.concatenate(parts) if parts else np.zeros(0, np.float32), 24000)
        a, sr = self.model.create(text, voice=self.voice, speed=self.speed, lang="en-us")
        return to48k(np.asarray(a, np.float32), sr)


def kokoro_dir() -> Path:
    if os.environ.get("KOKORO_DIR"):
        return Path(os.environ["KOKORO_DIR"]).expanduser()
    for c in ("~/.cache/edu-video-forge/kokoro", "~/.cache/edu-mac-forge/kokoro"):
        if (Path(c).expanduser() / "kokoro-v1.0.onnx").exists():
            return Path(c).expanduser()
    return Path("~/.cache/edu-video-forge/kokoro").expanduser()


class Edge:
    """edge-tts (already a core dependency of edu-video-forge). Online, free, decent neural voices."""
    name = "edge"

    def __init__(self, cfg):
        import importlib.util
        if not importlib.util.find_spec("edge_tts"):
            raise RuntimeError("edge-tts not installed")
        self.voice = cfg["voice"].get("edge_voice", "en-US-AndrewNeural")
        self.id = f"edge:{self.voice}"
        self.say("Test.")                                 # fail fast when offline so the chain moves on

    def say(self, text: str, prev: str = "", nxt: str = "") -> np.ndarray:
        import asyncio

        import edge_tts
        with tempfile.TemporaryDirectory() as d:
            mp3, wav = Path(d) / "e.mp3", Path(d) / "e.wav"
            asyncio.run(edge_tts.Communicate(text, self.voice).save(str(mp3)))
            run(["ffmpeg", "-y", "-v", "error", "-i", mp3, "-ac", "1", "-ar", str(SR), wav])
            a, _ = sf.read(wav, dtype="float32")
        return a


class Sapi:
    """Windows System.Speech via PowerShell: offline and always present on Windows 10/11."""
    name = "sapi"

    def __init__(self, cfg):
        import platform
        if platform.system() != "Windows" or not (which("powershell") or which("pwsh")):
            raise RuntimeError("not Windows")
        self.ps = which("powershell") or which("pwsh")
        self.voice = cfg["voice"].get("sapi_voice", "")          # e.g. "Microsoft David Desktop"; blank = default
        self.id = f"sapi:{self.voice or 'default'}"

    def say(self, text: str, prev: str = "", nxt: str = "") -> np.ndarray:
        with tempfile.TemporaryDirectory() as d:
            wav, out, txt = Path(d) / "s.wav", Path(d) / "o.wav", Path(d) / "t.txt"
            txt.write_text(text, encoding="utf-8")
            sel = f"$s.SelectVoice('{self.voice}');" if self.voice else ""
            ps = ("Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
                  f"{sel}$s.SetOutputToWaveFile('{wav}'); $s.Speak([IO.File]::ReadAllText('{txt}')); $s.Dispose()")
            run([self.ps, "-NoProfile", "-NonInteractive", "-Command", ps])
            run(["ffmpeg", "-y", "-v", "error", "-i", wav, "-ac", "1", "-ar", str(SR), out])
            a, _ = sf.read(out, dtype="float32")
        return a


class MacSay:
    name = "say"

    def __init__(self, cfg):
        if not which("say"):
            raise RuntimeError("not macOS")
        self.voice = cfg["voice"].get("say_voice", "Daniel")
        self.id = f"say:{self.voice}"

    def say(self, text: str, prev: str = "", nxt: str = "") -> np.ndarray:
        with tempfile.TemporaryDirectory() as d:
            aiff, wav = Path(d) / "s.aiff", Path(d) / "s.wav"
            run(["say", "-v", self.voice, "-o", aiff, text])
            run(["ffmpeg", "-y", "-v", "error", "-i", aiff, "-ac", "1", "-ar", str(SR), wav])
            a, _ = sf.read(wav, dtype="float32")
        return a


class Espeak:
    name = "espeak"

    def __init__(self, cfg):
        if not which("espeak-ng"):
            raise RuntimeError("espeak-ng missing")
        self.id = "espeak"

    def say(self, text: str, prev: str = "", nxt: str = "") -> np.ndarray:
        with tempfile.TemporaryDirectory() as d:
            wav, out = Path(d) / "e.wav", Path(d) / "o.wav"
            run(["espeak-ng", "-v", "en-us", "-s", "160", "-w", wav, text])
            run(["ffmpeg", "-y", "-v", "error", "-i", wav, "-ac", "1", "-ar", str(SR), out])
            a, _ = sf.read(out, dtype="float32")
        return a


PROVIDERS = {"elevenlabs": ElevenLabs, "kokoro": Kokoro, "edge": Edge, "sapi": Sapi, "say": MacSay, "espeak": Espeak}


def make(cfg, only: str | None = None):
    order = [only] if only else cfg["voice"].get("tts_providers", list(PROVIDERS))
    errs = []
    for name in order:
        try:
            p = PROVIDERS[name](cfg)
            LOG.info("tts provider: %s", p.id)
            return p
        except Exception as e:
            errs.append(f"{name}: {e}")
    raise RuntimeError("no TTS provider available: " + "; ".join(errs))
