"""Course-level exports: YouTube playlist manifest and Udemy curriculum sheet (+ resources, quizzes, compliance)."""
from __future__ import annotations

import csv
import io
import shutil
import zipfile
from pathlib import Path

from ..util import fmt_ts, read_json, write_json


def youtube_lesson_ids(course) -> set[str] | None:
    """Lessons that belong on the YouTube playlist when the course also has a Udemy cut.

    `companion.lessons` in course.yaml is that list. None means every specced lesson (single-target courses).
    Shorts are never added here; they stay out of the playlist.
    """
    raw = ((course.meta or {}).get("companion") or {}).get("lessons")
    if not raw:
        return None
    return {str(x) for x in raw}


def build(course, lessons: list, cfg: dict, out: Path) -> dict:
    """lessons: [(module, lesson, work_dir)] in course order (lessons without renders are listed as 'planned')."""
    out.mkdir(parents=True, exist_ok=True)
    (out / "resources").mkdir(exist_ok=True)
    rows, quizzes, playlist = [], [], []
    total = 0.0
    for sec_i, mod in enumerate(course.modules, 1):
        for lec_i, lid in enumerate(mod.lessons, 1):
            entry = next(((l, w) for m, l, w in lessons if m.id == mod.id and l and l.id == lid), (None, None))
            lesson, work = entry
            plan = read_json(work / "plan.json") if work else None
            export = work / "export" if work else None
            yt = read_json(export / "youtube.json") if export else None
            mp4 = next(export.glob("*.mp4"), None) if export and export.exists() else None
            secs = plan["total"] if plan else 0.0
            total += secs
            res = []
            if lesson and (lesson.dir / "code").exists():
                z = out / "resources" / f"{course.id}-{lid}-code.zip"
                with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
                    for p in sorted((lesson.dir / "code").rglob("*")):
                        if p.is_file():
                            zf.write(p, p.relative_to(lesson.dir / "code"))
                res.append(z.name)
            if lesson:
                for s in lesson.scenes:
                    if s.type == "quiz":
                        d = s.data
                        opts = d.get("options") or []
                        quizzes.append({"section": sec_i, "section_title": mod.title, "lecture": lesson.title,
                                        "question": d.get("question", ""), **{f"option_{'abcd'[i]}": o for i, o in enumerate(opts[:4])},
                                        "correct": "abcd"[int(d.get("answer", 0))], "explanation": d.get("explanation", "")})
            rows.append({"section": sec_i, "section_title": mod.title, "lecture": lec_i,
                         "lecture_title": lesson.title if lesson else lid, "duration": fmt_ts(secs) if secs else "",
                         "seconds": round(secs, 1), "video_file": mp4.name if mp4 else "",
                         "status": "rendered" if mp4 else ("specced" if lesson else "planned"),
                         "resources": ";".join(res), "description": (lesson.meta.get("summary", "") if lesson else "")})
            keep_yt = youtube_lesson_ids(course)
            if lesson and (keep_yt is None or lid in keep_yt):
                playlist.append({"position": len(playlist) + 1, "lesson": lid, "module": mod.title,
                                 "title": (yt or {}).get("title", lesson.title), "file": str(mp4) if mp4 else None,
                                 "duration": round(secs, 1), "thumbnail": str(export / "thumbnail.jpg") if mp4 else None,
                                 "description_file": str(export / "youtube.md") if mp4 else None,
                                 "tags": (yt or {}).get("tags", [])})
    comp = (course.meta or {}).get("companion") or {}
    write_json(out / "youtube_playlist.json", {"playlist": course.title, "description": course.meta.get("subtitle", ""),
                                               "privacy": "private", "target": comp.get("target", course.target),
                                               "items": playlist})
    if comp:
        cut = [f"# YouTube cut — {course.title}", "",
               "Udemy uses every lecture. This playlist is the skim cut only.",
               "Keep each video inside 4–18 minutes. Release at most 5 long videos a week and 2 a day.",
               "Shorts stay out of this playlist (1–2 per long video, each linking the full lecture).", ""]
        cut += [f"* {item['position']}. {item['title']} (`{item['lesson']}`)" for item in playlist] or ["* no lessons marked yet"]
        (out / "youtube_cut.md").write_text("\n".join(cut) + "\n", encoding="utf-8")
    _csv(out / "udemy_curriculum.csv", rows)
    if quizzes:
        _csv(out / "udemy_quizzes.csv", quizzes)
    u = cfg.get("udemy") or {}
    checks = []
    if course.target == "udemy":
        if total / 60 < u.get("min_course_minutes", 30):
            checks.append(f"course video {total / 60:.1f} min < Udemy minimum {u.get('min_course_minutes', 30)} min")
        n = sum(1 for r in rows if r["status"] == "rendered")
        if n < u.get("min_lectures", 5):
            checks.append(f"{n} rendered lectures < Udemy minimum {u.get('min_lectures', 5)}")
        if not course.meta.get("promo_lesson"):
            checks.append("no promo video: set `promo_lesson:` in course.yaml (60-120 s, Udemy requires one)")
    md = [f"# {course.title} — curriculum ({course.target})", "", f"Total video: {fmt_ts(total)} · lectures: {len(rows)}", ""]
    cur = None
    for r in rows:
        if r["section"] != cur:
            cur = r["section"]
            md += ["", f"## Section {r['section']}: {r['section_title']}", ""]
        md.append(f"* Lecture {r['lecture']}: {r['lecture_title']} — {r['duration'] or '—'} ({r['status']})"
                  + (f" · resources: {r['resources']}" if r["resources"] else ""))
    if checks:
        md += ["", "## Udemy readiness", ""] + [f"* ! {c}" for c in checks]
    (out / "udemy_curriculum.md").write_text("\n".join(md), encoding="utf-8")
    return {"minutes": round(total / 60, 1), "lectures": len(rows), "checks": checks, "dir": str(out)}


def _csv(path: Path, rows: list[dict]):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
