"""Own-voice and camera ingest: clean, align to the script with whisper (faster-whisper CUDA on Windows, mlx on the Mac), cut per-line clips.

Adapted from waqarys/eduvid-pipeline-mac voice/ingest.py (clean chain, line matching, pickups), extended with
camera takes (video kept in sync) and per-line pickups for any voice mode.

Lesson folder inputs (any container ffmpeg reads: wav m4a aiff caf mp3 flac mov mp4 mkv):
  voice/take.*              own voice, one long read of the whole script (auto-split by alignment)
  voice/<scene>.*           own voice per scene (wins over take for that scene)
  recordings/take.*         camera (OBS) — one long take, face + voice
  recordings/<scene>.*      camera per scene
  voice/pickups/<line id>.* single-line re-record (e.g. s04_L02.wav); wins over everything, works for TTS lines too
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import soundfile as sf

from ..util import LOG, run, write_json
from . import align as A

MEDIA = {".wav", ".m4a", ".aif", ".aiff", ".mp3", ".flac", ".mov", ".mp4", ".mkv", ".caf"}
SR = 48000


def clean_chain(cfg) -> str:
    v = cfg.get("voice_clean", {})
    return ",".join([f"highpass=f={v.get('highpass', 75)}", f"afftdn=nf={v.get('denoise_nf', -28)}:tn=1",
                     f"deesser=i={v.get('deess', 0.3)}",
                     "acompressor=threshold=-21dB:ratio=2.5:attack=8:release=140:makeup=2",
                     "loudnorm=I=-18:TP=-2:LRA=9"])


def clean(src: Path, dst: Path, cfg) -> Path:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists() or dst.stat().st_mtime < src.stat().st_mtime:
        run(["ffmpeg", "-y", "-v", "error", "-i", src, "-vn", "-af", clean_chain(cfg), "-ac", "1", "-ar", str(SR), dst])
    return dst


def trim_silence(a: np.ndarray, floor_db: float = -42.0, pad_s: float = 0.05) -> np.ndarray:
    win = int(0.01 * SR)
    n = len(a) // win
    if n < 3:
        return a
    rms = np.sqrt((a[: n * win].reshape(n, win) ** 2).mean(1) + 1e-12)
    db = 20 * np.log10(rms + 1e-12)
    on = np.where(db > max(floor_db, db.max() - 35))[0]
    if not len(on):
        return a
    pad = int(pad_s * SR)
    return a[max(0, on[0] * win - pad): min(len(a), (on[-1] + 1) * win + pad)]


def find_media(folder: Path, stem: str) -> Path | None:
    if not folder.exists():
        return None
    for p in sorted(folder.glob(f"{stem}.*")):
        if p.suffix.lower() in MEDIA:
            return p
    return None


def _asr(cfg):
    from ..gpu import asr_device
    A._CPU_MODEL = cfg["asr"].get("model") or cfg["asr"].get("cpu_model", "small.en")
    A._DEVICE = asr_device(cfg)
    LOG.info("asr: %s", "mlx-whisper (Metal)" if A.available() == "mlx" else f"faster-whisper {A._CPU_MODEL} on {A._DEVICE[0]}/{A._DEVICE[1]}")
    return (cfg["asr"]["mlx_model"], cfg["asr"].get("language", "en"))


def ingest(lesson, cfg, work: Path, mode: str) -> dict:
    """mode 'own' (voice/) or 'camera' (recordings/). Returns {line_id: info} and writes clips to work/voice/<mode>/."""
    folder = lesson.dir / ("voice" if mode == "own" else "recordings")
    lines = [l for l in lesson.lines if l.voice == mode]
    if not lines or not folder.exists():
        return {}
    if not A.available():
        LOG.warning("%s recordings found but no ASR (mlx-whisper / faster-whisper) installed; using TTS placeholders", mode)
        return {}
    model, lang = _asr(cfg)
    out_dir = work / "voice" / mode
    out_dir.mkdir(parents=True, exist_ok=True)
    by_scene: dict[str, list] = {}
    for l in lines:
        by_scene.setdefault(l.scene, []).append(l)
    sources, covered = [], set()
    for sid, ls in by_scene.items():
        p = find_media(folder, sid)
        if p:
            sources.append((p, ls))
            covered.add(sid)
    take = find_media(folder, "take")
    rest = [l for l in lines if l.scene not in covered]
    if take and rest:
        sources.append((take, rest))
    res: dict = {}
    for src, ls in sources:
        c = clean(src, work / "voice" / "clean" / f"{mode}_{src.stem}.wav", cfg)
        words = A.word_list(A.transcribe(c, model, lang))
        spans = A.match_lines(words, [l.text for l in ls])
        audio, _ = sf.read(c, dtype="float32")
        total = len(audio) / SR
        for k, (l, sp) in enumerate(zip(ls, spans)):
            if not sp:
                continue
            prev_end = spans[k - 1]["end"] if k and spans[k - 1] else 0.0
            nxt = next((s for s in spans[k + 1:] if s), None)
            nxt_start = nxt["start"] if nxt else total
            a = max(prev_end, sp["start"] - 0.08)
            if mode == "camera" and nxt and ls[k + 1].scene == l.scene and spans[k + 1]:
                b = max(a + 0.1, nxt_start - 0.08)        # keep the natural pause: clips butt-join, video stays in sync
                gap = 0.0
            else:
                b = min(nxt_start, sp["end"] + 0.18)
                gap = None
            clip = audio[int(a * SR): int(b * SR)]
            if mode == "own":
                clip = trim_silence(clip)
            path = out_dir / f"{l.id}.wav"
            sf.write(path, clip, SR)
            res[l.id] = {"file": f"{folder.name}/{src.name}", "path": str(path), "src_start": round(a, 3),
                         "src_end": round(b, 3), "coverage": sp["coverage"], "gap": gap,
                         "video": str(src) if mode == "camera" and src.suffix.lower() in {".mov", ".mp4", ".mkv"} else None}
    missing = [l.id for l in lines if l.id not in res]
    if missing:
        LOG.warning("%s: %d lines not found in recordings (TTS placeholder used): %s", mode, len(missing), missing)
    return res


def pickups(lesson, cfg, work: Path) -> dict:
    pk = lesson.dir / "voice" / "pickups"
    res: dict = {}
    if not pk.exists():
        return res
    out_dir = work / "voice" / "pickups"
    out_dir.mkdir(parents=True, exist_ok=True)
    model, lang = _asr(cfg)
    for l in lesson.lines:
        p = find_media(pk, l.id)
        if not p:
            continue
        c = clean(p, work / "voice" / "clean" / f"pickup_{l.id}.wav", cfg)
        audio, _ = sf.read(c, dtype="float32")
        info = {"file": f"voice/pickups/{p.name}"}
        if A.available():
            r = A.transcribe(c, model, lang)
            w = A.word_list(r)
            if w:
                audio = audio[int(max(0, w[0]["start"] - 0.08) * SR): int(min(len(audio) / SR, w[-1]["end"] + 0.18) * SR)]
            info["wer"] = round(A.wer(l.text, r.get("text", "")), 3)
        audio = trim_silence(audio)
        path = out_dir / f"{l.id}.wav"
        sf.write(path, audio, SR)
        info["path"] = str(path)
        res[l.id] = info
    return res
