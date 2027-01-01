"""Manual / assist creator workflow: scaffold a lesson, import your script, slides, voice, tablet drawings and
Manim scenes, preview one scene, hand the edit to CapCut and bring the finished export back.

  evf new-lesson <course> <lesson> --mode manual --subject maths --title "..."
  evf script <lesson> [--from script.md]            narration sheet / teleprompter, or build lesson.yaml from script.md
  evf import slides|voice|drawing|manim <lesson> <file> [...]
  evf preview <lesson> <scene>                     render one scene only
  evf capcut export <lesson>                       edit package (per-scene clips, voice, markers)
  evf capcut import <lesson> <final.mp4>           bring back your CapCut export for packaging + YPP sign-off
  evf manual <lesson>                              full manual pipeline (offline, no TTS)
  evf assist <lesson>                              creator-assisted pipeline + ASSIST_REVIEW.md
"""
from __future__ import annotations

import re
import shutil
from pathlib import Path

import yaml

from .spec import SCENE_TYPES, load_lesson
from .util import LOG, run, write_json

AUDIO_EXT = {".wav", ".m4a", ".mp3", ".flac", ".aac", ".ogg", ".aiff", ".aif"}
VIDEO_EXT = {".mp4", ".mov", ".mkv", ".webm", ".avi"}
IMG_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".svg"}


def lesson_dir(p: Path) -> Path:
    p = Path(p)
    return p.parent if p.is_file() else p


def read_spec(ldir: Path) -> dict:
    return yaml.safe_load((ldir / "lesson.yaml").read_text(encoding="utf-8")) or {}


def write_spec(ldir: Path, d: dict) -> None:
    (ldir / "lesson.yaml").write_text(yaml.safe_dump(d, sort_keys=False, allow_unicode=True, width=110), encoding="utf-8")
    load_lesson(ldir)


def next_scene_id(d: dict) -> str:
    ids = [s.get("id", "") for s in d.get("scenes") or []]
    nums = [int(m.group(1)) for i in ids if (m := re.fullmatch(r"s(\d+)", i or ""))]
    return f"s{(max(nums) + 1 if nums else len(ids) + 1):02d}"


def find_scene(d: dict, sid: str | None) -> dict | None:
    if not sid:
        return None
    return next((s for s in d.get("scenes") or [] if s.get("id") == sid), None)


# ------------------------------------------------------------------------------------------------ scaffold
SUBJECT_STARTER = {
    "maths": ("maths.number_line", {"title": "Number line", "start": 0, "end": 10}),
    "science": ("science.water_cycle", {"title": "The water cycle"}),
    "physics": ("physics.circuit", {"title": "Simple circuit"}),
    "chemistry": ("chemistry.bohr_model", {"title": "Atomic structure", "symbol": "Na"}),
    "biology": ("biology.plant_cell", {"title": "Plant cell"}),
    "english": ("english.blending", {"title": "Blend the sounds"}),
    "hindi": ("devanagari.matra", {"title": "मात्रा", "consonant": "क", "language": "hi"}),
    "marathi": ("devanagari.matra", {"title": "काना आणि मात्रा", "consonant": "क", "language": "mr"}),
    "history": ("social.timeline", {"title": "Timeline"}),
    "geography": ("social.compass", {"title": "Directions"}),
    "economics": ("social.supply_demand", {"title": "Supply and demand"}),
    "computer": ("social.flowchart", {"title": "Flowchart"}),
}


def new_lesson(course: Path, lesson_id: str, title: str, mode: str = "manual", subject: str = "maths",
               language: str | None = None) -> Path:
    course = Path(course)
    if not (course / "course.yaml").exists():
        course.mkdir(parents=True, exist_ok=True)
        lang = language or ("mr" if subject == "marathi" else "hi" if subject == "hindi" else "en")
        (course / "course.yaml").write_text(yaml.safe_dump({
            "id": course.name, "title": course.name.replace("-", " ").title(), "target": "youtube", "voice": "own",
            "mode": mode, "spoken_language": lang, "mascot": "mithu" if lang in ("hi", "mr") else "bella",
            "modules": [{"id": "m01", "title": "Lessons", "lessons": []}]}, sort_keys=False, allow_unicode=True),
            encoding="utf-8")
        LOG.info("created course %s", course / "course.yaml")
    c = yaml.safe_load((course / "course.yaml").read_text(encoding="utf-8")) or {}
    mods = c.setdefault("modules", [{"id": "m01", "title": "Lessons", "lessons": []}])
    if not any(lesson_id in (m.get("lessons") or []) for m in mods):
        mods[-1].setdefault("lessons", []).append(lesson_id)
        (course / "course.yaml").write_text(yaml.safe_dump(c, sort_keys=False, allow_unicode=True), encoding="utf-8")
    ldir = course / "lessons" / lesson_id
    if (ldir / "lesson.yaml").exists():
        raise SystemExit(f"{ldir / 'lesson.yaml'} already exists; not overwriting it")
    for sub in ("slides", "voice/lines", "drawings", "manim", "captures", "recordings", "worksheets"):
        (ldir / sub).mkdir(parents=True, exist_ok=True)
    lang = language or c.get("spoken_language") or ("mr" if subject == "marathi" else "hi" if subject == "hindi" else "en")
    tmpl, params = SUBJECT_STARTER.get(subject, SUBJECT_STARTER["maths"])
    spec = {
        "id": lesson_id, "title": title, "mode": mode, "voice": "own", "spoken_language": lang,
        "summary": "Write one or two sentences about what students learn (used in the YouTube description).",
        "thumbnail": {"text": title.split(":")[0][:28]},
        "worksheet": f"worksheets/{lesson_id}-worksheet.md",
        "scenes": [
            {"id": "s01", "type": "library", "template": "common.title_card",
             "params": {"title": title, "subtitle": ""}, "chapter": "Intro",
             "narration": ["Write your opening line here."]},
            {"id": "s02", "type": "slides", "title": "My slides", "slides": [], "stage": "study",
             "narration": ["Explain your first slide here.", "Explain your second slide here."]},
            {"id": "s03", "type": "library", "template": tmpl, "params": params, "stage": "study",
             "worked_example": True, "narration": ["Talk through the worked example here."]},
            {"id": "s04", "type": "drawing", "title": "My handwritten notes", "reveal": "whiteboard",
             "narration": ["Explain what you wrote on the tablet."]},
            {"id": "s05", "type": "library", "template": "common.recap_card",
             "params": {"title": "Let's revise", "points": ["Point one", "Point two"]}, "stage": "revise",
             "narration": ["Let's revise the key points."]},
            {"id": "s06", "type": "library", "template": "common.quiz_card",
             "params": {"title": "Quick quiz", "question": "Your question?", "options": ["A", "B", "C"], "answer": 0},
             "stage": "practice", "narration": ["Pause the video and try it yourself.", "Here is the answer."]},
            {"id": "s07", "type": "outro", "title": "See you next time",
             "narration": ["Download the worksheet from the description. See you next time!"]},
        ],
    }
    write_spec(ldir, spec)
    (ldir / "worksheets" / f"{lesson_id}-worksheet.md").write_text(
        f"# {title} — practice worksheet\n\n(Write your own original practice questions here.)\n", encoding="utf-8")
    write_script_md(ldir)
    (ldir / "README.md").write_text(LESSON_README.format(lesson=ldir.as_posix(), mode=mode), encoding="utf-8")
    return ldir


LESSON_README = """# Manual lesson

Mode: {mode}. Everything in this folder is yours: script, voice, slides, drawings, Manim scenes.

1. Write the script: edit script.md (or the narration in lesson.yaml), then: uv run evf script {lesson} --from {lesson}/script.md
2. Record your voice with the narration sheet: uv run evf script {lesson}  -> recording/narration_sheet.md
   Save voice/take.wav (one read), or voice/<scene>.wav, or voice/lines/<line id>.wav.
3. Slides: uv run evf import slides {lesson} my_deck.pptx   (or .pdf / .png files)
4. Tablet drawings: uv run evf import drawing {lesson} drawing.png --reveal whiteboard   (or an OBS pen recording .mp4)
5. Your Manim scene: uv run evf import manim {lesson} manim/my_scene.py --class MyScene
6. Preview one scene: uv run evf preview {lesson} s03
7. Build: uv run evf manual {lesson}   (or uv run evf assist {lesson})
8. CapCut: uv run evf capcut export {lesson}  -> edit ->  uv run evf capcut import {lesson} final.mp4
9. Check: uv run evf ypp {lesson}
"""


# ------------------------------------------------------------------------------------------------ script
def write_script_md(ldir: Path) -> Path:
    d = read_spec(ldir)
    md = [f"# Script — {d.get('title', ldir.name)}", "",
          "One '## scene' block per scene. Lines under it are narration (one line = one recorded line).", ""]
    for i, s in enumerate(d.get("scenes") or [], 1):
        sid = s.get("id") or f"s{i:02d}"
        md.append(f"## {sid} | {s.get('type')} | {s.get('title', '')}".rstrip(" |"))
        nar = s.get("narration") or []
        if isinstance(nar, str):
            nar = [nar]
        for n in nar:
            md.append(n["text"] if isinstance(n, dict) else str(n))
        md.append("")
    p = ldir / "script.md"
    p.write_text("\n".join(md), encoding="utf-8")
    return p


def parse_script_md(path: Path) -> list[dict]:
    scenes, cur = [], None
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw.rstrip()
        if line.startswith("## "):
            parts = [x.strip() for x in line[3:].split("|")]
            cur = {"id": parts[0] if parts and parts[0] else None,
                   "type": parts[1] if len(parts) > 1 and parts[1] else None,
                   "title": parts[2] if len(parts) > 2 else None, "narration": []}
            scenes.append(cur)
            continue
        if cur is None or not line.strip() or line.startswith("#"):
            continue
        cur["narration"].append(re.sub(r"^[-*]\s+", "", line.strip()))
    return scenes


def apply_script_md(ldir: Path, path: Path) -> dict:
    """Put the narration from script.md into lesson.yaml. Existing scenes keep their visuals; new scene ids are added
    as concept scenes. Your words are never rewritten."""
    d = read_spec(ldir)
    scenes = d.setdefault("scenes", [])
    by_id = {s.get("id"): s for s in scenes}
    changed, added = [], []
    for i, sc in enumerate(parse_script_md(path), 1):
        sid = sc["id"] or f"s{i:02d}"
        if sid in by_id:
            tgt = by_id[sid]
            if tgt.get("narration") != sc["narration"]:
                tgt["narration"] = sc["narration"]
                changed.append(sid)
        else:
            new = {"id": sid, "type": sc["type"] if sc["type"] in SCENE_TYPES else "concept",
                   "title": sc["title"] or sid, "narration": sc["narration"]}
            scenes.append(new)
            added.append(sid)
    backup = ldir / "lesson.yaml.bak"
    shutil.copy2(ldir / "lesson.yaml", backup)
    write_spec(ldir, d)
    return {"changed": changed, "added": added, "backup": str(backup)}


def narration_sheet(ctx) -> dict:
    """Recording sheet (Markdown + printable HTML teleprompter) listing every line id."""
    from . import plan as P
    lesson = ctx.lesson
    pl = P.build(lesson, ctx.cfg)
    rec = lesson.dir / "recording"
    rec.mkdir(parents=True, exist_ok=True)
    md = [f"# Narration sheet — {lesson.title}", "",
          f"Mode: **{ctx.cfg.get('mode', 'auto')}** · {len(lesson.scenes)} scenes · {len(lesson.lines)} lines · "
          f"about {pl['total'] / 60:.1f} min", "",
          "Record in OBS (Audio Output Capture) or any recorder, 48 kHz. Choose ONE way:", "",
          "* one long read of the whole script -> save as voice/take.wav (pause ~1 s between lines)",
          "* one file per scene -> voice/<scene id>.wav (e.g. voice/s03.wav)",
          "* one file per line -> voice/lines/<line id>.wav (e.g. voice/lines/s03_L02.wav)",
          "* fix one line later -> voice/pickups/<line id>.wav", "",
          "Then run: uv run evf voice <lesson>  (manual mode splits at your pauses; no internet, no TTS).", ""]
    html = ["<!doctype html><meta charset='utf-8'><title>Teleprompter</title><style>body{font-family:Inter,Arial,"
            "sans-serif;font-size:40px;line-height:1.5;background:#111;color:#eee;padding:40px}h2{color:#7dd3fc;"
            "font-size:28px}small{color:#888;font-size:20px}</style>"]
    for sc in lesson.scenes:
        md += [f"## {sc.id} · {sc.type} · {sc.title}", ""]
        html.append(f"<h2>{sc.id} · {sc.title}</h2>")
        for l in sc.lines:
            md.append(f"* {l.id}  {l.text}")
            html.append(f"<p><small>{l.id}</small><br>{l.text}</p>")
        md.append("")
    (rec / "narration_sheet.md").write_text("\n".join(md), encoding="utf-8")
    (rec / "teleprompter_manual.html").write_text("\n".join(html), encoding="utf-8")
    return {"sheet": rec / "narration_sheet.md", "teleprompter": rec / "teleprompter_manual.html"}


# ------------------------------------------------------------------------------------------------ slides
def _pdf_to_pngs(pdf: Path, out_dir: Path, dpi: int = 150) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = out_dir / "page"
    if shutil.which("pdftoppm"):
        run(["pdftoppm", "-r", str(dpi), "-png", pdf, stem], timeout=900)
    else:
        soffice = shutil.which("soffice") or shutil.which("libreoffice")
        if not soffice:
            raise SystemExit("need pdftoppm (poppler-utils) or LibreOffice to turn PDF slides into images")
        run([soffice, "--headless", "--convert-to", "png", "--outdir", out_dir, pdf], timeout=900)
    pages = sorted(out_dir.glob("page*.png"), key=lambda p: [int(x) for x in re.findall(r"\d+", p.stem)] or [0])
    return pages


def _to_pdf(src: Path, out_dir: Path) -> Path:
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        raise SystemExit(f"{src.suffix} needs LibreOffice to convert to PDF. Or export to PDF/PNG yourself "
                         "(PowerPoint: File > Export > PDF; Keynote: File > Export To > PDF; Google Slides: "
                         "File > Download > PDF).")
    out_dir.mkdir(parents=True, exist_ok=True)
    run([soffice, "--headless", "--convert-to", "pdf", "--outdir", out_dir, src], timeout=900)
    pdf = out_dir / (src.stem + ".pdf")
    if not pdf.exists():
        raise SystemExit(f"LibreOffice did not produce {pdf}")
    return pdf


def import_slides(lesson: Path, files: list[Path], scene: str | None = None, per_slide: bool = False,
                  title: str | None = None) -> dict:
    """Copy/convert slides (PPTX, ODP, PDF, PNG/JPG/SVG) into slides/ and add scene(s)."""
    ldir = lesson_dir(lesson)
    sdir = ldir / "slides"
    sdir.mkdir(parents=True, exist_ok=True)
    pngs: list[Path] = []
    tmp = sdir / "_convert"
    for f in files:
        f = Path(f)
        ext = f.suffix.lower()
        if ext in (".pptx", ".ppt", ".odp"):
            pngs += _pdf_to_pngs(_to_pdf(f, tmp), tmp)
        elif ext == ".key":
            raise SystemExit("Export the Keynote deck to PDF first (File > Export To > PDF).")
        elif ext == ".pdf":
            pngs += _pdf_to_pngs(f, tmp)
        elif ext in IMG_EXT:
            pngs.append(f)
        else:
            raise SystemExit(f"unsupported slide file: {f}")
    if not pngs:
        raise SystemExit("no slides found")
    d = read_spec(ldir)
    start = len(list(sdir.glob("slide-*.png")))
    saved = []
    for i, p in enumerate(pngs, start + 1):
        dst = sdir / f"slide-{i:02d}.png"
        if p.suffix.lower() == ".svg":
            from .visuals.assets import svg_to_png
            svg_to_png(p, dst)
        elif p.resolve() != dst.resolve():
            from PIL import Image
            Image.open(p).convert("RGB").save(dst)
        saved.append(dst.relative_to(ldir).as_posix())
    if tmp.exists():
        shutil.rmtree(tmp)
    scenes = d.setdefault("scenes", [])
    target = find_scene(d, scene)
    created = []
    if per_slide:
        idx = scenes.index(target) + 1 if target else len(scenes)
        for rel in saved:
            sid = next_scene_id({"scenes": scenes})
            scenes.insert(idx, {"id": sid, "type": "slides", "title": title or Path(rel).stem, "slides": [rel],
                                "narration": [f"(narration for {Path(rel).stem})"]})
            idx += 1
            created.append(sid)
        if target is not None and not target.get("slides"):
            scenes.remove(target)
    elif target is not None:
        target["type"] = "slides"
        target["slides"] = list(target.get("slides") or []) + saved
        created.append(target["id"])
    else:
        sid = next_scene_id(d)
        scenes.append({"id": sid, "type": "slides", "title": title or "Slides", "slides": saved,
                       "narration": ["(write the narration for these slides)"]})
        created.append(sid)
    write_spec(ldir, d)
    return {"slides": saved, "scenes": created}


# ------------------------------------------------------------------------------------------------ voice
def import_voice(lesson: Path, files: list[Path], scene: str | None = None, line: str | None = None,
                 take: bool = False) -> list[str]:
    ldir = lesson_dir(lesson)
    out = []
    for f in files:
        f = Path(f)
        if f.suffix.lower() not in AUDIO_EXT | VIDEO_EXT:
            raise SystemExit(f"unsupported audio file: {f}")
        stem = f.stem
        if line:
            dst = ldir / "voice" / "lines" / f"{line}{f.suffix.lower()}"
        elif scene:
            dst = ldir / "voice" / f"{scene}{f.suffix.lower()}"
        elif take or (len(files) == 1 and not re.fullmatch(r"s\d+(_L\d+)?", stem)):
            dst = ldir / "voice" / f"take{f.suffix.lower()}"
        elif re.fullmatch(r"s\d+_L\d+", stem):
            dst = ldir / "voice" / "lines" / f.name
        else:
            dst = ldir / "voice" / f.name
        dst.parent.mkdir(parents=True, exist_ok=True)
        if f.resolve() != dst.resolve():
            shutil.copy2(f, dst)
        out.append(dst.relative_to(ldir).as_posix())
    return out


# ------------------------------------------------------------------------------------------------ drawings
def import_drawing(lesson: Path, files: list[Path], scene: str | None = None, reveal: str = "none",
                   title: str | None = None) -> dict:
    ldir = lesson_dir(lesson)
    ddir = ldir / "drawings"
    ddir.mkdir(parents=True, exist_ok=True)
    d = read_spec(ldir)
    scenes = d.setdefault("scenes", [])
    made = []
    target = find_scene(d, scene)
    for f in files:
        f = Path(f)
        ext = f.suffix.lower()
        if ext not in IMG_EXT | VIDEO_EXT:
            raise SystemExit(f"unsupported drawing file: {f}")
        if target is not None and len(files) == 1:
            sid = target["id"]
        else:
            sid = next_scene_id({"scenes": scenes})
        dst = ddir / f"{sid}{ext}"
        if f.resolve() != dst.resolve():
            shutil.copy2(f, dst)
        rel = dst.relative_to(ldir).as_posix()
        entry = {"type": "drawing", "title": title or f.stem.replace("_", " ")}
        if ext in VIDEO_EXT:
            entry["video"] = rel
        else:
            entry["image"] = rel
            entry["reveal"] = reveal
        if target is not None and len(files) == 1:
            target.update(entry)
        else:
            scenes.append({"id": sid, **entry, "narration": ["(write the narration for this drawing)"]})
        made.append({"scene": sid, "file": rel})
    write_spec(ldir, d)
    return {"drawings": made}


# ------------------------------------------------------------------------------------------------ manim
def import_manim(lesson: Path, file: Path, cls: str | None = None, scene: str | None = None,
                 renderer: str | None = None) -> dict:
    ldir = lesson_dir(lesson)
    file = Path(file)
    mdir = ldir / "manim"
    mdir.mkdir(parents=True, exist_ok=True)
    dst = mdir / file.name
    if file.resolve() != dst.resolve():
        shutil.copy2(file, dst)
    if not cls:
        names = re.findall(r"^class\s+(\w+)\s*\(\s*[\w.]*(?:Scene|Slide)\s*\)", dst.read_text(encoding="utf-8"), re.M)
        if len(names) != 1:
            raise SystemExit(f"found scene classes {names or 'none'} in {dst.name}; pass --class <Name>")
        cls = names[0]
    d = read_spec(ldir)
    scenes = d.setdefault("scenes", [])
    target = find_scene(d, scene)
    entry = {"type": "manim", "file": dst.relative_to(ldir).as_posix(), "scene_class": cls}
    if renderer:
        entry["renderer"] = renderer
    if target is not None:
        target.update(entry)
        sid = target["id"]
    else:
        sid = next_scene_id(d)
        scenes.append({"id": sid, **entry, "title": cls, "narration": ["(write the narration for this scene)"]})
    write_spec(ldir, d)
    return {"scene": sid, "file": entry["file"], "scene_class": cls}


# ------------------------------------------------------------------------------------------------ capcut
def capcut_import(ctx, final: Path, signoff: str | None = None) -> dict:
    """Bring back the finished CapCut export: it becomes the deliverable (export/<slug>_final.mp4) and the edit is
    recorded as a human edit pass for the YPP audit."""
    from datetime import datetime
    final = Path(final)
    if not final.exists():
        raise SystemExit(f"file not found: {final}")
    ctx.export.mkdir(parents=True, exist_ok=True)
    dst = ctx.export / f"{ctx.lesson.slug}_final{final.suffix.lower()}"
    shutil.copy2(final, dst)
    info = {"file": str(dst), "source": str(final), "at": datetime.now().isoformat(timespec="seconds")}
    try:
        from .util import duration
        info["seconds"] = round(duration(dst), 2)
    except Exception:
        pass
    write_json(ctx.work / "capcut_final.json", info)
    from .review import ypp
    ypp.signoff(ctx.work, signoff or f"CapCut edit imported: {final.name}")
    return info


# ------------------------------------------------------------------------------------------------ assist
def assist_review(ctx) -> Path:
    """List every machine-made piece in assist mode and suggest scene splits (never applied automatically)."""
    from .voice import stage
    lesson = ctx.lesson
    man = stage.load(ctx.work) or {}
    suggestions = []
    for sc in lesson.scenes:
        words = sum(len(l.text.split()) for l in sc.lines)
        if len(sc.lines) >= 6 or words > 140:
            half = max(1, len(sc.lines) // 2)
            suggestions.append({"scene": sc.id, "lines": len(sc.lines), "words": words,
                                "suggestion": f"consider splitting {sc.id} after {sc.lines[half - 1].id} "
                                              f"(long scene: vary the visual)"})
    write_json(ctx.work / "assist_suggestions.json", suggestions)
    lines = man.get("lines", {})
    md = [f"# Assist review — {lesson.title}", "",
          "Assist mode assembles the video **only from your assets**. Nothing below changes your teaching content.",
          "Review each machine-made piece and approve it before publishing.", "",
          "## Machine-made pieces (review)", "",
          "* Captions (export/*.srt): timed from your script and recordings.",
          "* Chapters (export/chapters.txt): from your scene titles / chapter names.",
          "* YouTube metadata (export/youtube.md): from your title, summary and chapters.",
          "* Timing: scene lengths follow your narration.", ""]
    srcs: dict = {}
    for k, v in lines.items():
        srcs.setdefault(v.get("source"), []).append(k)
    md += ["## Voice sources", ""] + [f"* {k}: {len(v)} line(s)" for k, v in sorted(srcs.items(), key=lambda x: str(x[0]))]
    low = [k for k, v in lines.items() if v.get("coverage") is not None and v["coverage"] < 0.7]
    if low:
        md += ["", f"Lines whose alignment is uncertain (listen to them): {', '.join(low)}"]
    md += ["", "## Scene split suggestions (not applied)", ""]
    md += [f"* {x['suggestion']}" for x in suggestions] or ["* none"]
    from . import modes
    a = modes.human_assets(lesson, ctx.work, man)
    md += ["", "## Your assets", "",
           f"* slides scenes: {', '.join(a['slides_scenes']) or '-'}",
           f"* drawing scenes: {', '.join(a['drawing_scenes']) or '-'}",
           f"* hand-written Manim scenes: {', '.join(a['custom_manim_scenes']) or '-'}",
           f"* library scenes: {', '.join(a['library_scenes']) or '-'}",
           f"* voice files: {', '.join(a['voice_files']) or '-'}",
           f"* CapCut final: {a['capcut_final'] or '-'}", "",
           "Approve with: uv run evf review <lesson> --approve. Sign off your edit with: "
           "uv run evf ypp <lesson> --signoff \"checked assist pieces\".", ""]
    ctx.export.mkdir(parents=True, exist_ok=True)
    p = ctx.export / "ASSIST_REVIEW.md"
    p.write_text("\n".join(md), encoding="utf-8")
    return p
