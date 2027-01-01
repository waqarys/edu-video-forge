"""Manual-mode voice: your own recordings only, aligned without any model download or network.

Inputs in the lesson folder (wav, m4a, mp3, flac, aac, ogg; or the audio track of mp4/mov/mkv):
  voice/lines/<line id>.*    one file per narration line (s03_L02.wav)          -> exact, no alignment needed
  voice/pickups/<line id>.*  same, re-recorded line (wins over everything)
  voice/<scene id>.*         one file per scene, split into its lines at the pauses
  voice/take.*               one long read of the whole script, split at the pauses
  (recordings/ is searched the same way for camera takes; only the audio is used here)

Splitting uses silence detection (ffmpeg silencedetect): if the number of speech segments equals the number of
lines, each segment is one line; otherwise the audio is cut at the longest pauses nearest the word-count
proportions. `voice/alignment.json` can pin exact cuts: {"s03_L01": [start, end], ...} (seconds in that file) or
{"voice/take.wav": {"s03_L01": [start, end]}}.
Lines with no recording become silence of the estimated reading length and are flagged, never replaced by TTS.
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import soundfile as sf

from ..util import LOG, read_json, run
from .ingest import MEDIA, clean, find_media, trim_silence
from .stage import SR


def to_wav(src: Path, dst: Path, cfg) -> Path:
    return clean(src, dst, cfg)


def silence_split(wav: Path, noise_db: float = -38.0, min_sil: float = 0.35) -> tuple[list[tuple[float, float]], float]:
    """Speech segments [(start, end)] and total duration."""
    import subprocess
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(wav), "-af", f"silencedetect=noise={noise_db}dB:d={min_sil}",
                        "-f", "null", "-"], capture_output=True, text=True)
    txt = r.stderr
    dur = float(sf.info(str(wav)).duration)
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", txt)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", txt)]
    sils = []
    for i, s0 in enumerate(starts):
        e0 = ends[i] if i < len(ends) else dur
        sils.append((max(0.0, s0), e0))
    segs, cur = [], 0.0
    for s0, e0 in sils:
        if s0 - cur > 0.05:
            segs.append((cur, s0))
        cur = max(cur, e0)
    if dur - cur > 0.05:
        segs.append((cur, dur))
    return segs or [(0.0, dur)], dur


def _words(t: str) -> int:
    return max(1, len(re.findall(r"\S+", t)))


def split_for_lines(wav: Path, texts: list[str]) -> list[tuple[float, float]]:
    segs, dur = silence_split(wav)
    n = len(texts)
    if n == 0:
        return []
    if len(segs) == n:
        return segs
    if len(segs) > n:
        # merge neighbouring segments across the shortest pauses until n remain
        segs = list(segs)
        while len(segs) > n:
            gaps = [(segs[i + 1][0] - segs[i][1], i) for i in range(len(segs) - 1)]
            _, i = min(gaps)
            segs[i] = (segs[i][0], segs[i + 1][1])
            del segs[i + 1]
        return segs
    # fewer pauses than lines: cut proportionally to word counts, snapping to segment boundaries when close
    w = [_words(t) for t in texts]
    total_w = sum(w)
    start, end = segs[0][0], segs[-1][1]
    span = end - start
    cuts = [start]
    acc = 0
    for k in range(n - 1):
        acc += w[k]
        cuts.append(start + span * acc / total_w)
    cuts.append(end)
    bounds = [s for seg in segs for s in seg]
    for i in range(1, len(cuts) - 1):
        near = min(bounds, key=lambda b: abs(b - cuts[i]))
        if abs(near - cuts[i]) < 0.6 and cuts[i - 1] < near < cuts[-1]:
            cuts[i] = near
    return [(cuts[i], cuts[i + 1]) for i in range(n)]


def _pinned(lesson, src: Path, lines) -> dict:
    a = read_json(lesson.dir / "voice" / "alignment.json", {}) or {}
    rel = f"{src.parent.name}/{src.name}"
    table = a.get(rel, a) if isinstance(a.get(rel), dict) else a
    return {l.id: table[l.id] for l in lines if l.id in table and isinstance(table[l.id], (list, tuple))}


def run(lesson, cfg, work: Path) -> dict:
    clips = work / "voice" / "clips"
    clips.mkdir(parents=True, exist_ok=True)
    clean_dir = work / "voice" / "clean"
    vdir = lesson.dir / "voice"
    folders = [vdir, lesson.dir / "recordings"]
    man = {"lines": {}, "provider": "manual (your recordings)", "mode": "manual"}
    done: dict[str, dict] = {}

    def save(line, audio, info):
        dst = clips / f"{line.id}.wav"
        sf.write(dst, audio, SR)
        info.update({"seconds": round(len(audio) / SR, 3), "path": str(dst)})
        done[line.id] = info

    def cut(src: Path, lines, how: str):
        c = to_wav(src, clean_dir / f"manual_{src.parent.name}_{src.stem}.wav, ".strip(", "), cfg)
        audio, _ = sf.read(c, dtype="float32")
        pinned = _pinned(lesson, src, lines)
        spans = None
        for l in lines:
            if l.id in pinned:
                a, b = [float(x) for x in pinned[l.id][:2]]
                clip = trim_silence(audio[int(a * SR): int(b * SR)])
                save(l, clip, {"source": "manual", "file": f"{src.parent.name}/{src.name}", "align": "pinned",
                               "src_start": a, "src_end": b})
        rest = [l for l in lines if l.id not in pinned]
        if not rest:
            return
        if len(lines) == 1 and not pinned:
            spans = [(0.0, len(audio) / SR)]
        else:
            spans = split_for_lines(c, [l.text for l in rest])
        for l, (a, b) in zip(rest, spans):
            a2 = max(0.0, a - 0.06)
            b2 = min(len(audio) / SR, b + 0.12)
            clip = trim_silence(audio[int(a2 * SR): int(b2 * SR)])
            save(l, clip, {"source": "manual", "file": f"{src.parent.name}/{src.name}", "align": how,
                           "src_start": round(a2, 3), "src_end": round(b2, 3)})

    lines = lesson.lines
    # 1. per-line files
    for l in lines:
        p = None
        for sub in ("pickups", "lines"):
            for folder in folders:
                p = find_media(folder / sub, l.id)
                if p:
                    break
            if p:
                break
        if p:
            cut(p, [l], "per-line")
    # 2. per-scene files
    by_scene: dict[str, list] = {}
    for l in lines:
        by_scene.setdefault(l.scene, []).append(l)
    covered = set()
    for sid, ls in by_scene.items():
        rest = [l for l in ls if l.id not in done]
        if not rest:
            covered.add(sid)
            continue
        for folder in folders:
            p = find_media(folder, sid)
            if p:
                cut(p, rest, "scene-silence")
                covered.add(sid)
                break
    # 3. single take
    rest = [l for l in lines if l.id not in done]
    if rest:
        for folder in folders:
            p = find_media(folder, "take")
            if p:
                cut(p, rest, "take-silence")
                break
    # 4. missing -> silence (flagged)
    missing = []
    for l in lines:
        if l.id in done:
            continue
        from ..plan import estimate_seconds
        secs = estimate_seconds(l.text, "own")
        save(l, np.zeros(int(secs * SR), np.float32), {"source": "missing", "placeholder": True, "missing": True})
        missing.append(l.id)
    man["lines"] = {l.id: done[l.id] for l in lines}
    man["missing"] = missing
    from ..util import write_json
    write_json(work / "voice" / "manifest.json", man)
    if missing:
        LOG.warning("voice (manual): %d line(s) have no recording yet -> silence placeholders: %s. Record them "
                    "(voice/lines/<line id>.wav, voice/<scene>.wav or voice/take.wav) and re-run.", len(missing),
                    ", ".join(missing[:8]))
    LOG.info("voice (manual): %d lines from your recordings, %d missing, no TTS used", len(lines) - len(missing),
             len(missing))
    return man
