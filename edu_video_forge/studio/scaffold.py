"""`edu-video-forge new-course`: scaffold courses/<id>/course.yaml (optionally from a table of contents) + lesson stubs."""
from __future__ import annotations

import re
from pathlib import Path

import yaml

from .config import ROOT
from .spec import slugify


def parse_toc(text: str) -> list[dict]:
    """'# Module' / '## Module' headings -> modules; '-'/'1.' bullets or '###' -> lessons."""
    mods = []
    for line in text.splitlines():
        s = line.rstrip()
        if not s.strip():
            continue
        m = re.match(r"^(#{1,2})\s+(.*)", s)
        if m:
            mods.append({"title": m.group(2).strip(), "lessons": []})
            continue
        m = re.match(r"^\s*(?:[-*]|\d+[.)]|###)\s+(.*)", s)
        if m:
            if not mods:
                mods.append({"title": "Module 1", "lessons": []})
            mods[-1]["lessons"].append(m.group(1).strip())
    return mods


def new_course(cid: str, title: str, target: str, voice: str, toc: Path | None = None, root: Path | None = None,
               brand: str | None = None) -> Path:
    d = (root or ROOT / "courses") / cid
    if (d / "course.yaml").exists():
        raise SystemExit(f"{d / 'course.yaml'} exists")
    mods = parse_toc(Path(toc).read_text(encoding="utf-8")) if toc else [{"title": "Getting started", "lessons": ["Introduction"]}]
    doc = {"id": cid, "title": title, "subtitle": "", "target": target, "voice": voice, "language": "python",
           "udemy_url": "", "brand": brand, "promo_lesson": "promo" if target == "udemy" else None, "tags": [], "defaults": {}, "modules": []}
    for i, m in enumerate(mods, 1):
        ids = []
        for j, l in enumerate(m["lessons"], 1):
            lid = f"{i:02d}-{j:02d}-{slugify(l)[:40]}"
            ids.append(lid)
            ld = d / "lessons" / lid
            ld.mkdir(parents=True, exist_ok=True)
            (ld / "outline.md").write_text(
                f"# {l}\n\n"
                "- One idea, in your own words\n"
                "- A short code demo that finishes in under a minute\n"
                "- One failure mode or edge case\n"
                "- A quiz with four real options\n",
                encoding="utf-8")
        doc["modules"].append({"id": f"m{i:02d}-{slugify(m['title'])[:30]}", "title": m["title"], "lessons": ids})
    d.mkdir(parents=True, exist_ok=True)
    (d / "course.yaml").write_text(yaml.safe_dump({k: v for k, v in doc.items() if v is not None}, sort_keys=False, allow_unicode=True),
                                encoding="utf-8")
    return d / "course.yaml"
