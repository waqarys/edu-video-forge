"""Face-cam layout geometry shared by assemble (ffmpeg composite), the OBS scene collection and tests.

PiP with `camera.pip_reserve: true` (default): the scene is scaled to `pip_scale` (0.75) and pinned top-left, which
frees an L-shaped margin; the face cam sits in the bottom-right corner of that margin, so it can never cover
template text (code, bullets, terminal output, DSA panels) whatever the template draws in its corner. The brand
watermark is suppressed while a PiP is on screen (it would sit in the same corner).
"""
from __future__ import annotations


def _even(x: float) -> int:
    return int(x) // 2 * 2


def pip_geometry(W: int, H: int, cam: dict | None = None) -> dict:
    """{'scene': (x, y, w, h) or None, 'face': (x, y, w, h), 'border': px} in output pixels."""
    cam = cam or {}
    reserve = cam.get("pip_reserve", True)
    m = int(W * 0.015)
    border = 4
    if reserve:
        s = float(cam.get("pip_scale", 0.75))
        sw, sh = _even(W * s), _even(H * s)
        scene = (m, m, sw, sh)
        pw = _even(W * float(cam.get("pip_width", 0.2)))
        ph = _even(pw * 9 / 16)
        fx, fy = W - pw - m - border, H - ph - m - border
        # never overlap the scene rect: push the face into the free margin if the numbers ask for too much
        if fx < m + sw and fy < m + sh:
            fy = max(fy, m + sh + border)
            ph = min(ph, H - fy - m - border) // 2 * 2
            pw = _even(ph * 16 / 9)
            fx = W - pw - m - border
        return {"scene": scene, "face": (fx, fy, pw, ph), "border": border}
    pw = _even(W * float(cam.get("pip_width", 0.24)))
    ph = _even(pw * 9 / 16)
    mm = int(W * 0.025)
    return {"scene": None, "face": (W - pw - mm - 8, H - ph - mm - 8 - int(H * 0.01), pw, ph), "border": border}


def overlaps(a: tuple, b: tuple) -> bool:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah
