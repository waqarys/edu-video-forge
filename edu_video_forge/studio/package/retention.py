"""Retention engineering for the CapCut edit pass: timeline markers, a cue-track SRT and export presets, so the
hand edit takes ~10 minutes instead of an hour.

export/<lesson>/edit/
  capcut/markers.csv         time, kind, label, what to do  (hook, chapters, pattern interrupts, quiz countdowns,
                             B-roll / SFX cues, CTA); open beside CapCut, or import into Resolve as markers
  capcut/markers.srt         the same cues as captions: CapCut > Text > Local captions > Import, on its own track,
                             so every cue sits on the timeline at the right time; delete that track before export
  capcut/RETENTION.md        the 10-minute edit recipe for this lesson
  capcut/export_presets.json YouTube long-form 1080p30/60, 4K, Shorts 1080x1920
  retention.json             machine-readable plan (+ hook check)
"""
from __future__ import annotations

import csv
from pathlib import Path

from ..util import fmt_ts, write_json

HOOK_WINDOW = 15.0
COUNTDOWN_S = 5

EXPORT_PRESETS = {
    "youtube_1080p30": {"resolution": "1920x1080", "fps": 30, "codec": "H.264", "bitrate": "High (12-16 Mbps)", "format": "mp4"},
    "youtube_1080p60": {"resolution": "1920x1080", "fps": 60, "codec": "H.264", "bitrate": "High (16-24 Mbps)", "format": "mp4",
                        "use_for": "shader / WebGL / Manim-heavy lessons: smoother motion"},
    "youtube_4k": {"resolution": "3840x2160", "fps": 30, "codec": "HEVC", "bitrate": "Recommended (35-45 Mbps)", "format": "mp4"},
    "shorts_vertical": {"resolution": "1080x1920", "fps": 30, "codec": "H.264", "bitrate": "High", "format": "mp4",
                        "max_seconds": 60, "note": "1-2 per long video; end card 'Full lesson linked'; never add to the course playlist"},
}

SFX = {"switch": "whoosh (soft, -18 dB)", "quiz": "tick-tock countdown + ding on reveal", "chapter": "riser / page-turn",
       "insert": "pop", "cta": "chime"}


def hook_check(plan: dict) -> dict:
    """The first 15 s must deliver the question/promise: flag long logo stings / title cards up front."""
    intro_types = {"blender", "title", "agenda"}
    t, slow = 0.0, []
    for s in plan["scenes"]:
        if s["type"] not in intro_types or t >= HOOK_WINDOW:
            break
        slow.append(s["id"])
        t = s["start"] + s["duration"]
    content_at = round(t, 2)
    face = any(s["type"] == "facecam" and s["start"] < HOOK_WINDOW for s in plan["scenes"])
    ok = content_at <= HOOK_WINDOW or face
    return {"content_starts_at": content_at, "face_in_hook": face, "ok": ok,
            "note": "hook OK" if ok else f"content starts at {content_at:.0f}s after {', '.join(slow)}: trim the sting/title "
                                         "or open on the human hook"}


def markers(lesson, plan: dict, chapters: list[dict], cfg: dict | None = None, index: dict | None = None) -> list[dict]:
    from ..visuals import mixer
    segs = mixer.timeline(lesson, plan, index)
    out = [{"t": 0.0, "kind": "hook", "label": "HOOK 0-15s", "note": "question + promise in the first sentence; face or the "
            "most striking visual; no logo longer than 3 s", "sfx": ""}]
    for ch in chapters:
        if ch["t"] > 0:
            out.append({"t": ch["t"], "kind": "chapter", "label": f"CHAPTER {ch['title']}",
                        "note": "1.5 s chapter title card (Text > template) + lower-third", "sfx": SFX["chapter"]})
    for i in mixer.interrupts(segs, cfg):
        if i["kind"] == "switch":
            out.append({"t": i["t"], "kind": "switch", "label": "SWITCH", "note": "engine/layout change: 6-frame zoom punch-in",
                        "sfx": SFX["switch"]})
        else:
            out.append({"t": i["t"], "kind": "insert", "label": f"INSERT {i['engine'].upper()}", "note": i["note"], "sfx": SFX["insert"]})
    for s in plan["scenes"]:
        if s["type"] == "quiz":
            out.append({"t": s["start"], "kind": "quiz", "label": f"QUIZ {COUNTDOWN_S}s COUNTDOWN",
                        "note": "on-screen countdown sticker + 'pause the video' text", "sfx": SFX["quiz"]})
        if s["type"] in ("broll", "blender"):
            out.append({"t": s["start"], "kind": "broll", "label": "B-ROLL", "note": "let the 3D/B-roll breathe; music up 3 dB",
                        "sfx": ""})
        if s["type"] == "outro":
            out.append({"t": s["start"], "kind": "cta", "label": "CTA", "note": "worksheet link + subscribe end screen "
                        "(last 20 s)", "sfx": SFX["cta"]})
    chapter_ts = [m["t"] for m in out if m["kind"] == "chapter"]
    out = [m for m in out if not (m["kind"] == "switch" and any(abs(m["t"] - t) < 0.5 for t in chapter_ts))]  # chapter cue covers it
    out.sort(key=lambda m: (m["t"], m["kind"] != "hook"))
    dedup, seen = [], set()
    for m in out:
        key = (round(m["t"], 1), m["kind"])
        if key not in seen:
            seen.add(key)
            dedup.append({**m, "t": round(m["t"], 2), "tc": fmt_ts(m["t"])})
    return dedup


def srt(ms: list[dict], total: float, hold: float = 2.5) -> str:
    out = []
    for k, m in enumerate(ms, 1):
        end = min(total, m["t"] + hold)
        out += [str(k), f"{fmt_ts(m['t'], srt=True)} --> {fmt_ts(max(end, m['t'] + 0.5), srt=True)}", f"[{m['label']}] {m['note']}", ""]
    return "\n".join(out)


def recipe(lesson, ms: list[dict], hook: dict) -> str:
    n = {k: sum(m["kind"] == k for m in ms) for k in ("chapter", "switch", "insert", "quiz", "cta")}
    lines = [f"# 10-minute CapCut retention pass — {lesson.title}", "",
             "1. Import this folder, drop NN_*.mp4 on the main track in order, voice WAVs under them (see README.txt).",
             "2. Text > Local captions > Import **markers.srt** on a separate track: every cue below appears on the timeline.",
             f"3. Hook (0-15 s): {hook['note']}. If you recorded the OBS hook (recording/human_hooks.md), put it first.",
             f"4. Chapters ({n['chapter']}): add the chapter title card + riser at each CHAPTER cue.",
             f"5. Pattern interrupts: {n['switch']} switches (6-frame zoom + whoosh) and {n['insert']} INSERT cue(s): drop the "
             "camera pop-in / WebGL / Blender clip there (5-10 s).",
             f"6. Quizzes ({n['quiz']}): countdown sticker + 'pause the video' text; ding on the reveal.",
             "7. Outro: worksheet CTA lower-third + end screen in the last 20 s.",
             "8. Delete the markers caption track, keep the real captions.srt track, export with the youtube_1080p30 (or "
             "1080p60 for shader/WebGL-heavy lessons) preset from export_presets.json.",
             "9. Record the pass: `evf ypp <lesson> --signoff \"10-min CapCut pass\"` (YPP human sign-off).", "",
             "| time | cue | what | sfx |", "|---|---|---|---|"]
    lines += [f"| {m['tc']} | {m['label']} | {m['note']} | {m['sfx']} |" for m in ms]
    return "\n".join(lines) + "\n"


def write(lesson, plan: dict, chapters: list[dict], edit_dir: Path, cfg: dict | None = None, index: dict | None = None) -> dict:
    cap = Path(edit_dir) / "capcut"
    cap.mkdir(parents=True, exist_ok=True)
    ms = markers(lesson, plan, chapters, cfg, index)
    hook = hook_check(plan)
    with open(cap / "markers.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["timecode", "seconds", "kind", "label", "note", "sfx"])
        for m in ms:
            w.writerow([m["tc"], m["t"], m["kind"], m["label"], m["note"], m["sfx"]])
    (cap / "markers.srt").write_text(srt(ms, plan["total"]), encoding="utf-8")
    (cap / "RETENTION.md").write_text(recipe(lesson, ms, hook), encoding="utf-8")
    write_json(cap / "export_presets.json", EXPORT_PRESETS)
    res = {"markers": ms, "hook": hook, "counts": {k: sum(m["kind"] == k for m in ms) for k in sorted({m["kind"] for m in ms})}}
    write_json(Path(edit_dir) / "retention.json", res)
    return res
