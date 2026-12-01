"""Visual stage: render every scene to an exact-length silent clip, cached per scene.

Routing per scene:
  capture/ide/colab/jupyter/terminal + captures/<scene>.mov  -> capture.process (zoom/pan/cursor, branded frame)
  blender  + blend/script                                     -> Blender headless, local GPU or remote Mac (blender.py)
  blender/broll + clip(s) in clips/                          -> fitted clip (+ headline lower-third for broll)
  everything else (and any slot with no media yet)            -> Manim template (manim_scenes.py)
"""
from __future__ import annotations

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ..util import LOG, duration, read_json, run, sha, write_json
from . import blender, capture, stills
from . import theme as T

HERE = Path(__file__).parent
TEMPLATE_VERSION = sha(HERE / "manim_scenes.py", HERE / "theme.py", HERE / "capture.py", HERE / "blender.py",
                       *sorted((HERE / "blender_scripts").glob("*.py")))


def child_env() -> dict:
    """Env for Manim subprocesses: repo on PYTHONPATH (works without `pip install -e`), active brand, tool PATH."""
    import os
    from ..config import ROOT
    from ..util import ENV
    env = {**os.environ, "PATH": ENV["PATH"], "EVF_BRAND": T.NAME, "PYTHONIOENCODING": "utf-8"}
    env["PYTHONPATH"] = os.pathsep.join([str(ROOT), env.get("PYTHONPATH", "")]).rstrip(os.pathsep)
    return env


def fit_clip(src: Path, dur: float, out: Path, W: int, H: int, fps: int, mode: str = "freeze") -> Path:
    """Scale/pad any clip or still to WxH and exactly `dur` s (speed-fit, loop, or hold last frame)."""
    is_img = src.suffix.lower() in (".png", ".jpg", ".jpeg")
    if is_img:   # slow Ken Burns push on stills
        n = int(dur * fps)
        vf = (f"scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,crop={W * 2}:{H * 2},"
              f"zoompan=z='min(1.0+0.0009*on,1.15)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s={W}x{H}:fps={fps}")
        run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", src, "-vf", vf, "-t", f"{dur:.3f}", "-c:v", "libx264",
             "-crf", "16", "-pix_fmt", "yuv420p", out])
        return out
    sd = duration(src)
    pre = []
    if mode == "speed" and sd > 0:
        pre = [f"setpts=PTS*{dur / sd:.5f}"]
    elif mode == "loop":
        pre = []
    vf = ",".join(pre + [f"fps={fps}", f"scale={W}:{H}:force_original_aspect_ratio=decrease",
                         f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color={T.INK}", f"tpad=stop_mode=clone:stop_duration={dur + 1}",
                         "setsar=1"])
    loop = ["-stream_loop", "-1"] if mode == "loop" else []
    run(["ffmpeg", "-y", "-v", "error", *loop, "-i", src, "-vf", vf, "-t", f"{dur:.3f}", "-an", "-c:v", "libx264",
         "-crf", "16", "-pix_fmt", "yuv420p", out])
    return out


def broll(lesson, scene, dur, out, W, H, fps) -> Path | None:
    d = scene.data
    files = [lesson.dir / c for c in d.get("clips") or []]
    folder = lesson.dir / "clips" / scene.id
    if not files and folder.exists():
        files = sorted(p for p in folder.iterdir() if p.suffix.lower() in blender.CLIP_EXT)
    files = [f for f in files if f.exists()]
    if not files:
        return None
    tmp = out.parent / f"_{scene.id}"
    tmp.mkdir(parents=True, exist_ok=True)
    each = dur / len(files)
    parts = [fit_clip(f, each, tmp / f"p{i}.mp4", W, H, fps, "freeze") for i, f in enumerate(files)]
    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    base = tmp / "base.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", base])
    hl = stills.headline_png(tmp / "headline.png", W, H, d.get("label", "Tech news"), d.get("headline", scene.title),
                             " · ".join(x for x in (d.get("source"), d.get("date")) if x))
    run(["ffmpeg", "-y", "-v", "error", "-i", base, "-loop", "1", "-i", hl, "-filter_complex",
         "[1:v]format=rgba,fade=in:st=0.3:d=0.4:alpha=1[h];[0:v][h]overlay=0:0:shortest=1", "-t", f"{dur:.3f}",
         "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", out])
    return out


def manim_params(lesson, scene, ps, cfg, out: Path, exec_res: dict) -> dict:
    W, H, fps = cfg["video"]["width"], cfg["video"]["height"], cfg["video"]["fps"]
    course = lesson.course
    kicker = " · ".join(x for x in [course.title.split(":")[0] if course else "",
                                    next((m.title for m in course.modules if m.id == lesson.module), "") if course else ""] if x)
    code = {}
    f = scene.data.get("file") or ((lesson.meta.get("code") or {}).get("main") if scene.type == "ide" else None)
    if f and (lesson.dir / f).exists():
        from .codeexec import lang_of
        code = {"text": (lesson.dir / f).read_text(encoding="utf-8"), "lang": scene.data.get("lang") or lang_of(f, lesson.meta.get("language", "text")),
                "name": Path(f).name}
    elif scene.data.get("source"):
        code = {"text": scene.data["source"], "lang": scene.data.get("lang", lesson.meta.get("language", "text")),
                "name": scene.data.get("name", "")}
    from .codeexec import resolve_style
    term = dict(cfg.get("terminal") or {})
    term["style"] = resolve_style(scene.data.get("style") or (exec_res or {}).get("style") or term.get("style"))
    return {"type": scene.type, "title": scene.title, "terminal": term, "data": scene.data, "beats": ps["beats"], "duration": ps["duration"],
            "pad": ps["pad"], "progress": ps["progress"], "kicker": kicker or lesson.title, "channel": cfg["channel"],
            "lesson_id": lesson.id, "lesson_dir": str(lesson.dir), "scene_id": scene.id, "code": code, "exec": exec_res,
            "udemy_url": (course.meta.get("udemy_url") if course else "") or "", "width": W, "height": H, "fps": fps,
            "out": str(out), "events_out": str(out.with_suffix(".events.json"))}


def render_all(lesson, cfg, plan: dict, work: Path, exec_results: dict, force: bool = False, only: list | None = None) -> dict:
    vdir = work / "visuals"
    vdir.mkdir(parents=True, exist_ok=True)
    W, H, fps = cfg["video"]["width"], cfg["video"]["height"], cfg["video"]["fps"]
    index = read_json(vdir / "index.json", {})
    jobs, results = [], {}
    for sc in lesson.scenes:
        ps = next(s for s in plan["scenes"] if s["id"] == sc.id)
        dur = ps["duration"] + ps["pad"]
        out = vdir / f"{sc.id}.mp4"
        cap = capture.find(lesson, sc) if sc.type in ("capture", "ide", "colab", "jupyter", "terminal") else None
        clip = blender.find_clip(lesson, sc) if sc.type == "blender" else None
        route = ("capture" if cap else "clip" if clip else "blender" if sc.type == "blender" and (sc.data.get("blend") or sc.data.get("script"))
                 else "broll" if sc.type == "broll" and (sc.data.get("clips") or (lesson.dir / "clips" / sc.id).exists()) else "manim")
        media_hash = sha(cap) if cap else sha(clip) if clip else ""
        for k in ("blend", "script"):
            if sc.data.get(k) and (lesson.dir / sc.data[k]).exists():
                media_hash += sha(lesson.dir / sc.data[k])
        key = sha(TEMPLATE_VERSION, route, sc.type, sc.data, ps["beats"], dur, ps["progress"], W, H, fps, media_hash,
                  exec_results.get(sc.id), cfg["channel"], T.NAME, sha(T.WATERMARK), cfg.get("terminal"),
                  (lesson.dir / sc.data["file"]) if sc.data.get("file") and (lesson.dir / sc.data["file"]).exists() else "")
        if not force and index.get(sc.id, {}).get("key") == key and out.exists() and (not only or sc.id not in only):
            results[sc.id] = {"path": str(out), "route": route, "cached": True}
            continue
        if only and sc.id not in only and out.exists():
            results[sc.id] = {"path": str(out), "route": route, "cached": True}
            continue
        jobs.append((sc, ps, dur, out, route, cap, clip, key))

    def do(job):
        sc, ps, dur, out, route, cap, clip, key = job
        done = None
        try:
            if route == "capture":
                done = capture.process(cap, sc, dur, out, W, H, fps)
            elif route == "clip":
                done = fit_clip(clip, dur, out, W, H, fps, sc.data.get("fit_clip", "freeze"))
            elif route == "blender":
                b = blender.render(lesson, sc, cfg, dur, vdir, W, H, fps, cache_dir=work.parent.parent / "_cache" / "blender")
                done = fit_clip(b, dur, out, W, H, fps) if b else None
            elif route == "broll":
                done = broll(lesson, sc, dur, out, W, H, fps)
        except Exception as e:
            LOG.warning("%s: %s route failed (%s); falling back to template", sc.id, route, str(e)[:300])
        if done is None:
            route = "manim" if route == "manim" else f"{route}->manim"
            p = manim_params(lesson, sc, ps, cfg, out, exec_results.get(sc.id) or {})
            pj = vdir / f"{sc.id}.params.json"
            write_json(pj, p)
            r = subprocess.run([sys.executable, "-m", "edu_video_forge.studio.visuals.manim_scenes", str(pj)],
                               capture_output=True, text=True, env=child_env(), encoding="utf-8", errors="replace")
            if r.returncode:
                raise RuntimeError(f"manim scene {sc.id} ({sc.type}) failed:\n{r.stderr[-3000:]}")
        got = duration(out)
        if abs(got - dur) > 2.0 / fps:
            LOG.warning("%s: rendered %.2fs, planned %.2fs", sc.id, got, dur)
        LOG.info("visual %s %-9s %-14s %.1fs", sc.id, sc.type, route, got)
        return sc.id, {"path": str(out), "route": route, "key": key, "seconds": round(got, 3)}

    workers = max(1, int(cfg["video"].get("workers", 4)))
    with ThreadPoolExecutor(workers) as ex:
        for sid, info in ex.map(do, jobs):
            results[sid] = info
            index[sid] = info
    write_json(vdir / "index.json", index)
    return {s.id: results[s.id] for s in lesson.scenes}


def scene_events(work: Path, sid: str) -> list[dict]:
    p = work / "visuals" / f"{sid}.events.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []
