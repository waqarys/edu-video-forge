"""Stage orchestration. Every stage reads/writes work/<course>/<lesson>/ and is safe to re-run (cached per scene)."""
from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from . import plan as P
from .config import ROOT, base_config, resolve
from .spec import Lesson, load_lesson
from .util import LOG, Timings, read_json, sha, write_json

WORK = Path(os.environ.get("EVF_WORK") or os.environ.get("FORGE_WORK") or ROOT / "work")


@dataclass
class Ctx:
    lesson: Lesson
    cfg: dict
    work: Path

    @property
    def export(self) -> Path:
        return self.work / "export"


def context(lesson_path, cli: dict | None = None, voice_mode: str | None = None, brand: str | None = None,
            mode: str | None = None, allow_tts: bool = False) -> Ctx:
    lesson = load_lesson(Path(lesson_path))
    if voice_mode:                          # CLI override: force every line to one mode (handy for drafts)
        for s in lesson.scenes:
            s.voice = voice_mode
            for l in s.lines:
                l.voice = voice_mode
    course_defaults = lesson.course.defaults if lesson.course else {}
    lesson_cfg = dict(lesson.config)
    b = brand or lesson.meta.get("brand") or (lesson.course.meta.get("brand") if lesson.course else None)
    if b:
        lesson_cfg["brand"] = b
    cfg = resolve(base_config(), lesson.target, course_defaults, lesson_cfg, cli)
    from .visuals import theme
    theme.apply(cfg["brand"])                # module tokens + EVF_BRAND for the Manim subprocesses
    from . import modes
    cfg["mode"] = modes.resolve_mode(lesson, cfg, mode)
    cfg["allow_tts"] = modes.allow_tts(lesson, cfg, allow_tts)
    work = WORK / (lesson.course.id if lesson.course else "_single") / lesson.id
    work.mkdir(parents=True, exist_ok=True)
    return Ctx(lesson, cfg, work)


def current_plan(ctx: Ctx) -> dict:
    from .voice import stage
    man = stage.load(ctx.work)
    secs, gaps = stage.line_secs(man) if man else ({}, {})
    lesson_ids = {l.id for l in ctx.lesson.lines}
    secs = {k: v for k, v in secs.items() if k in lesson_ids}
    pl = P.build(ctx.lesson, ctx.cfg, secs, line_gaps=gaps)
    write_json(ctx.work / "plan.json", pl)
    return pl


def siblings(ctx: Ctx) -> list:
    """The other specced lessons of the course (YPP cross-checks: near-duplicate scripts, template repeats, pacing)."""
    from .spec import load_lesson
    c = ctx.lesson.course
    if not c:
        return []
    out = []
    for m, d in c.lesson_dirs():
        if (d / "lesson.yaml").exists() and d.resolve() != ctx.lesson.dir.resolve():
            try:
                out.append(load_lesson(d, c, m.id))
            except Exception as e:                     # a broken sibling spec must not block this lesson
                LOG.warning("ypp: skipping sibling %s (%s)", d.name, e)
    return out


def live_webgl_pages(ctx: Ctx, plan: dict) -> list[Path]:
    """Write the lesson's Three.js pages to recording/webgl/ so OBS can drive them live before anything renders."""
    from .visuals import webgl
    from .visuals.render import brand_colors
    out = []
    for sc in ctx.lesson.scenes:
        if sc.type != "webgl":
            continue
        dur = next((s["duration"] for s in plan["scenes"] if s["id"] == sc.id), 10.0)
        try:
            out.append(webgl.write_page(ctx.lesson, sc, ctx.cfg, ctx.lesson.dir / "recording" / "webgl", dur, brand_colors()))
        except Exception as e:
            LOG.warning("%s: webgl page not written (%s)", sc.id, e)
    return out


def prep(ctx: Ctx) -> dict:
    """Validate spec, run the lesson's code for real, write recording script + teleprompter + human hooks + live WebGL
    pages + OBS collection."""
    from .package import hooks, obs
    from .visuals.codeexec import scene_exec
    from .voice import sheet
    pl = current_plan(ctx)
    ex = {}
    for sc in ctx.lesson.scenes:
        r = scene_exec(ctx.lesson, sc, ctx.work / "exec", (ctx.cfg.get("terminal") or {}).get("style"))
        if r:
            ex[sc.id] = r
    write_json(ctx.work / "exec.json", ex)
    rec = ctx.lesson.dir / "recording"
    info = sheet.write(ctx.lesson, pl, rec)
    hooks.write(ctx.lesson, pl, rec, ctx.cfg)
    pages = live_webgl_pages(ctx, pl)
    shutil.copytree(rec, ctx.work / "recording", dirs_exist_ok=True)
    obs.write(rec / "obs-scene-collection.json", rec / "teleprompter.txt", rec / "teleprompter.html",
              ctx.cfg["video"]["width"], ctx.cfg["video"]["height"], cam=ctx.cfg.get("camera"),
              webgl_page=pages[0] if pages else None)
    LOG.info("prep: %d scenes, %d lines, est. %.1f min; recording script %s", len(ctx.lesson.scenes),
             len(ctx.lesson.lines), pl["total"] / 60, info["script"])
    return {"plan": pl, "exec": ex}


def voice(ctx: Ctx, provider: str | None = None) -> dict:
    from .voice import stage
    man = stage.run(ctx.lesson, ctx.cfg, ctx.work, WORK / "_cache" / "tts", provider)
    current_plan(ctx)
    return man


def visuals(ctx: Ctx, force: bool = False, only: list | None = None) -> dict:
    from .visuals.render import render_all
    pl = current_plan(ctx)
    ex = read_json(ctx.work / "exec.json") or prep(ctx)["exec"]
    return render_all(ctx.lesson, ctx.cfg, pl, ctx.work, ex, force=force, only=only)


def render(ctx: Ctx) -> Path:
    from .audio.mix import mix
    from .render.assemble import assemble
    from .render.captions import write_srt
    from .visuals.render import scene_events
    from .voice import stage
    pl = current_plan(ctx)
    man = stage.load(ctx.work)
    vis = read_json(ctx.work / "visuals" / "index.json")
    if not man or not vis:
        raise SystemExit("run `evf voice` and `evf visuals` first (or `evf all`)")
    events = {s["id"]: scene_events(ctx.work, s["id"]) for s in pl["scenes"]}
    m = mix(pl, man, events, ctx.cfg, ctx.work / "audio", seed=int(sha(ctx.lesson.id)[:6], 16))
    ctx.export.mkdir(parents=True, exist_ok=True)
    q = ctx.cfg["video"].get("quality", "1080p")
    out = ctx.export / f"{ctx.lesson.slug}{'' if q == '1080p' else '_' + q}.mp4"
    assemble(ctx.lesson, ctx.cfg, pl, vis, man, m["mix"], out, ctx.work)
    write_srt(pl, ctx.export / f"{ctx.lesson.slug}.srt")
    write_json(ctx.work / "render.json", {"video": str(out), "mix": str(m["mix"]), "stems": {k: str(v) for k, v in m["stems"].items()}})
    return out


def contact_frames(ctx: Ctx, video: Path, n_per: int = 1) -> list[Path]:
    from .util import run
    pl = read_json(ctx.work / "plan.json")
    out = []
    fdir = ctx.export / "frames"
    fdir.mkdir(parents=True, exist_ok=True)
    for s in pl["scenes"]:
        t = s["start"] + s["duration"] * 0.8
        p = fdir / f"{s['id']}_{s['type']}.png"
        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", p])
        out.append(p)
    return out


def write_provenance(ctx: Ctx, rev: dict | None = None) -> dict:
    """Record the production mode and the human / AI pieces of this video (export/provenance.json)."""
    from . import modes
    from .voice import stage
    pv = modes.provenance(ctx.lesson, ctx.cfg, ctx.work, stage.load(ctx.work))
    ctx.export.mkdir(parents=True, exist_ok=True)
    write_json(ctx.export / "provenance.json", pv)
    if rev is not None:
        rev["mode"] = pv["mode"]
        rev["provenance"] = pv
    return pv


def ypp_audit(ctx: Ctx, rev: dict | None = None, plan: dict | None = None) -> dict:
    """YouTube Partner Program safety audit (review/ypp.py) -> export/ypp.json + YPP.md."""
    from .review import ypp
    from .voice import stage
    pl = plan or read_json(ctx.work / "plan.json") or current_plan(ctx)
    rev = rev if rev is not None else (read_json(ctx.export / "review.json") or {})
    yr = ypp.audit(ctx.lesson, ctx.cfg, pl, stage.load(ctx.work), rev, siblings(ctx), ctx.work,
                   read_json(ctx.work / "visuals" / "index.json"))
    ypp.write(yr, ctx.export)
    LOG.info("ypp: %s (score %d, gate %s, %d items)", yr["status"].upper(), yr["score"], yr["gate"], len(yr["items"]))
    return yr


def review(ctx: Ctx, approve: bool = False) -> dict:
    from .review import checks, ypp
    from .voice import sheet, stage
    pl = read_json(ctx.work / "plan.json") or current_plan(ctx)
    r = read_json(ctx.work / "render.json") or {}
    video = Path(r["video"]) if r.get("video") else None
    rev = checks.run_checks(ctx.lesson, ctx.cfg, pl, stage.load(ctx.work), read_json(ctx.work / "exec.json", {}),
                            video, ctx.export / f"{ctx.lesson.slug}.srt")
    frames = contact_frames(ctx, video) if video and video.exists() else []
    if (ctx.cfg.get("ypp") or {}).get("enabled", True):
        yr = ypp_audit(ctx, rev, pl)
        ypp.merge_into_review(rev, yr)
    write_provenance(ctx, rev)
    if approve:
        if rev["status"] == "fail":
            raise SystemExit("review has errors; fix them before approving")
        write_json(ctx.work / "approved.json", {"at": datetime.now().isoformat(timespec="seconds"),
                                                 "video_sha": sha(video) if video else None})
    rev["approved"] = (ctx.work / "approved.json").exists()
    checks.write(rev, ctx.export, frames)
    sheet.pickup_list(ctx.lesson, rev, ctx.export / "pickups.md")
    LOG.info("review: %s (%d items)%s", rev["status"].upper(), len(rev["items"]), " · approved" if rev["approved"] else "")
    for i in rev["items"]:
        LOG.info("  %-5s %-14s %s", i["level"], i["code"], i["msg"])
    return rev


def package(ctx: Ctx, force: bool = False) -> Path:
    from .package import edit, metadata, reach
    from .visuals import stills
    rev = read_json(ctx.export / "review.json") or review(ctx)
    if rev["status"] == "fail" and not force:
        raise SystemExit("review FAILED — fix the errors in review.md or pass --force")
    pl = read_json(ctx.work / "plan.json")
    r = read_json(ctx.work / "render.json")
    vis = read_json(ctx.work / "visuals" / "index.json")
    chs = P.chapters(pl)
    yt = metadata.youtube(ctx.lesson, ctx.cfg, chs)
    yt["approved"] = rev.get("approved", False)
    write_json(ctx.export / "youtube.json", yt)
    (ctx.export / "youtube.md").write_text(f"# {yt['title']}\n\n{yt['description']}\n\nTags: {', '.join(yt['tags'])}\n", encoding="utf-8")
    (ctx.export / "chapters.txt").write_text(metadata.chapters_txt(chs), encoding="utf-8")
    th = ctx.lesson.meta.get("thumbnail") or {}
    pref = {"dsa": 0, "code": 1, "concept": 2, "ide": 3, "terminal": 4}
    cands = sorted((pref[s.type], k, s.id) for k, s in enumerate(ctx.lesson.scenes) if s.type in pref)
    frame_scene = th.get("frame_scene") or (cands[0][2] if cands else None)
    frame = ctx.export / "frames" / next((f.name for f in (ctx.export / "frames").glob(f"{frame_scene}_*.png")), "none") if frame_scene else None
    stills.thumbnail(ctx.export / "thumbnail.jpg", th.get("text") or ctx.lesson.title.split(":")[0],
                     th.get("kicker") or (ctx.lesson.course.title.split(":")[0] if ctx.lesson.course else ctx.cfg["channel"].get("name", "").replace("_", " ")),
                     th.get("highlight"), frame)
    edit.build(ctx.lesson, ctx.cfg, pl, vis, {"stems": {k: Path(v) for k, v in r["stems"].items()}}, chs, ctx.export, ctx.work)
    reach.write(ctx.lesson, pl, chs, ctx.cfg, ctx.export, siblings(ctx))
    LOG.info("package: %s", ctx.export)
    return ctx.export


def all_stages(ctx: Ctx, provider: str | None = None, force: bool = False) -> Path:
    t = Timings(ctx.work / "timings.json")
    with t.stage("prep"):
        prep(ctx)
    with t.stage("voice"):
        voice(ctx, provider)
    with t.stage("visuals"):
        visuals(ctx, force=force)
    with t.stage("render"):
        render(ctx)
    with t.stage("review"):
        rev = review(ctx)
    with t.stage("package"):
        package(ctx, force=force)
    return ctx.export
