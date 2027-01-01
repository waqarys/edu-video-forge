"""Voice stage: decide the source of every narration line and produce 48 kHz mono clips + a manifest.

Precedence per line:  pickup  >  own/camera recording (if the line's mode is own/camera)  >  TTS.
So a TTS-narrated video can carry re-recorded key lines, and an own-voice lesson renders with TTS
placeholders before you have recorded anything (marked `placeholder` in the manifest and review).
"""
from __future__ import annotations

import shutil
from pathlib import Path

import soundfile as sf

from ..util import LOG, read_json, sha, write_json
from . import ingest, tts

SR = 48000


def run(lesson, cfg, work: Path, cache: Path, provider: str | None = None) -> dict:
    from .. import modes
    if modes.no_tts(cfg):
        from . import manual
        return manual.run(lesson, cfg, work)
    if cfg.get("mode") == "assist" and not cfg.get("allow_tts"):
        # assist assembles only YOUR recordings: per-line files, scene files or one take, aligned locally by
        # pauses (no model download). Missing lines stay silent and are flagged, never replaced by TTS.
        from . import manual
        man = manual.run(lesson, cfg, work)
        man["mode"] = "assist"
        write_json(work / "voice" / "manifest.json", man)
        return man
    clips = work / "voice" / "clips"
    clips.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    rec = {}
    for mode in ("own", "camera"):
        rec.update(ingest.ingest(lesson, cfg, work, mode))
    pk = ingest.pickups(lesson, cfg, work)
    man = {"lines": {}, "provider": None}
    engine = None
    lines = lesson.lines
    for i, l in enumerate(lines):
        dst = clips / f"{l.id}.wav"
        if l.id in pk:
            shutil.copy2(pk[l.id]["path"], dst)
            info = {"source": "pickup", **pk[l.id]}
        elif l.voice in ("own", "camera") and l.id in rec:
            shutil.copy2(rec[l.id]["path"], dst)
            info = {"source": l.voice, **rec[l.id]}
        else:
            if engine is None:
                engine = tts.make(cfg, provider)
                man["provider"] = engine.id
            text = tts.speakable(l.say or tts.apply_pronunciation(l.text, cfg.get("pronunciation")))
            key = sha(engine.id, text)
            c = cache / f"{key}.wav"
            if not c.exists():
                prev = lines[i - 1].text if i else ""
                nxt = lines[i + 1].text if i + 1 < len(lines) else ""
                a = tts.trim(engine.say(text, prev, nxt))
                sf.write(c, a, SR)
            shutil.copy2(c, dst)
            info = {"source": "tts", "provider": engine.id, "placeholder": l.voice != "tts"}
        a, sr = sf.read(dst, dtype="float32")
        info["seconds"] = round(len(a) / sr, 3)
        info["path"] = str(dst)
        man["lines"][l.id] = info
    write_json(work / "voice" / "manifest.json", man)
    ph = [k for k, v in man["lines"].items() if v.get("placeholder")]
    LOG.info("voice: %d lines (%d tts, %d recorded, %d pickups, %d placeholders)", len(lines),
             sum(v["source"] == "tts" for v in man["lines"].values()),
             sum(v["source"] in ("own", "camera") for v in man["lines"].values()), len(pk), len(ph))
    return man


def line_secs(man: dict) -> tuple[dict, dict]:
    secs = {k: v["seconds"] for k, v in man["lines"].items()}
    gaps = {k: v["gap"] for k, v in man["lines"].items() if v.get("gap") is not None}
    return secs, gaps


def load(work: Path) -> dict | None:
    return read_json(work / "voice" / "manifest.json")
