"""Visual stage: render every scene to an exact-length silent clip, cached per scene.

Routing per scene:
  capture/ide/colab/jupyter/terminal + captures/<scene>.mov  -> capture.process (zoom/pan/cursor, branded frame)
  blender  + blend/script                                     -> Blender headless, local GPU or remote Mac (blender.py)
  blender/broll + clip(s) in clips/                          -> fitted clip (+ headline lower-third for broll)
  webgl                                                       -> Three.js page captured by Playwright (webgl.py)
  shader                                                      -> ModernGL GLSL fragment shader (shader.py)
  everything else (and any slot with no media yet)            -> Manim template (manim_scenes.py), Cairo or OpenGL
Engines that are missing or fail fall back to the Manim template (route "<engine>->manim"); see engines.py.
"""
from __future__ import annotations

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ..util import LOG, duration, read_json, run, sha, write_json
from . import assets, blender, capture, engines, shader, stills, webgl
from . import theme as T

HERE = Path(__file__).parent
TEMPLATE_VERSION = sha(HERE / "manim_scenes.py", HERE / "theme.py", HERE / "capture.py", HERE / "blender.py",
                       HERE / "blender_presets.py", HERE / "webgl.py", HERE / "shader.py", HERE / "assets.py",
                       *sorted((HERE / "blender_scripts").glob("*.py")))


def brand_colors() -> dict:
    return {"ink": T.INK, "accent": T.TEAL, "text": T.TEXT, "muted": T.MUTED, "soft": T.SOFT, "line": T.LINE}


def route_for(lesson, sc, cap=None, clip=None) -> str:
    """Which engine renders the scene (before fallbacks)."""
    if cap:
        return "capture"
    if clip:
        return "clip"
    if sc.type == "blender" and (sc.data.get("blend") or sc.data.get("script") or sc.data.get("objects")):
        return "blender"
    if sc.type == "broll" and (sc.data.get("clips") or (lesson.dir / "clips" / sc.id).exists()):
        return "broll"
    if sc.type in ("webgl", "shader", "slides", "drawing", "library"):
        return sc.type
    if sc.type == "manim":
        return "custom-manim"
    return "manim"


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


def run_manim(lesson, sc, ps, cfg, out: Path, exec_res: dict, vdir: Path, route: str = "manim", runner=None) -> str:
    """Render the Manim template; OpenGL renderer first when asked for (scene `renderer: opengl` or
    visuals.manim_renderer), Cairo if OpenGL is unavailable or crashes. Returns the final route label."""
    runner = runner or (lambda pj: subprocess.run([sys.executable, "-m", "edu_video_forge.studio.visuals.manim_scenes", str(pj)],
                                                  capture_output=True, text=True, env=child_env(), encoding="utf-8",
                                                  errors="replace"))
    p = manim_params(lesson, sc, ps, cfg, out, exec_res)
    p["renderer"] = engines.manim_renderer(cfg, sc.data)
    pj = vdir / f"{sc.id}.params.json"
    write_json(pj, p)
    r = runner(pj)
    if r.returncode and p["renderer"] == "opengl":
        LOG.warning("%s: Manim OpenGL renderer failed; retrying with Cairo (%s)", sc.id, (r.stderr or "")[-300:])
        p["renderer"] = "cairo"
        write_json(pj, p)
        r = runner(pj)
    if r.returncode:
        raise RuntimeError(f"manim scene {sc.id} ({sc.type}) failed:\n{(r.stderr or '')[-3000:]}")
    return "manim-gl" if p["renderer"] == "opengl" and route == "manim" else route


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
        route = route_for(lesson, sc, cap, clip)
        media_hash = sha(cap) if cap else sha(clip) if clip else ""
        if sc.type in ("slides", "drawing", "manim"):
            from . import assets
            media_hash += assets.asset_hash(lesson, sc)
        for k in ("blend", "script", "glsl"):
            if sc.data.get(k) and (lesson.dir / sc.data[k]).exists():
                media_hash += sha(lesson.dir / sc.data[k])
        key = sha(TEMPLATE_VERSION, route, sc.type, sc.data, ps["beats"], dur, ps["progress"], W, H, fps, media_hash,
                  exec_results.get(sc.id), cfg["channel"], T.NAME, sha(T.WATERMARK), cfg.get("terminal"),
                  (lesson.dir / sc.data["file"]) if sc.data.get("file") and (lesson.dir / sc.data["file"]).exists() else "",
                  engines.manim_renderer(cfg, sc.data) if route == "manim" else "")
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
            elif route == "webgl":
                Path(webgl.render(lesson, sc, cfg, dur, vdir, W, H, fps, brand_colors())).replace(out)
                done = out
            elif route == "slides":
                done = assets.render_slides(lesson, sc, ps, dur, out, W, H, fps, vdir)
            elif route == "drawing":
                done = assets.render_drawing(lesson, sc, dur, out, W, H, fps)
            elif route == "library":
                done = assets.render_library(lesson, sc, cfg, ps, dur, out, W, H, fps,
                                             engines.manim_renderer(cfg, sc.data))
            elif route == "custom-manim":
                done = assets.render_custom_manim(lesson, sc, cfg, dur, out, W, H, fps,
                                                  engines.manim_renderer(cfg, sc.data))
            elif route == "shader":
                done = shader.render(sc.data, dur, fps, W, H, out, brand_colors(), lesson.dir,
                                     int(((cfg.get("visuals") or {}).get("shader") or {}).get("supersample", 1)))
        except engines.EngineUnavailable as e:
            LOG.info("%s: %s engine unavailable (%s); using the Manim template", sc.id, route, str(e)[:200])
        except Exception as e:
            LOG.warning("%s: %s route failed (%s); falling back to template", sc.id, route, str(e)[:300])
        if done is None:
            route = "manim" if route == "manim" else f"{route}->manim"
            route = run_manim(lesson, sc, ps, cfg, out, exec_results.get(sc.id) or {}, vdir, route)
        got = duration(out)
        if route == "manim-gl" and got < dur - 1.0 / fps:      # OpenGL renderer can end a few frames early: hold last frame
            tmp = out.with_name(out.stem + "_pad.mp4")
            run(["ffmpeg", "-y", "-v", "error", "-i", out, "-vf", f"tpad=stop_mode=clone:stop_duration={dur - got + 0.1:.3f}",
                 "-t", f"{dur:.3f}", "-an", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", tmp])
            tmp.replace(out)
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
