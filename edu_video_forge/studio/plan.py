"""Timeline planning: narration line durations -> scene starts/durations, per-scene beats, transitions, chapters.

The plan is the contract between stages: voice produces line durations, visuals render each scene to exactly
`duration + pad` seconds with animations on `beats`, assemble cross-fades scene i into i+1 during the pad so the
narration timeline never shifts.
"""
from __future__ import annotations

import re

from .spec import Lesson

MIN_SCENE = {"title": 5.0, "outro": 8.0, "agenda": 4.0, "quiz": 8.0, "broll": 4.0, "webgl": 6.0, "shader": 6.0}
WPS = {"tts": 2.55, "own": 2.45, "camera": 2.45}   # words/sec estimate before audio exists


def estimate_seconds(text: str, mode: str = "tts") -> float:
    words = len(re.findall(r"\S+", text))
    return round(max(0.8, words / WPS.get(mode, 2.5) + 0.15 * text.count(",")), 3)


def build(lesson: Lesson, cfg: dict, line_secs: dict | None = None, media_secs: dict | None = None,
          line_gaps: dict | None = None) -> dict:
    v = cfg["voice"]
    lead, gap, tail = float(v["lead_in"]), float(v["gap"]), float(v["tail"])
    trans_default = cfg["video"].get("transition", "fade")
    tdur = float(cfg["video"].get("transition_s", 0.45))
    line_secs, media_secs, line_gaps = line_secs or {}, media_secs or {}, line_gaps or {}
    scenes, lines, t = [], [], 0.0
    outro_min = 12.0 if lesson.target == "youtube" else MIN_SCENE["outro"]   # room for YouTube end-screen
    for si, sc in enumerate(lesson.scenes):
        beats, cur, g = [], lead, gap
        for ln in sc.lines:
            d = line_secs.get(ln.id)
            est = d is None
            d = float(d) if d is not None else estimate_seconds(ln.text, ln.voice)
            beats.append({"line": ln.id, "t": round(cur, 3), "d": round(d, 3), "text": ln.text, "estimated": est})
            lines.append({"id": ln.id, "scene": sc.id, "start": round(t + cur, 3), "end": round(t + cur + d, 3),
                          "text": ln.text, "voice": ln.voice})
            g = float(line_gaps.get(ln.id, gap))
            cur += d + g
        narr = (cur - g + tail) if sc.lines else 0.0
        base_min = outro_min if sc.type == "outro" else MIN_SCENE.get(sc.type, 3.0)
        dur = max(narr, base_min, float(sc.data.get("min_seconds", 0)))
        if sc.id in media_secs and sc.data.get("fit", "narration") == "media":
            dur = max(dur, media_secs[sc.id])
        if sc.data.get("seconds"):
            dur = max(narr, float(sc.data["seconds"]))
        last = si == len(lesson.scenes) - 1
        trans = "none" if last else (sc.transition or trans_default)
        scenes.append({"id": sc.id, "type": sc.type, "title": sc.title, "start": round(t, 3), "duration": round(dur, 3),
                       "pad": 0.0 if trans == "none" else tdur, "transition": trans, "beats": beats,
                       "chapter": sc.chapter or chapter_name(sc), "camera": sc.camera, "voice": sc.voice})
        t += dur
    total = round(t, 3)
    for s in scenes:
        s["progress"] = [round(s["start"] / total, 4), round((s["start"] + s["duration"]) / total, 4)]
    return {"lesson": lesson.id, "target": lesson.target, "total": total, "scenes": scenes, "lines": lines,
            "estimated": any(b["estimated"] for s in scenes for b in s["beats"])}


def chapter_name(sc) -> str:
    return {"title": "Intro", "agenda": "What we'll cover", "outro": "What's next", "recap": "Recap"}.get(sc.type, sc.title)


def chapters(plan: dict, min_gap: float = 10.0) -> list[dict]:
    """YouTube chapters: first at 0:00, each >= 10 s, at least 3 to be valid. Merge short scenes into the previous."""
    out = []
    for s in plan["scenes"]:
        if not out:
            out.append({"t": 0.0, "title": s["chapter"]})
        elif s["start"] - out[-1]["t"] >= min_gap and s["chapter"] != out[-1]["title"]:
            out.append({"t": s["start"], "title": s["chapter"]})
    if out and plan["total"] - out[-1]["t"] < min_gap and len(out) > 1:
        out.pop()
    return out
