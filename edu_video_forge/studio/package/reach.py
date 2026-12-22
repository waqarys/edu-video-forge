"""Reach & growth packaging: search-led titles, description, thumbnail brief and a 1-2 Shorts plan per long video.
Grounded in the Fun Skill Builders playbook (docs/REACH_PLAYBOOK.md): 15-60 min flagships (Complete Chapter / Full
Course / Olympiad Sample Papers), high-CTR distinct thumbnails, chapters, companion worksheets, Shorts that point
to the full lesson and stay out of course playlists.

Writes export/reach.md + export/reach.json during `evf package`.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from ..util import fmt_ts, write_json

FORMAT_LABEL = {"complete-chapter": "Complete Chapter", "full-course": "Full Course", "sample-paper": "Sample Paper (Solved)",
                "compilation": "All Lessons in One", "flagship": "Complete Lesson"}
LAYOUTS = ["big keyword left · 3D/visual right", "giant number/answer centre · small question above",
           "face (or mascot) reacting · object close-up", "before → after split", "question mark hook · half-revealed answer"]
PALETTES = [("#FFD23F", "#070C18"), ("#2EE8D0", "#070C18"), ("#FF5A5F", "#FFFFFF"), ("#4F7BFF", "#FFFFFF"), ("#B184FF", "#070C18")]
SHORT_TYPES = {"quiz": 3, "dsa": 2, "webgl": 2, "blender": 2, "shader": 2, "concept": 1, "code": 1}


def _audience(lesson) -> str:
    m = lesson.meta
    c = lesson.course.meta if lesson.course else {}
    bits = [m.get("grade") or c.get("grade"), m.get("board") or c.get("board"), m.get("exam") or c.get("exam")]
    return " ".join(str(b) for b in bits if b)


def keyword(lesson) -> str:
    return str(lesson.meta.get("keyword") or (lesson.meta.get("tags") or [lesson.title.split(":")[0]])[0]).strip()


def titles(lesson) -> list[str]:
    """3 variants, keyword first, <= 70 chars (accurate, no clickbait)."""
    kw = keyword(lesson)
    base = lesson.title.split(":")[0].strip()
    fmt = FORMAT_LABEL.get(str(lesson.meta.get("format", "")).lower())
    aud = _audience(lesson)
    cands = [f"{base}{' — ' + fmt if fmt else ''}{' | ' + aud if aud else ''}",
             f"{kw[:1].upper() + kw[1:]} Explained Step by Step{' | ' + aud if aud else ''}",
             f"{base}: {lesson.meta.get('promise') or 'Learn It in One Go'}{' (' + fmt + ')' if fmt else ''}"]
    out = []
    for t in cands:
        t = " ".join(t.split())
        t = t if len(t) <= 70 else t[:69].rstrip() + "…"
        if t not in out:
            out.append(t)
    return out


def description(lesson, chapters: list[dict], cfg: dict) -> str:
    ch = (cfg or {}).get("channel") or {}
    kw = keyword(lesson)
    aud = _audience(lesson)
    lines = [lesson.meta.get("summary") or f"{kw[:1].upper() + kw[1:]}: a complete, step-by-step lesson."]
    if aud:
        lines.append(f"Perfect for {aud} students.")
    ws = lesson.meta.get("worksheet")
    if ws:
        lines += ["", f"📄 Free practice worksheet: {lesson.meta.get('worksheet_url') or ws}"]
    if chapters:
        lines += ["", "Chapters:"] + [f"{fmt_ts(c['t'])} {c['title']}" for c in chapters]
    tail = []
    if lesson.course:
        tail.append(f"▶ Full playlist: {lesson.course.meta.get('playlist_url') or lesson.course.title}")
    if ch.get("youtube_url"):
        tail.append(f"Subscribe: {ch['youtube_url']}?sub_confirmation=1")
    if tail:
        lines += [""] + tail
    tags = (lesson.meta.get("tags") or [])[:3]
    if tags:
        lines += ["", " ".join("#" + str(t).replace(" ", "") for t in tags)]
    return "\n".join(lines).strip() + "\n"


def thumbnail_brief(lesson, siblings: list | None = None) -> dict:
    """3-4 words max, one highlight, rotating layout/palette so neighbours never look identical."""
    th = lesson.meta.get("thumbnail") or {}
    words = (th.get("text") or lesson.title.split(":")[0]).split()
    ids = sorted({s.id for s in (siblings or [])} | {lesson.id})
    idx = ids.index(lesson.id)
    if len(ids) == 1:                      # stand-alone lesson: stable pick from its id
        idx = int(hashlib.sha1(lesson.id.encode()).hexdigest(), 16) % len(LAYOUTS)
    bg, fg = PALETTES[idx % len(PALETTES)]
    return {"text": " ".join(words[:4]), "highlight": th.get("highlight") or words[min(3, len(words)) - 1],
            "layout": th.get("layout") or LAYOUTS[idx % len(LAYOUTS)], "palette": {"accent": bg, "text": fg},
            "focal": th.get("focal") or (f"mascot {lesson.meta['mascot']}" if lesson.meta.get("mascot") else
                                         "best 3D/WebGL frame or your face (high contrast, big)"),
            "rules": ["readable at phone size (3-4 words)", "one focal object, high contrast",
                      "different layout/colour from the previous video", "matches the title promise (no clickbait)"]}


def shorts_plan(lesson, plan: dict, n: int = 2, max_s: float = 55.0) -> list[dict]:
    """Pick the 1-2 strongest self-contained moments (quiz, 3D/WebGL, worked example) that tease the full lesson."""
    scored = []
    for s in plan["scenes"]:
        w = SHORT_TYPES.get(s["type"], 0)
        if w and s["duration"] >= 8:
            scored.append((w, s["duration"], s))
    scored.sort(key=lambda x: (-x[0], -x[1]))
    out = []
    for w, _, s in scored[:n]:
        start, dur = s["start"], min(s["duration"], max_s)
        out.append({"scene": s["id"], "type": s["type"], "from": fmt_ts(start), "to": fmt_ts(start + dur), "seconds": round(dur, 1),
                    "title": f"{s.get('title') or lesson.title} #shorts", "end_card": "Full lesson ▶ linked below",
                    "related_video": "the full lesson", "playlist": "none"})
    return out


def build(lesson, plan: dict, chapters: list[dict], cfg: dict, siblings: list | None = None) -> dict:
    return {"titles": titles(lesson), "description": description(lesson, chapters, cfg),
            "thumbnail": thumbnail_brief(lesson, siblings), "shorts": shorts_plan(lesson, plan),
            "minutes": round(plan["total"] / 60, 1), "format": lesson.meta.get("format", "lesson")}


def write(lesson, plan: dict, chapters: list[dict], cfg: dict, export: Path, siblings: list | None = None) -> dict:
    r = build(lesson, plan, chapters, cfg, siblings)
    Path(export).mkdir(parents=True, exist_ok=True)
    write_json(Path(export) / "reach.json", r)
    t = r["thumbnail"]
    md = [f"# Reach pack — {lesson.title}", "", f"{r['minutes']} min · format {r['format']}", "", "## Title options (keyword first)", ""]
    md += [f"{i}. {x}" for i, x in enumerate(r["titles"], 1)]
    md += ["", "## Description", "", "```", r["description"].rstrip(), "```", "", "## Thumbnail brief", "",
           f"* text: **{t['text']}** (highlight “{t['highlight']}”)", f"* layout: {t['layout']}",
           f"* colours: accent {t['palette']['accent']} / text {t['palette']['text']}", f"* focal: {t['focal']}"]
    md += [f"* {x}" for x in t["rules"]]
    md += ["", "## Shorts (1-2, not in the course playlist)", ""]
    md += [f"* {s['from']}–{s['to']} ({s['seconds']} s, {s['type']}): “{s['title']}” · end card: {s['end_card']}" for s in r["shorts"]] \
        or ["* no strong standalone moment: skip Shorts for this one"]
    md += ["", "Growth playbook: docs/REACH_PLAYBOOK.md"]
    (Path(export) / "reach.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return r
