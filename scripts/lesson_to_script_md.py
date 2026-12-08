"""Render a lesson.yaml as a human-readable script.md (read-through / teleprompter / reviewer copy).

    uv run python scripts/lesson_to_script_md.py courses/<course>/lessons/<lesson>            # writes <lesson>/script.md
    uv run python scripts/lesson_to_script_md.py <lesson> --check                             # exit 1 if script.md is stale

lesson.yaml stays the single source of truth that the studio parser reads (spec.py); script.md is generated from it
(`## Scene: <type>` headings, **Narration:** and **Content:** per scene) so the two never drift.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from edu_video_forge.studio.spec import load_lesson  # noqa: E402

SKIP = {"id", "type", "narration", "voice", "camera", "transition", "chapter", "title", "heading"}


def content_lines(sc) -> list[str]:
    d, out = sc.data, []
    for k in ("kicker", "subtitle", "label", "headline", "source", "next", "question"):
        if d.get(k):
            out.append(f"- **{k}:** {d[k]}")
    for k in ("items", "bullets", "points", "options"):
        for i, it in enumerate(d.get(k) or [], 1):
            mark = "  ← correct" if k == "options" and d.get("answer") == i - 1 else ""
            out.append(f"- {it}{mark}")
    if d.get("diagram"):
        out.append("- **diagram (top to bottom):** " + "  →  ".join(d["diagram"]))
    if d.get("callout"):
        out.append(f"- **callout:** {d['callout']}")
    for t in d.get("talking_points") or []:
        out.append(f"- **talking point (prompt, not a script):** {t}")
    if d.get("explanation"):
        out.append(f"- **explanation:** {d['explanation']}")
    for c in d.get("clips") or []:
        out.append(f"- **visual:** `{c}` (chart / diagram still, see assets/make_charts.py)")
    return out


def render(lesson_dir: Path) -> str:
    l = load_lesson(lesson_dir)
    n_words = sum(len(x.text.split()) for x in l.lines)
    out = [f"# {l.title}", "",
           f"> Generated from `lesson.yaml` by `scripts/lesson_to_script_md.py`; edit lesson.yaml, not this file.",
           f"> Course: {l.course.title if l.course else '-'} · voice: {l.voice} · {len(l.scenes)} scenes · {len(l.lines)} lines · "
           f"{n_words} words (about {n_words / 150:.0f} min spoken at 150 wpm)", ""]
    for i, sc in enumerate(l.scenes, 1):
        chap = f" · chapter: {sc.chapter}" if sc.chapter else ""
        mode = f" · voice: **{sc.voice}**" + (f" · camera: {sc.camera}" if sc.camera != "off" else "")
        out += [f"## Scene: {sc.type}", f"<!-- scene {i} · id `{sc.id}`{chap} · title: {sc.title}{mode} -->", "", "**Content:**", ""]
        out += content_lines(sc) or ["- (built from the title and narration)"]
        out += ["", "**Narration:**" + (" (anchor lines: on camera, say it your way)" if sc.type == "facecam" else ""), ""]
        for ln in sc.lines:
            out.append(f"{ln.index}. {ln.text}")
            if ln.say and ln.say != ln.text:
                out.append(f"   - _TTS says:_ {ln.say}")
        out.append("")
    return "\n".join(out).rstrip() + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("lesson")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    p = Path(a.lesson)
    text = render(p)
    target = p / "script.md"
    if a.check:
        sys.exit(0 if target.exists() and target.read_text(encoding="utf-8") == text else 1)
    target.write_text(text, encoding="utf-8")
    print("wrote", target)
