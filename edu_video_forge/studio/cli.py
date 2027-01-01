"""Course studio CLI (ported from edu-mac-forge, Windows-first).

  edu-video-forge doctor | brands | engines | new-course | write | plan | mix | prep | voice | visuals | render | review
                  | ypp | package | all
  edu-video-forge course build <course> | course ypp <course>
Also available as `evf ...` and `python -m edu_video_forge.studio ...`. The legacy `edu-video-forge generate` is unchanged.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .config import ROOT
from .util import LOG, setup_logging


def load_env():
    for p in (ROOT / ".env", Path.cwd() / ".env"):
        if p.exists():
            for line in p.read_text(encoding="utf-8").splitlines():
                if "=" in line and not line.lstrip().startswith("#"):
                    k, v = line.split("=", 1)
                    v = v.strip()
                    if v[:1] in ("'", '"') and v[:1] in v[1:]:          # quoted value: keep '#' inside quotes
                        v = v[1:v.index(v[0], 1)]
                    else:                                              # unquoted: drop inline "# comment"
                        v = v.split(" #", 1)[0].split("\t#", 1)[0].strip()
                        v = "" if v.startswith("#") else v
                    if v:
                        os.environ.setdefault(k.strip(), v)


def cli_overrides(a) -> dict:
    o = {"video": {}}
    if getattr(a, "quality", None):
        o["video"]["quality"] = a.quality
    if getattr(a, "codec", None):
        o["video"]["codec"] = a.codec
    if getattr(a, "workers", None):
        o["video"]["workers"] = a.workers
    if getattr(a, "encoder", None):
        o["video"]["encoder"] = a.encoder
    if getattr(a, "no_music", False):
        o["audio"] = {"music": "none"}
    if getattr(a, "blender_backend", None):
        o["blender"] = {"backend": a.blender_backend}
    if getattr(a, "terminal_style", None):
        o["terminal"] = {"style": a.terminal_style}
    return o


PROVIDERS = ["elevenlabs", "kokoro", "edge", "sapi", "say", "espeak"]
ENCODERS = ["auto", "software", "h264_nvenc", "hevc_nvenc", "h264_videotoolbox", "hevc_videotoolbox", "h264_qsv",
            "h264_amf", "libx264", "libx265"]
STYLES = ["auto", "bash", "zsh", "powershell", "wt", "cmd"]


def _utf8_reexec(argv) -> int | None:
    """Windows consoles default to a legacy code page; re-run once in Python UTF-8 mode so narration with
    "²", "→", emoji etc. never hits UnicodeEncodeError. No-op elsewhere or when already in UTF-8 mode."""
    if os.name != "nt" or sys.flags.utf8_mode or os.environ.get("EVF_NO_REEXEC"):
        return None
    import subprocess
    env = {**os.environ, "PYTHONUTF8": "1", "EVF_NO_REEXEC": "1"}
    return subprocess.call([sys.executable, "-X", "utf8", "-m", "edu_video_forge.studio", *(argv if argv is not None else sys.argv[1:])], env=env)


def main(argv=None) -> int:
    rc = _utf8_reexec(argv)
    if rc is not None:
        return rc
    load_env()
    ap = argparse.ArgumentParser(prog="edu-video-forge", description="Course studio: course/lesson spec -> branded "
                                 "programming-education videos (YouTube playlists + Udemy courses)")
    ap.add_argument("-v", "--verbose", action="store_true")
    sub = ap.add_subparsers(dest="cmd", required=True)
    dp = sub.add_parser("doctor", help="check GPU/CUDA/NVENC, Blender, TeX, OBS, models, fonts, keys, remote Mac")
    dp.add_argument("--blender-gpu", action="store_true", help="also ask Blender which Cycles GPU backends it sees (slow)")
    dp.add_argument("--remote", action="store_true", help="also test the remote Blender host (SSH)")
    sub.add_parser("brands", help="list brand profiles (brands/<name>/brand.yaml)")
    sub.add_parser("engines", help="visual engines on this machine: Manim (Cairo/OpenGL), ModernGL shaders, WebGL, Blender")

    nc = sub.add_parser("new-course", help="scaffold courses/<id>/course.yaml (+ lessons from a TOC)")
    nc.add_argument("id")
    nc.add_argument("--title", required=True)
    nc.add_argument("--target", choices=["youtube", "udemy"], default="youtube")
    nc.add_argument("--voice", choices=["tts", "own", "camera"], default="tts")
    nc.add_argument("--toc", type=Path, help="markdown table of contents (# module / - lesson)")
    nc.add_argument("--brand", help="brand profile for this course (default: studio.yaml brand)")

    w = sub.add_parser("write", help="LLM-draft a lesson.yaml from an outline and/or source material you own")
    w.add_argument("course", type=Path)
    w.add_argument("lesson_id")
    w.add_argument("--title")
    w.add_argument("--outline", type=Path, help="outline markdown (default lessons/<id>/outline.md)")
    w.add_argument("--source", type=Path, help="book chapter / notes / notebook / repo folder (default: course.yaml source:)")
    w.add_argument("--pages", help="PDF page range when --source is a PDF, e.g. 108-137 or 93-107,139-153")
    w.add_argument("--provider", choices=["anthropic", "openai", "openrouter", "ollama", "offline"], dest="llm_provider")
    w.add_argument("--model")
    w.add_argument("--dry-run", action="store_true", help="print the prompt only")

    def lesson_cmd(name, help_):
        p = sub.add_parser(name, help=help_)
        p.add_argument("lesson", type=Path, help="lesson folder or lesson.yaml")
        p.add_argument("--quality", choices=["720p", "1080p", "1440p", "4k"])
        p.add_argument("--codec", choices=["h264", "hevc"])
        p.add_argument("--workers", type=int)
        p.add_argument("--voice-mode", choices=["tts", "own", "camera"], help="force one voice mode for every line")
        p.add_argument("--brand", help="brand profile (brands/<name>): practical_guide | classic | ...")
        p.add_argument("--encoder", choices=ENCODERS, help="final encoder (default auto: NVENC > VideoToolbox > x264)")
        p.add_argument("--blender-backend", choices=["local", "remote", "auto"], help="Blender render backend")
        p.add_argument("--terminal-style", choices=STYLES, help="terminal scene look (auto: powershell on Windows)")
        p.add_argument("--no-music", action="store_true")
        p.add_argument("--mode", choices=["manual", "assist", "auto"],
                       help="production mode (default: lesson/course/studio.yaml mode, else auto)")
        p.add_argument("--allow-tts", action="store_true", help="manual mode: explicitly allow TTS for lines without a recording")
        return p

    lesson_cmd("plan", "print the timeline plan")
    lesson_cmd("mix", "visual-variety report: engine timeline, long flat stretches, pattern interrupts to add")
    p = lesson_cmd("ypp", "YPP safety audit (anti-'AI slop' guardrails) -> export/YPP.md; exit 1 on errors")
    p.add_argument("--signoff", metavar="NOTE", help="record your human edit pass (CapCut/Resolve) for this lesson")
    p.add_argument("--by", default="", help="who did the edit pass (with --signoff)")
    p.add_argument("--json", action="store_true", help="print the audit as JSON")
    lesson_cmd("prep", "validate, run code, write recording script/teleprompter/OBS collection")
    p = lesson_cmd("voice", "TTS / own-voice / camera ingest -> per-line clips")
    p.add_argument("--provider", choices=PROVIDERS)
    p = lesson_cmd("visuals", "render scenes (cached per scene)")
    p.add_argument("--force", action="store_true")
    p.add_argument("--only", nargs="*", help="scene ids to re-render")
    lesson_cmd("render", "mix audio + assemble + encode + captions")
    p = lesson_cmd("review", "automatic checks + contact frames")
    p.add_argument("--approve", action="store_true")
    p = lesson_cmd("package", "thumbnail, YouTube metadata, FCPXML/CapCut/OBS edit package")
    p.add_argument("--force", action="store_true")
    p = lesson_cmd("all", "prep -> voice -> visuals -> render -> review -> package")
    p.add_argument("--provider", choices=PROVIDERS)
    p.add_argument("--force", action="store_true")

    # ---------------------------------------------------------------- manual / assist creator workflow
    nl = sub.add_parser("new-lesson", help="scaffold a manual/assist lesson (script.md, folders for slides, voice, drawings, Manim)")
    nl.add_argument("course", type=Path, help="course folder, e.g. courses/class3-maths (created if missing)")
    nl.add_argument("lesson_id")
    nl.add_argument("--title", required=True)
    nl.add_argument("--mode", choices=["manual", "assist", "auto"], default="manual")
    nl.add_argument("--subject", default="maths",
                    choices=["maths", "science", "physics", "chemistry", "biology", "english", "hindi", "marathi",
                             "history", "geography", "economics", "computer"])
    nl.add_argument("--language", help="spoken language code: en | hi | mr (default from subject/course)")

    sc_ = sub.add_parser("script", help="narration sheet + teleprompter for recording; --from script.md puts your script into lesson.yaml")
    sc_.add_argument("lesson", type=Path)
    sc_.add_argument("--from", dest="from_md", type=Path, help="your script.md")
    sc_.add_argument("--export", action="store_true", help="write script.md from the current lesson.yaml")
    sc_.add_argument("--mode", choices=["manual", "assist", "auto"])

    im = sub.add_parser("import", help="import your assets: slides | voice | drawing | manim")
    ims = im.add_subparsers(dest="kind", required=True)
    a1 = ims.add_parser("slides", help="PPTX / PDF / PNG / JPG / SVG slides -> slides/ + slides scene(s)")
    a1.add_argument("lesson", type=Path)
    a1.add_argument("files", nargs="+", type=Path)
    a1.add_argument("--scene", help="put the slides into this existing scene id")
    a1.add_argument("--per-slide", action="store_true", help="one scene per slide (each with its own narration)")
    a1.add_argument("--title")
    a2 = ims.add_parser("voice", help="your recordings: one take, per scene (--scene) or per line (--line)")
    a2.add_argument("lesson", type=Path)
    a2.add_argument("files", nargs="+", type=Path)
    a2.add_argument("--scene")
    a2.add_argument("--line", help="line id, e.g. s03_L02")
    a2.add_argument("--take", action="store_true", help="one long read of the whole script -> voice/take.<ext>")
    a3 = ims.add_parser("drawing", help="tablet drawings (PNG/JPG/SVG) or OBS pen recordings (MP4/MKV/MOV)")
    a3.add_argument("lesson", type=Path)
    a3.add_argument("files", nargs="+", type=Path)
    a3.add_argument("--scene", help="use this existing scene id")
    a3.add_argument("--reveal", choices=["none", "whiteboard", "pen"], default="none")
    a3.add_argument("--title")
    a4 = ims.add_parser("manim", help="register your own Manim scene file")
    a4.add_argument("lesson", type=Path)
    a4.add_argument("file", type=Path)
    a4.add_argument("--class", dest="cls", help="scene class name (auto-detected if the file has exactly one)")
    a4.add_argument("--scene", help="replace this existing scene id")
    a4.add_argument("--renderer", choices=["cairo", "opengl"])

    pv = lesson_cmd("preview", "render one scene only (fast check while you create)")
    pv.add_argument("scene", help="scene id, e.g. s03")
    pv.add_argument("--force", action="store_true")

    cc = sub.add_parser("capcut", help="CapCut: export the edit package, or import your finished CapCut export")
    ccs = cc.add_subparsers(dest="sub", required=True)
    ce = ccs.add_parser("export", help="write export/edit/capcut (per-scene clips, voice, markers, retention recipe)")
    ce.add_argument("lesson", type=Path)
    ci = ccs.add_parser("import", help="bring back the finished CapCut export for final packaging + YPP sign-off")
    ci.add_argument("lesson", type=Path)
    ci.add_argument("file", type=Path)
    ci.add_argument("--signoff", help="note for the YPP sign-off (default: CapCut edit imported)")

    for nm, hlp in (("manual", "manual pipeline: offline, no TTS; your script, voice, slides, drawings, Manim, CapCut"),
                    ("assist", "creator-assisted pipeline from YOUR assets + export/ASSIST_REVIEW.md")):
        mp = lesson_cmd(nm, hlp)
        mp.add_argument("--force", action="store_true")
        mp.add_argument("--provider", choices=PROVIDERS)

    mn = sub.add_parser("manim", help="subject Manim library: list templates, preview one, render the gallery")
    mns = mn.add_subparsers(dest="sub", required=True)
    ml = mns.add_parser("list", help="list library templates")
    ml.add_argument("--subject")
    ml.add_argument("--json", action="store_true")
    mg = mns.add_parser("gallery", help="render a preview PNG of every template + index.html")
    mg.add_argument("--subject")
    mg.add_argument("--theme", default="auto")
    mg.add_argument("--out", type=Path)
    mg.add_argument("--quality", choices=["480p", "720p", "1080p"], default="480p")
    mg.add_argument("--workers", type=int, default=4)
    mg.add_argument("--renderer", choices=["cairo", "opengl"], default="cairo")
    mpr = mns.add_parser("preview", help="render one template to PNG or MP4 with your params")
    mpr.add_argument("template")
    mpr.add_argument("--params", help="JSON dict or path to a JSON/YAML file")
    mpr.add_argument("--theme", default="auto")
    mpr.add_argument("--out", type=Path)
    mpr.add_argument("--video", action="store_true", help="render the clip instead of the last frame")
    mpr.add_argument("--seconds", type=float, default=8.0)
    mpr.add_argument("--renderer", choices=["cairo", "opengl"], default="cairo")

    cb = sub.add_parser("course", help="course-level commands")
    cs = cb.add_subparsers(dest="sub", required=True)
    b = cs.add_parser("build", help="build every specced lesson + playlist manifest + Udemy curriculum")
    b.add_argument("course", type=Path)
    b.add_argument("--export-only", action="store_true", help="skip rendering; just (re)write the course exports")
    b.add_argument("--provider", choices=PROVIDERS)
    b.add_argument("--quality", choices=["720p", "1080p", "1440p", "4k"])
    b.add_argument("--codec", choices=["h264", "hevc"])
    b.add_argument("--encoder", choices=ENCODERS)
    b.add_argument("--brand")
    b.add_argument("--blender-backend", choices=["local", "remote", "auto"])
    y = cs.add_parser("ypp", help="YPP safety audit for every specced lesson + series pacing/Shorts/template checks")
    y.add_argument("course", type=Path)
    y.add_argument("--json", action="store_true")

    a = ap.parse_args(argv)
    setup_logging(a.verbose)

    rc = dispatch_creator(a)
    if rc is not None:
        return rc
    if a.cmd == "doctor":
        from .doctor import main as d
        return d(blender_gpu=a.blender_gpu, remote=a.remote)
    if a.cmd == "brands":
        from .visuals import theme
        for n in theme.available():
            p = theme.load_profile(n)
            print(f"{n:<16} {p['label']:<28} accent {p['colors']['accent']}  fonts {p['fonts']['display']} / {p['fonts']['mono']}")
        return 0
    if a.cmd == "engines":
        from .gpu import nvidia
        from .visuals.engines import ENGINES, hardware_notes, probe
        for name, st in probe().items():
            print(f"{'+' if st['ok'] else '!'} {name:<9} {ENGINES[name]['label']:<26} {st['detail']}"
                  + ("" if st["ok"] else f"   -> {ENGINES[name]['install']}"))
        print()
        for n in hardware_notes(nvidia()):
            print(f"* {n}")
        return 0
    if a.cmd == "new-course":
        from .scaffold import new_course
        print(new_course(a.id, a.title, a.target, a.voice, a.toc, brand=a.brand))
        return 0
    if a.cmd == "write":
        from .config import base_config, resolve
        from .spec import load_course
        from .write.llm import draft
        course = load_course(a.course)
        cfg = resolve(base_config(), course.target, course.defaults, {}, None)
        ol = a.outline or (course.dir / "lessons" / a.lesson_id / "outline.md")
        outline = ol.read_text(encoding="utf-8") if ol.exists() else ""
        source = a.source
        if source is None and course.meta.get("source"):
            source = Path(str(course.meta["source"]))
        print(draft(course.dir, a.lesson_id, a.title or a.lesson_id.replace("-", " ").title(), outline, source, cfg,
                    a.llm_provider, a.model, a.dry_run, pages=a.pages))
        return 0
    if a.cmd == "course":
        return course_ypp(a) if a.sub == "ypp" else course_build(a)

    from . import pipeline as PL
    ctx = PL.context(a.lesson, cli_overrides(a), getattr(a, "voice_mode", None), getattr(a, "brand", None),
                     mode=getattr(a, "mode", None), allow_tts=getattr(a, "allow_tts", False))
    from . import modes as _modes
    if a.cmd in ("manual", "assist"):
        ctx.cfg["mode"] = a.cmd
    _guard = _modes.offline_guard(ctx.cfg.get("mode") == "manual")
    _guard.__enter__()
    if a.cmd == "plan":
        pl = PL.current_plan(ctx)
        for s in pl["scenes"]:
            print(f"{s['id']}  {s['type']:<9} {s['start']:7.2f}s +{s['duration']:6.2f}s  {len(s['beats'])} beats  {s['title']}")
        print(f"total {pl['total']:.1f}s{' (estimated — run voice)' if pl['estimated'] else ''}")
    elif a.cmd == "mix":
        from .util import read_json
        from .visuals import mixer
        pl = PL.current_plan(ctx)
        segs = mixer.timeline(ctx.lesson, pl, read_json(ctx.work / "visuals" / "index.json"))
        print(mixer.report(ctx.lesson, segs, ctx.cfg))
    elif a.cmd == "ypp":
        from .review import ypp
        if a.signoff:
            print(ypp.signoff(ctx.work, a.signoff, a.by))
        r = PL.ypp_audit(ctx)
        if a.json:
            print(json.dumps(r, indent=2, default=str))
        else:
            print(f"YPP {r['status'].upper()}  score {r['score']}/100  gate {r['gate']}  ->  {ctx.export / 'YPP.md'}")
            for i in r["items"]:
                print(f"  {i['level']:<5} {i['code']:<22} {i['msg']}")
        return 1 if r["status"] == "fail" else 0
    elif a.cmd == "prep":
        PL.prep(ctx)
    elif a.cmd == "voice":
        PL.voice(ctx, a.provider)
    elif a.cmd == "visuals":
        PL.visuals(ctx, a.force, a.only)
    elif a.cmd == "render":
        print(PL.render(ctx))
    elif a.cmd == "review":
        r = PL.review(ctx, a.approve)
        return 1 if r["status"] == "fail" else 0
    elif a.cmd == "package":
        print(PL.package(ctx, a.force))
    elif a.cmd == "all":
        print(PL.all_stages(ctx, a.provider, a.force))
    return 0


def course_ypp(a) -> int:
    from . import pipeline as PL
    from .config import base_config, resolve
    from .review import ypp
    from .spec import load_course
    course = load_course(a.course)
    cfg = resolve(base_config(), course.target, course.defaults, {}, None)
    r = ypp.audit_course(course, cfg, PL.WORK / course.id)
    out = PL.WORK / course.id / "_course_export"
    out.mkdir(parents=True, exist_ok=True)
    (out / "YPP_COURSE.md").write_text(ypp.course_markdown(r), encoding="utf-8")
    from .util import write_json
    write_json(out / "ypp_course.json", r)
    if a.json:
        print(json.dumps(r, indent=2, default=str))
    else:
        print(ypp.course_markdown(r))
        print(f"-> {out / 'YPP_COURSE.md'}")
    return 1 if r["status"] == "fail" else 0


def course_build(a) -> int:
    from . import pipeline as PL
    from .config import base_config, resolve
    from .package.course_export import build
    from .spec import load_course, load_lesson
    course = load_course(a.course)
    items = []
    for mod, ldir in course.lesson_dirs():
        if not (ldir / "lesson.yaml").exists():
            LOG.info("course: %s has no lesson.yaml yet (planned)", ldir.name)
            items.append((mod, None, None))
            continue
        lesson = load_lesson(ldir, course, mod.id)
        ctx = PL.context(ldir, cli_overrides(a), brand=a.brand)
        if not a.export_only:
            try:
                PL.all_stages(ctx, a.provider)
            except SystemExit as e:
                LOG.error("course: %s stopped: %s", lesson.id, e)
        items.append((mod, lesson, ctx.work))
    cfg = resolve(base_config(), course.target, course.defaults, {}, None)
    res = build(course, items, cfg, PL.WORK / course.id / "_course_export")
    print(json.dumps(res, indent=2))
    return 0




def dispatch_creator(a):
    """Manual/assist creator commands. Returns None if a.cmd is not one of them."""
    from . import creator as C
    if a.cmd == "new-lesson":
        p = C.new_lesson(a.course, a.lesson_id, a.title, a.mode, a.subject, a.language)
        print(p)
        print((p / "README.md").read_text(encoding="utf-8"))
        return 0
    if a.cmd == "script":
        from . import pipeline as PL
        ldir = C.lesson_dir(a.lesson)
        if a.from_md:
            r = C.apply_script_md(ldir, a.from_md)
            print(f"script applied: changed {r['changed'] or '-'}, added {r['added'] or '-'} (backup {r['backup']})")
        if a.export:
            print(C.write_script_md(ldir))
        ctx = PL.context(ldir, mode=a.mode)
        info = C.narration_sheet(ctx)
        print(f"narration sheet: {info['sheet']}\nteleprompter:    {info['teleprompter']}")
        return 0
    if a.cmd == "import":
        if a.kind == "slides":
            r = C.import_slides(a.lesson, a.files, a.scene, a.per_slide, a.title)
            print(f"imported {len(r['slides'])} slide(s) -> scenes {', '.join(r['scenes'])}")
        elif a.kind == "voice":
            r = C.import_voice(a.lesson, a.files, a.scene, a.line, a.take)
            print("imported voice: " + ", ".join(r))
        elif a.kind == "drawing":
            r = C.import_drawing(a.lesson, a.files, a.scene, a.reveal, a.title)
            print("imported drawings: " + ", ".join(f"{x['scene']} <- {x['file']}" for x in r["drawings"]))
        elif a.kind == "manim":
            r = C.import_manim(a.lesson, a.file, a.cls, a.scene, a.renderer)
            print(f"registered {r['file']}:{r['scene_class']} as scene {r['scene']}")
        return 0
    if a.cmd == "preview":
        from . import pipeline as PL
        ctx = PL.context(a.lesson, cli_overrides(a), mode=a.mode, allow_tts=a.allow_tts)
        from . import modes
        with modes.offline_guard(ctx.cfg.get("mode") == "manual"):
            if not (ctx.work / "voice" / "manifest.json").exists():
                PL.voice(ctx)
            PL.visuals(ctx, force=True, only=[a.scene])
        out = ctx.work / "visuals" / f"{a.scene}.mp4"
        png = ctx.work / "visuals" / f"{a.scene}_preview.png"
        from .util import run, read_json, duration
        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{max(0.0, duration(out) * 0.85):.2f}", "-i", out, "-frames:v", "1", png])
        idx = read_json(ctx.work / "visuals" / "index.json", {})
        print(f"{out}  (route {idx.get(a.scene, {}).get('route')})\npreview frame: {png}")
        return 0
    if a.cmd == "capcut":
        from . import pipeline as PL
        ctx = PL.context(a.lesson)
        if a.sub == "export":
            PL.package(ctx, force=True)
            print(ctx.export / "edit" / "capcut")
        else:
            info = C.capcut_import(ctx, a.file, a.signoff)
            print(f"final video: {info['file']}  (CapCut edit recorded as human edit pass)")
        return 0
    if a.cmd in ("manual", "assist"):
        from . import pipeline as PL
        ctx = PL.context(a.lesson, cli_overrides(a), mode=a.cmd, allow_tts=a.allow_tts)
        from . import modes
        with modes.offline_guard(a.cmd == "manual"):
            out = PL.all_stages(ctx, a.provider, a.force)
        if a.cmd == "assist":
            print(C.assist_review(ctx))
        final = read_final(ctx)
        print(final or out)
        return 0
    if a.cmd == "manim":
        from ..manim_lib.core import load_all
        reg = load_all()
        if a.sub == "list":
            rows = [v for v in reg.values() if not a.subject or v["subject"] == a.subject
                    or (a.subject in ("hindi", "marathi") and v["subject"] == "devanagari")]
            if a.json:
                print(json.dumps([{k: v[k] for k in ("name", "subject", "desc", "defaults")} for v in rows],
                                 indent=2, ensure_ascii=False))
            else:
                cur = None
                for v in rows:
                    if v["subject"] != cur:
                        cur = v["subject"]
                        print(f"\n[{cur}]")
                    print(f"  {v['name']:<38} {v['desc']}")
                print(f"\n{len(rows)} templates")
            return 0
        from ..manim_lib import gallery as G
        from .pipeline import WORK
        if a.sub == "gallery":
            out = a.out or WORK / "manim-gallery"
            res = G.gallery(out, a.subject, a.theme, a.quality, a.workers, a.renderer)
            bad = [k for k, v in res.items() if not v["ok"]]
            print(f"gallery: {sum(v['ok'] for v in res.values())}/{len(res)} templates rendered -> {out / 'index.html'}")
            for k in bad:
                print(f"  FAILED {k}: {res[k]['error'][-300:]}")
            return 1 if bad else 0
        params = {}
        if a.params:
            pp = Path(a.params)
            params = yaml_load(pp) if pp.exists() else json.loads(a.params)
        out = a.out or (WORK / "manim-preview" / (a.template + (".mp4" if a.video else ".png")))
        ok, err = G.render_one(a.template, Path(out), a.theme, "1080p", params, a.renderer, a.seconds, still=not a.video)
        print(out if ok else err)
        return 0 if ok else 1
    return None


def yaml_load(p):
    import yaml
    return yaml.safe_load(Path(p).read_text(encoding="utf-8")) or {}


def read_final(ctx):
    from .util import read_json
    f = read_json(ctx.work / "capcut_final.json")
    return f.get("file") if f else None


if __name__ == "__main__":
    sys.exit(main())
