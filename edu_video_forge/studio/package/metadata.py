"""YouTube title / description / tags / chapters draft (deterministic template; `evf write --polish` can LLM-edit)."""
from __future__ import annotations

from ..util import fmt_ts


def youtube(lesson, cfg: dict, chapters: list[dict]) -> dict:
    c = lesson.course
    ch = cfg["channel"]
    title = lesson.title if len(lesson.title) <= 100 else lesson.title[:97] + "…"
    module = next((m.title for m in c.modules if m.id == lesson.module), "") if c else ""
    lines = [lesson.meta.get("summary") or lesson.title, ""]
    if c:
        lines += [f"Part of the {c.title} series{' · ' + module if module else ''}."]
    if c and c.meta.get("udemy_url"):
        lines += [f"Full in-depth course on Udemy: {c.meta['udemy_url']}"]
    lines += ["", "Chapters:"] + [f"{fmt_ts(x['t'])} {x['title']}" for x in chapters]
    code = (lesson.meta.get("code") or {}).get("repo")
    if code:
        lines += ["", f"Code: {code}"]
    brand_tag = (ch.get("name") or "").replace("_", "").replace(" ", "")
    if ch.get("youtube_url"):
        lines += ["", f"Subscribe: {ch['youtube_url']}?sub_confirmation=1"]
    if ch.get("x_handle"):
        lines += [f"X: https://x.com/{ch['x_handle'].lstrip('@')}"]
    lines += ["", " ".join("#" + t.replace(" ", "") for t in (lesson.meta.get("tags") or [])[:3] + ([brand_tag] if brand_tag else []))]
    tags, total = [], 0
    for t in list(dict.fromkeys((lesson.meta.get("tags") or []) + ((c.meta.get("tags") or []) if c else []) +
                                ([ch["name"].replace("_", " ")] if ch.get("name") else []) + ["programming tutorial"])):
        if total + len(t) + 1 > 480:
            break
        tags.append(t)
        total += len(t) + 1
    return {"title": title, "description": "\n".join(lines), "tags": tags, "category": "Education",
            "playlist": c.title if c else None, "made_for_kids": False}


def chapters_txt(chapters: list[dict]) -> str:
    return "\n".join(f"{fmt_ts(x['t'])} {x['title']}" for x in chapters) + "\n"
