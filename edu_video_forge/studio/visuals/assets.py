"""Your own visuals: imported slides, graphics-tablet drawings / pen recordings, and hand-written Manim scenes.

Scene types (lesson.yaml):
  type: slides    slides: [slides/slide-01.png, slides/slide-02.png]   (or slides/<scene id>/ folder)
                  slide_weights: [1, 2]  optional; default: split by narration beats
  type: drawing   image: drawings/triangle.png   (PNG/JPG/SVG)  reveal: none | whiteboard | pen
                  video: drawings/triangle.mp4   (OBS pen recording; keeps its own timing, holds last frame)
                  fit: freeze | speed
  type: manim     file: manim/my_scene.py   scene_class: MyScene   renderer: cairo | opengl
                  the scene renders at its own length and is fitted to the narration (fit: freeze | speed)

Everything here is local: no network, no AI.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from ..util import LOG, duration, run, sha

IMG_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".svg"}
VID_EXT = {".mp4", ".mov", ".mkv", ".webm", ".avi"}


# -------------------------------------------------------------------------------------------------- SVG
def svg_to_png(src: Path, dst: Path, width: int = 1920) -> Path:
    """SVG -> PNG with the first tool available: rsvg-convert, Inkscape, cairosvg, LibreOffice, then ffmpeg."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime:
        return dst
    if shutil.which("rsvg-convert"):
        run(["rsvg-convert", "-w", str(width), "-o", dst, src])
    elif shutil.which("inkscape"):
        run(["inkscape", src, "--export-type=png", "--export-width=" + str(width), "--export-filename=" + str(dst)])
    else:
        try:
            import cairosvg
            cairosvg.svg2png(url=str(src), write_to=str(dst), output_width=width)
        except Exception:
            soffice = shutil.which("soffice") or shutil.which("libreoffice")
            if soffice:
                run([soffice, "--headless", "--convert-to", "png", "--outdir", dst.parent, src], timeout=300)
                made = dst.parent / (src.stem + ".png")
                if made != dst and made.exists():
                    made.replace(dst)
            else:
                run(["ffmpeg", "-y", "-v", "error", "-i", src, "-vf", "scale=" + str(width) + ":-1", dst])
    return dst


def as_image(src: Path, work: Path, width: int = 1920) -> Path:
    if src.suffix.lower() == ".svg":
        return svg_to_png(src, work / (src.stem + ".png"), width)
    return src


# -------------------------------------------------------------------------------------------------- slides
def slide_files(lesson, sc) -> list[Path]:
    files = [lesson.dir / f for f in (sc.data.get("slides") or [])]
    if not files and sc.data.get("image"):
        files = [lesson.dir / sc.data["image"]]
    folder = lesson.dir / "slides" / sc.id
    if not files and folder.exists():
        files = sorted(p for p in folder.iterdir() if p.suffix.lower() in IMG_EXT)
    return [f for f in files if f.exists()]


def still_clip(img: Path, dur: float, out: Path, W: int, H: int, fps: int, bg: str = "white", motion: str = "none",
               reveal: str = "none") -> Path:
    """A still shown for exactly dur seconds, letterboxed on bg. reveal: whiteboard (left-to-right wipe) or
    pen (wipe with a moving pen dot); motion: none | kenburns."""
    out.parent.mkdir(parents=True, exist_ok=True)
    n = max(1, int(round(dur * fps)))
    base = (f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color={bg},setsar=1")
    if motion == "kenburns":
        vf = (f"scale={W * 2}:{H * 2}:force_original_aspect_ratio=decrease,pad={W * 2}:{H * 2}:(ow-iw)/2:(oh-ih)/2:color={bg},"
              f"zoompan=z='min(1.0+0.0006*on,1.08)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s={W}x{H}:fps={fps},setsar=1")
        run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", img, "-vf", vf, "-t", f"{dur:.3f}", "-c:v", "libx264",
             "-crf", "16", "-pix_fmt", "yuv420p", out])
        return out
    if reveal in ("whiteboard", "pen"):
        # left-to-right reveal: a background-coloured cover slides off to the right (overlay, since this
        # ffmpeg's drawbox does not evaluate expressions for x)
        rev = max(0.5, dur * 0.85)
        fc = (f"[0]{base},fps={fps}[b];[b][1]overlay=x='W*min(t/{rev:.3f},1)':y=0:shortest=1")
        inputs = ["-loop", "1", "-i", str(img), "-f", "lavfi", "-i", f"color={bg}:s={W}x{H}:r={fps}"]
        if reveal == "pen":
            fc += f"[c];[c][2]overlay=x='W*min(t/{rev:.3f},1)-7':y='H*0.5-7':shortest=1:enable='lt(t,{rev:.3f})'"
            inputs += ["-f", "lavfi", "-i", f"color=0xE53935:s=14x14:r={fps}"]
        run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", fc, "-t", f"{dur:.3f}", "-c:v", "libx264",
             "-crf", "16", "-pix_fmt", "yuv420p", out])
        return out
    run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", img, "-vf", f"{base},fps={fps}", "-t", f"{dur:.3f}",
         "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", out])
    return out


def concat(parts: list[Path], out: Path) -> Path:
    if len(parts) == 1:
        shutil.copy2(parts[0], out)
        return out
    lst = out.parent / f"_{out.stem}_list.txt"
    lst.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in parts), encoding="utf-8")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out])
    lst.unlink(missing_ok=True)
    return out


def render_slides(lesson, sc, ps, dur: float, out: Path, W: int, H: int, fps: int, work: Path) -> Path | None:
    files = slide_files(lesson, sc)
    if not files:
        LOG.warning("%s: no slides found (slides: [...] or slides/%s/); using a placeholder card", sc.id, sc.id)
        return None
    bg = sc.data.get("background", "white")
    weights = sc.data.get("slide_weights")
    if not weights or len(weights) != len(files):
        beats = ps.get("beats") or []
        weights = [1.0] * len(files)
        if len(beats) >= len(files) and len(files) > 1:
            # give each slide the narration beats that fall on it (even split of beats)
            per = len(beats) / len(files)
            weights = []
            for i in range(len(files)):
                bs = beats[int(round(i * per)): int(round((i + 1) * per))]
                weights.append(max(0.5, sum(b["d"] for b in bs)))
    tot = float(sum(weights))
    tmp = out.parent / f"_slides_{sc.id}"
    tmp.mkdir(parents=True, exist_ok=True)
    parts = []
    for i, f in enumerate(files):
        d = dur * float(weights[i]) / tot
        img = as_image(f, tmp, W)
        p = tmp / f"p{i:02d}.mp4"
        still_clip(img, d, p, W, H, fps, bg, sc.data.get("motion", "none"))
        parts.append(p)
    concat(parts, out)
    return out


# -------------------------------------------------------------------------------------------------- drawings
def render_drawing(lesson, sc, dur: float, out: Path, W: int, H: int, fps: int) -> Path | None:
    from .render import fit_clip
    d = sc.data
    vid = None
    if d.get("video"):
        vid = lesson.dir / d["video"]
    else:
        for folder in ("drawings", "captures", "clips"):
            for ext in VID_EXT:
                p = lesson.dir / folder / f"{sc.id}{ext}"
                if p.exists():
                    vid = p
                    break
            if vid:
                break
    bg = d.get("background", "white")
    if vid and vid.exists():
        return fit_clip(vid, dur, out, W, H, fps, d.get("fit", "freeze"))
    img = None
    if d.get("image"):
        img = lesson.dir / d["image"]
    else:
        for ext in IMG_EXT:
            p = lesson.dir / "drawings" / f"{sc.id}{ext}"
            if p.exists():
                img = p
                break
    if not img or not img.exists():
        LOG.warning("%s: no drawing found (image:/video: or drawings/%s.*); using a placeholder card", sc.id, sc.id)
        return None
    tmp = out.parent / f"_draw_{sc.id}"
    tmp.mkdir(parents=True, exist_ok=True)
    img = as_image(img, tmp, W)
    still_clip(img, dur, out, W, H, fps, bg, d.get("motion", "none"), d.get("reveal", "none"))
    return out


# -------------------------------------------------------------------------------------------------- custom manim
def render_custom_manim(lesson, sc, cfg, dur: float, out: Path, W: int, H: int, fps: int, renderer: str = "cairo") -> Path:
    """Render your own Manim file (scene class) and fit it to the narration length."""
    from .render import fit_clip
    d = sc.data
    src = (lesson.dir / d["file"]).resolve()   # absolute: manim runs with cwd = lesson folder
    if not src.exists():
        raise FileNotFoundError(f"{sc.id}: manim file not found: {src}")
    cls = d.get("scene_class") or d.get("class")
    if not cls:
        raise ValueError(f"{sc.id}: set scene_class: <YourSceneClass>")
    media = out.parent / f"_custom_{sc.id}"
    q = "h" if H >= 1080 else "m"
    cmd = [sys.executable, "-m", "manim", "render", f"-q{q}", "-r", f"{W},{H}", "--fps", str(fps), "--media_dir",
           str(media), "--disable_caching", "-o", sc.id]
    if renderer == "opengl":
        cmd += ["--renderer", "opengl"]
    cmd += [str(src), cls]
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    from ..config import ROOT
    env["PYTHONPATH"] = os.pathsep.join([str(ROOT), str(lesson.dir), env.get("PYTHONPATH", "")]).rstrip(os.pathsep)
    if d.get("params") is not None:
        import json
        pf = out.parent / f"{sc.id}.custom_params.json"
        pf.write_text(json.dumps(d["params"], ensure_ascii=False), encoding="utf-8")
        env["EVF_SCENE_PARAMS"] = str(pf)
    r = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=str(lesson.dir), encoding="utf-8",
                       errors="replace")
    vids = sorted(media.rglob(f"{sc.id}.mp4"), key=lambda p: p.stat().st_mtime)
    if r.returncode and renderer == "opengl":
        return render_custom_manim(lesson, sc, cfg, dur, out, W, H, fps, "cairo")
    if r.returncode or not vids:
        raise RuntimeError(f"manim {src.name}:{cls} failed:\n{(r.stderr or r.stdout)[-2500:]}")
    return fit_clip(vids[-1], dur, out, W, H, fps, d.get("fit", "freeze"))


def render_library(lesson, sc, cfg, ps, dur: float, out: Path, W: int, H: int, fps: int, renderer: str = "cairo") -> Path:
    """Render a subject-library template (type: library, template: maths.number_line, params: {...})."""
    import json
    from ...manim_lib.core import resolve
    d = sc.data
    name = d.get("template")
    if not name:
        raise ValueError(f"{sc.id}: library scene needs template: <subject.template> (see evf manim list)")
    resolve(name)
    params = dict(d.get("params") or {})
    for k in ("mascot",):
        if k in d:
            params[k] = d[k]
    theme = d.get("theme") or lesson.meta.get("library_theme") or (lesson.course.meta.get("library_theme")
                                                                  if lesson.course else None) or "auto"
    lang = lesson.meta.get("spoken_language") or (lesson.course.meta.get("spoken_language") if lesson.course else "") or ""
    spec = {"template": name, "params": params, "duration": ps["duration"], "pad": ps["pad"], "beats": ps["beats"],
            "fps": fps, "width": W, "height": H, "theme": theme, "lesson_id": lesson.id, "language": lang,
            "out": str(out), "renderer": renderer, "events_out": str(out.with_suffix(".events.json"))}
    if not params.get("title") and d.get("show_scene_title"):
        spec["params"]["title"] = sc.title
    pj = out.parent / f"{sc.id}.lib.json"
    pj.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    from .render import child_env
    r = subprocess.run([sys.executable, "-m", "edu_video_forge.manim_lib.render", str(pj)], capture_output=True,
                       text=True, env=child_env(), encoding="utf-8", errors="replace")
    if r.returncode and renderer == "opengl":
        spec["renderer"] = "cairo"
        pj.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run([sys.executable, "-m", "edu_video_forge.manim_lib.render", str(pj)], capture_output=True,
                           text=True, env=child_env(), encoding="utf-8", errors="replace")
    if r.returncode:
        raise RuntimeError(f"library scene {sc.id} ({name}) failed:\n{(r.stderr or '')[-2500:]}")
    got = duration(out)
    if got < dur - 1.0 / fps:
        tmp = out.with_name(out.stem + "_pad.mp4")
        run(["ffmpeg", "-y", "-v", "error", "-i", out, "-vf", f"tpad=stop_mode=clone:stop_duration={dur - got + 0.1:.3f}",
             "-t", f"{dur:.3f}", "-an", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", tmp])
        tmp.replace(out)
    elif got > dur + 2.0 / fps:
        tmp = out.with_name(out.stem + "_cut.mp4")
        run(["ffmpeg", "-y", "-v", "error", "-i", out, "-t", f"{dur:.3f}", "-an", "-c:v", "libx264", "-crf", "16",
             "-pix_fmt", "yuv420p", tmp])
        tmp.replace(out)
    return out


def asset_hash(lesson, sc) -> str:
    files = []
    if sc.type == "slides":
        files = slide_files(lesson, sc)
    elif sc.type == "drawing":
        for k in ("image", "video"):
            if sc.data.get(k):
                files.append(lesson.dir / sc.data[k])
        for folder in ("drawings", "captures", "clips"):
            files += sorted((lesson.dir / folder).glob(f"{sc.id}.*")) if (lesson.dir / folder).exists() else []
    elif sc.type == "manim" and sc.data.get("file"):
        files = [lesson.dir / sc.data["file"]]
    return "".join(sha(f) for f in files if f.exists())
