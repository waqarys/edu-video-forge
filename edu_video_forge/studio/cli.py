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
    ctx = PL.context(a.lesson, cli_overrides(a), getattr(a, "voice_mode", None), getattr(a, "brand", None))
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


if __name__ == "__main__":
    sys.exit(main())
