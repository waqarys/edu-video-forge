"""Real screen recordings (OBS: IntelliJ, Colab, Anaconda/Jupyter, terminal) -> branded scene clip.

Post effects, all ffmpeg (VideoToolbox decode on the Mac):
  * trim [a, b] and fit to the scene length (speed-ramp or freeze the last frame)
  * zoom/pan keyframes  `zoom: [{t: 3, z: 1.8, x: .30, y: .62}, ...]`  (x, y = focus centre, 0..1 of the frame)
  * auto-zoom: `auto_zoom: true` finds where pixels change (typing, output appearing) and eases the camera there
  * cursor highlight: a teal ring from `captures/<scene>.cursor.json` ([{t, x, y, click}], screen px) written by
    scripts/cursor_logger.py (Windows / macOS) while OBS records; drawn after zoom/pan so it tracks the zoomed view
  * rounded window frame on the brand background with a soft drop shadow
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from ..util import LOG, duration, ffprobe, run
from . import theme as T

CAPTURE_EXT = (".mov", ".mp4", ".mkv", ".m4v")


def find(lesson, scene) -> Path | None:
    if scene.data.get("capture"):
        p = lesson.dir / scene.data["capture"]
        return p if p.exists() else None
    d = lesson.dir / "captures"
    for ext in CAPTURE_EXT:
        if (d / f"{scene.id}{ext}").exists():
            return d / f"{scene.id}{ext}"
    return None


def smooth_keys(keys: list[dict]) -> list[dict]:
    keys = sorted(keys, key=lambda k: k["t"])
    if not keys or keys[0]["t"] > 0:
        keys = [{"t": 0, "z": 1.0, "x": 0.5, "y": 0.5}] + keys
    return keys


def piecewise(keys: list[dict], field: str, ease: float = 0.6) -> str:
    """ffmpeg expression: hold each key, ease (smoothstep) into the next over `ease` seconds before it."""
    expr = f"{keys[-1][field]}"
    for a, b in reversed(list(zip(keys, keys[1:]))):
        t0, t1 = max(a["t"], b["t"] - ease), b["t"]
        va, vb = a[field], b[field]
        s = f"((t-{t0})/{max(1e-3, t1 - t0)})"
        ss = f"({s}*{s}*(3-2*{s}))"
        expr = f"if(lt(t,{t0}),{va},if(lt(t,{t1}),{va}+({vb}-{va})*{ss},{expr}))"
    return expr


def eval_piecewise(keys: list[dict], field: str, t: float, ease: float = 0.6) -> float:
    """Python twin of `piecewise()` (same hold + smoothstep), used to place overlays in zoomed coordinates."""
    v = keys[-1][field]
    for a, b in reversed(list(zip(keys, keys[1:]))):
        t0, t1 = max(a["t"], b["t"] - ease), b["t"]
        if t < t0:
            v = a[field]
        elif t < t1:
            s = (t - t0) / max(1e-3, t1 - t0)
            v = a[field] + (b[field] - a[field]) * s * s * (3 - 2 * s)
        else:
            break
    return float(v)


def view_transform(keys: list[dict] | None, t: float, iw: int, ih: int):
    """Map a point in the un-zoomed iw x ih capture box to output (inner-box) pixels at time t, mirroring the
    ffmpeg `scale(eval=frame)+crop` chain: returns f(u, v) -> (x, y, zoom)."""
    if not keys:
        return lambda u, v: (u, v, 1.0)
    z, x, y = (eval_piecewise(keys, k, t) for k in ("z", "x", "y"))
    zw, zh = int(iw * z / 2) * 2, int(ih * z / 2) * 2          # trunc(iw*z/2)*2 like the filter
    cx = max(0.0, min(zw - iw, x * zw - iw / 2))
    cy = max(0.0, min(zh - ih, y * zh - ih / 2))
    sx, sy = zw / iw, zh / ih
    return lambda u, v: (u * sx - cx, v * sy - cy, z)


def cursor_commands(track: list[dict], a: float, speed: float, dur: float, src_wh: tuple[int, int],
                    box: tuple[int, int, int, int], keys: list[dict] | None, ring: int = 38, step: float = 0.1) -> list[str]:
    """sendcmd lines that move the cursor ring, *after* zoom/pan: each sample is fitted into the capture box
    (aspect-preserving, centred, like `scale=decrease,pad`), pushed through the zoom/pan view at that output time,
    then offset by the frame position. Samples outside the zoomed view park the ring off-screen. During zoom
    moves the ring is re-sampled every `step` s even if the mouse is still, so it stays glued to its target."""
    sw, sh = src_wh
    ix, iy, iw, ih = box
    fit = min(iw / sw, ih / sh)
    ox, oy = (iw - sw * fit) / 2, (ih - sh * fit) / 2
    pts = sorted(({"t": (p["t"] - a) / speed, "x": p["x"], "y": p["y"]} for p in track), key=lambda p: p["t"])
    pts = [p for p in pts if 0 <= p["t"] <= dur]
    if not pts:
        return []
    ks = smooth_keys(keys) if keys else None
    times, k, t = [], 0, pts[0]["t"]
    while t <= min(dur, pts[-1]["t"] + (2.0 if ks else 0)) + 1e-9:
        times.append(round(t, 2))
        t += step
    out, last = [], None
    for t in times:
        while k + 1 < len(pts) and pts[k + 1]["t"] <= t:
            k += 1
        p = pts[k]
        f = view_transform(ks, t, iw, ih)
        x, y, _ = f(ox + p["x"] * fit, oy + p["y"] * fit)
        if not (0 <= x <= iw and 0 <= y <= ih):
            px, py = -500, -500
        else:
            px, py = round(ix + x - ring), round(iy + y - ring)
        if (px, py) != last:
            out.append(f"{t:.2f} overlay@cur x {px}, overlay@cur y {py};")
            last = (px, py)
    return out


def auto_zoom_keys(src: Path, a: float, b: float, max_z: float = 1.9) -> list[dict]:
    """Activity-driven zoom: 2 fps grey thumbnails, diff, bounding box of change -> zoom target per window."""
    w, h = 192, 108
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a), "-to", str(b), "-i", str(src), "-vf",
                          f"fps=2,scale={w}:{h},format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.int16) if raw else np.zeros((0, h, w))
    keys = []
    win = 4                                     # 2 s windows
    for i in range(1, len(fr) - 1, win):
        d = np.abs(fr[i:i + win] - fr[i - 1:i - 1 + win][: len(fr[i:i + win])]).max(0) if i + win <= len(fr) else None
        if d is None:
            break
        ys, xs = np.where(d > 18)
        t = i / 2
        if len(xs) < 12:
            keys.append({"t": t, "z": 1.0, "x": 0.5, "y": 0.5})
            continue
        x0, x1 = np.percentile(xs, [5, 95])
        y0, y1 = np.percentile(ys, [5, 95])
        bw, bh = max(x1 - x0, w * 0.2), max(y1 - y0, h * 0.2)
        z = float(np.clip(min(w / (bw * 1.6), h / (bh * 1.6)), 1.0, max_z))
        keys.append({"t": t, "z": round(z, 2), "x": round(float((x0 + x1) / 2 / w), 3), "y": round(float((y0 + y1) / 2 / h), 3)})
    out = []                                     # drop jitter: only keep keys that change things noticeably
    for k in keys:
        if not out or abs(k["z"] - out[-1]["z"]) > 0.15 or abs(k["x"] - out[-1]["x"]) > 0.08 or abs(k["y"] - out[-1]["y"]) > 0.08:
            out.append(k)
    return out


def ring_png(path: Path, r: int = 34) -> Path:
    s = r * 2 + 8
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([4, 4, s - 4, s - 4], fill=(*T.hex_rgb(T.TEAL), 60), outline=(*T.hex_rgb(T.TEAL), 255), width=5)
    im.save(path)
    return path


def frame_png(path: Path, W: int, H: int, inner: tuple[int, int, int, int]) -> Path:
    """Brand background + shadow under the window rect; the capture is overlaid into `inner`."""
    im = Image.new("RGBA", (W, H), (*T.hex_rgb(T.INK), 255))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    x, y, w, h = inner
    ImageDraw.Draw(sh).rounded_rectangle([x - 4, y + 10, x + w + 4, y + h + 18], 24, fill=(0, 0, 0, 170))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(18)))
    ImageDraw.Draw(im).rounded_rectangle([x - 2, y - 2, x + w + 2, y + h + 2], 20, outline=(*T.hex_rgb(T.LINE), 255), width=2)
    im.save(path)
    return path


def process(src: Path, scene, dur: float, out: Path, W: int, H: int, fps: int) -> Path:
    d = scene.data
    sd = duration(src)
    a, b = (d.get("trim") or [0, sd])[:2]
    b = min(b, sd)
    span = max(0.1, b - a)
    fit = d.get("fit_capture", "speed" if span > dur * 1.15 else "freeze")
    speed = span / dur if fit == "speed" else 1.0
    keys = d.get("zoom") or (auto_zoom_keys(src, a, b) if d.get("auto_zoom") else [])
    framed = d.get("frame", True)
    iw, ih = (int(W * 0.9) // 2 * 2, int(H * 0.9) // 2 * 2) if framed else (W, H)
    ix, iy = (W - iw) // 2, (H - ih) // 2
    chain = [f"[0:v]trim={a}:{b},setpts=(PTS-STARTPTS)/{speed:.5f},fps={fps},"
             f"scale={iw}:{ih}:force_original_aspect_ratio=decrease,pad={iw}:{ih}:(ow-iw)/2:(oh-ih)/2:color={T.INK}"]
    if keys:
        ks = smooth_keys([{**k, "t": k["t"] / speed} for k in keys])
        z, x, y = piecewise(ks, "z"), piecewise(ks, "x"), piecewise(ks, "y")
        chain.append(f"scale=w='trunc({iw}*({z})/2)*2':h='trunc({ih}*({z})/2)*2':eval=frame,"
                     f"crop={iw}:{ih}:x='max(0,min(iw-{iw},({x})*iw-{iw}/2))':y='max(0,min(ih-{ih},({y})*ih-{ih}/2))'")
    chain.append(f"tpad=stop_mode=clone:stop_duration={dur + 5},trim=0:{dur:.3f},setsar=1[cap]")
    graph = ",".join(chain)
    inputs = ["-i", src]
    tmp = out.parent / f"_{scene.id}"
    tmp.mkdir(parents=True, exist_ok=True)
    if framed:
        inputs += ["-loop", "1", "-i", frame_png(tmp / "frame.png", W, H, (ix, iy, iw, ih))]
        graph += f";[1:v]trim=0:{dur:.3f},fps={fps}[bg];[bg][cap]overlay={ix}:{iy}:shortest=1[v0]"
    else:
        graph += ";[cap]null[v0]"
    cur_file = src.with_suffix(".cursor.json")
    if cur_file.exists():
        track = json.loads(cur_file.read_text(encoding="utf-8"))
        info = next(s for s in ffprobe(src)["streams"] if s["codec_type"] == "video")
        sw, sh_ = int(info["width"]), int(info["height"])
        ring = ring_png(tmp / "ring.png")
        zk = [{**k, "t": k["t"] / speed} for k in keys] if keys else None
        cmds = cursor_commands(track, a, speed, dur, (sw, sh_), (ix, iy, iw, ih), zk)
        (tmp / "cursor.cmd").write_text("\n".join(cmds), encoding="utf-8")
        inputs += ["-loop", "1", "-i", ring]
        n = 2 if framed else 1
        cmdf = str(tmp / "cursor.cmd").replace("\\", "/").replace(":", "\\:")     # Windows drive letter in filtergraph
        graph += f";[v0]sendcmd=f='{cmdf}'[v0s];[{n}:v]format=rgba[rg];[v0s][rg]overlay@cur=x=-500:y=-500:shortest=1[v]"
    else:
        graph += ";[v0]null[v]"
    run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", graph, "-map", "[v]", "-t", f"{dur:.3f}",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", "-an", out])
    return out
