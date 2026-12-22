"""OpenGL engine: GPU fragment-shader visuals rendered headless with ModernGL, piped straight into ffmpeg.

Smooth, exact-length math/science motion (wave interference, electric fields, fractal zooms, f(x, y) heat maps
with contour lines) at the lesson fps (set `video.fps: 60` for the smoothest motion). Runs on the RTX 3050 (WGL),
Apple Silicon (OpenGL 4.1 core over Metal) and headless Linux (EGL / llvmpipe). No GL context -> EngineUnavailable
-> the visual stage falls back to the Manim template.

lesson.yaml:
  - type: shader
    title: "Two sources, one pattern"
    preset: interference          # interference | field | mandelbrot | surface | custom
    params: {sources: [[-0.35, 0], [0.35, 0]], wavelength: 0.09, speed: 0.6}
    # custom: `glsl: shaders/my.frag` (body defining `vec3 shade(vec2 uv, float t)`)
    narration: ...
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

from .engines import EngineUnavailable

VERT = """#version 330
in vec2 in_pos;
out vec2 v_uv;
void main() { v_uv = in_pos * 0.5 + 0.5; gl_Position = vec4(in_pos, 0.0, 1.0); }
"""

HEADER = """#version 330
uniform float u_time;
uniform float u_dur;
uniform vec2 u_res;
uniform vec3 u_ink;
uniform vec3 u_accent;
uniform vec3 u_text;
uniform vec4 u_p[8];      // preset parameters (sources, charges, centre/zoom ...)
uniform int u_n;          // how many u_p entries are used
uniform float u_k[4];     // scalars (wavelength, speed, ...)
in vec2 v_uv;
out vec4 f_color;
vec2 aspect_uv() { vec2 uv = v_uv - 0.5; uv.x *= u_res.x / u_res.y; return uv; }
"""

PRESETS = {
    # Two (or more) point sources: bright where crests meet, dark on nodal lines. u_k: wavelength, speed
    "interference": """
vec3 shade(vec2 uv, float t) {
    float s = 0.0;
    for (int i = 0; i < 8; i++) { if (i >= u_n) break;
        float d = length(uv - u_p[i].xy);
        s += sin(6.2831853 * (d / u_k[0] - t * u_k[1])) / (1.0 + 6.0 * d); }
    float v = clamp(0.5 + 0.5 * s / max(1.0, float(u_n) * 0.6), 0.0, 1.0);
    vec3 c = mix(u_ink, u_accent, smoothstep(0.15, 0.95, v));
    for (int i = 0; i < 8; i++) { if (i >= u_n) break;
        c = mix(c, u_text, smoothstep(0.012, 0.006, length(uv - u_p[i].xy))); }
    return c;
}""",
    # Point charges (xy, q): potential colours + equipotential contours + slowly drifting test charge glow.
    "field": """
vec3 shade(vec2 uv, float t) {
    float V = 0.0;
    for (int i = 0; i < 8; i++) { if (i >= u_n) break; V += u_p[i].z / max(length(uv - u_p[i].xy), 0.015); }
    float k = tanh(V * 0.08);
    vec3 pos = u_accent, neg = vec3(0.95, 0.45, 0.35);
    vec3 c = mix(u_ink, k > 0.0 ? pos : neg, abs(k));
    float lines = abs(fract(V * 0.25 - t * 0.15) - 0.5);
    c = mix(c, u_text, smoothstep(0.03, 0.0, lines) * 0.35);
    for (int i = 0; i < 8; i++) { if (i >= u_n) break;
        c = mix(c, u_text, smoothstep(0.02, 0.012, length(uv - u_p[i].xy))); }
    return c;
}""",
    # Mandelbrot zoom towards u_p[0].xy; u_k[0] = zoom per second.
    "mandelbrot": """
vec3 shade(vec2 uv, float t) {
    float zoom = exp(-t * u_k[0]);
    vec2 c0 = u_p[0].xy + uv * 3.0 * zoom;
    vec2 z = vec2(0.0); float n = 0.0;
    for (int i = 0; i < 256; i++) { z = vec2(z.x*z.x - z.y*z.y, 2.0*z.x*z.y) + c0; if (dot(z, z) > 16.0) break; n += 1.0; }
    if (n >= 255.0) return u_ink;
    float sm = n - log2(log2(dot(z, z))) + 4.0;
    float a = 0.5 + 0.5 * cos(sm * 0.15 + vec3(0.0, 0.6, 1.0) * 2.0).x;
    return mix(u_ink, u_accent, a) + u_text * 0.05 * sin(sm * 0.3);
}""",
    # Heat map of f(x, y) = sin(a x) cos(b y) * e^{-r^2} morphing over time, with contour lines.
    "surface": """
vec3 shade(vec2 uv, float t) {
    vec2 p = uv * 6.0;
    float f = sin(p.x * u_k[0] + t) * cos(p.y * u_k[1] - 0.5 * t) * exp(-dot(uv, uv) * 1.5);
    vec3 c = mix(u_ink, u_accent, smoothstep(-0.8, 0.8, f));
    float iso = abs(fract(f * 6.0) - 0.5);
    c = mix(c, u_text, smoothstep(0.05, 0.0, iso) * 0.5);
    float grid = min(abs(fract(p.x) - 0.5), abs(fract(p.y) - 0.5));
    return mix(c, u_text, smoothstep(0.02, 0.0, grid) * 0.08);
}""",
}

DEFAULT_PARAMS = {
    "interference": {"sources": [[-0.35, 0.0], [0.35, 0.0]], "wavelength": 0.09, "speed": 0.6},
    "field": {"charges": [[-0.4, 0.0, 1.0], [0.4, 0.0, -1.0]]},
    "mandelbrot": {"center": [-0.743643887, 0.131825904], "zoom_rate": 0.35},
    "surface": {"a": 1.0, "b": 1.3},
}

MAIN = """
void main() {
    vec3 c = shade(aspect_uv(), u_time);
    float vig = smoothstep(1.2, 0.35, length(v_uv - 0.5) * 1.4);   // soft vignette keeps edges calm
    f_color = vec4(c * (0.75 + 0.25 * vig), 1.0);
}
"""


def hex_rgb(h: str) -> tuple[float, float, float]:
    h = (h or "#000000").lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def fragment_source(preset: str = "interference", custom: str | None = None) -> str:
    """Full GLSL: shared header + preset (or custom `shade()` body) + main."""
    body = custom if custom is not None else PRESETS.get(preset)
    if body is None:
        raise ValueError(f"unknown shader preset {preset!r}; one of {sorted(PRESETS)} or give `glsl:`")
    if not re.search(r"vec3\s+shade\s*\(", body):
        raise ValueError("custom GLSL must define `vec3 shade(vec2 uv, float t)`")
    return HEADER + body + MAIN


def uniforms(preset: str, params: dict | None) -> dict:
    """Pack friendly YAML params into the generic uniform slots (u_p vec4[8], u_n, u_k float[4])."""
    p = {**DEFAULT_PARAMS.get(preset, {}), **(params or {})}
    vecs: list[tuple] = []
    k = [0.0, 0.0, 0.0, 0.0]
    if preset == "interference":
        vecs = [(float(x), float(y), 0.0, 0.0) for x, y in p["sources"]]
        k[:2] = [float(p["wavelength"]), float(p["speed"])]
    elif preset == "field":
        vecs = [(float(c[0]), float(c[1]), float(c[2]), 0.0) for c in p["charges"]]
    elif preset == "mandelbrot":
        vecs = [(float(p["center"][0]), float(p["center"][1]), 0.0, 0.0)]
        k[0] = float(p["zoom_rate"])
    elif preset == "surface":
        k[:2] = [float(p["a"]), float(p["b"])]
    else:
        vecs = [tuple(float(v) for v in (list(x) + [0, 0, 0, 0])[:4]) for x in p.get("vec4", [])]
        k = [float(v) for v in (list(p.get("k", [])) + [0, 0, 0, 0])[:4]]
    vecs = vecs[:8]
    return {"u_p": vecs + [(0.0, 0.0, 0.0, 0.0)] * (8 - len(vecs)), "u_n": len(vecs), "u_k": k}


def set_array(prog, name: str, values: list) -> None:
    """Array uniforms: the GLSL compiler trims arrays to the highest index a preset uses, so size to array_length."""
    uni = prog.get(name, None)
    if uni is None:
        return
    n = max(1, int(getattr(uni, "array_length", 1)))
    uni.value = tuple(values[:n]) if n > 1 else values[0]


def _context():
    try:
        import moderngl
    except ImportError as e:
        raise EngineUnavailable("moderngl not installed") from e
    last = None
    for kw in ({}, {"backend": "egl"}):
        try:
            return moderngl.create_standalone_context(require=330, **kw)
        except Exception as e:
            last = e
    raise EngineUnavailable(f"no OpenGL 3.3 context: {last}")


def render(scene_data: dict, dur: float, fps: int, W: int, H: int, out: Path, colors: dict | None = None,
           lesson_dir: Path | None = None, supersample: int = 1) -> Path:
    """Render `dur` seconds of the shader to an H.264 MP4 (exact frame count = round(dur * fps))."""
    import numpy as np
    from ..util import ENV, which
    if not which("ffmpeg"):
        raise EngineUnavailable("ffmpeg missing")
    preset = scene_data.get("preset", "interference")
    custom = None
    if scene_data.get("glsl"):
        gp = Path(lesson_dir or ".") / scene_data["glsl"]
        custom = gp.read_text(encoding="utf-8") if gp.exists() else str(scene_data["glsl"])
        preset = "custom"
    src = fragment_source(preset, custom)
    u = uniforms(preset, scene_data.get("params"))
    colors = colors or {}
    ctx = _context()
    ss = max(1, int(supersample))
    rw, rh = W * ss, H * ss
    try:
        prog = ctx.program(vertex_shader=VERT, fragment_shader=src)
        vbo = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], dtype="f4").tobytes())
        vao = ctx.vertex_array(prog, [(vbo, "2f", "in_pos")])
        fbo = ctx.framebuffer(color_attachments=[ctx.texture((rw, rh), 3)])
        fbo.use()

        def setu(name, val):
            if prog.get(name, None) is not None:       # unused uniforms are optimised away
                prog[name].value = val

        setu("u_res", (float(rw), float(rh)))
        setu("u_dur", float(dur))
        setu("u_ink", hex_rgb(colors.get("ink", "#070C18")))
        setu("u_accent", hex_rgb(colors.get("accent", "#2EE8D0")))
        setu("u_text", hex_rgb(colors.get("text", "#F3F6FB")))
        setu("u_n", u["u_n"])
        set_array(prog, "u_p", u["u_p"])
        set_array(prog, "u_k", u["u_k"])
        n = max(1, int(round(dur * fps)))
        out.parent.mkdir(parents=True, exist_ok=True)
        vf = ["-vf", f"vflip,scale={W}:{H}:flags=lanczos"] if ss > 1 else ["-vf", "vflip"]
        cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{rw}x{rh}", "-r", str(fps),
               "-i", "-", *vf, "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", str(out)]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE, env=ENV)
        try:
            for i in range(n):
                setu("u_time", i / fps)
                ctx.clear()
                vao.render(mode=5)      # TRIANGLE_STRIP
                p.stdin.write(fbo.read(components=3))
        finally:
            p.stdin.close()
            rc = p.wait()
        if rc:
            raise RuntimeError(f"ffmpeg exited {rc} while encoding shader frames")
    finally:
        ctx.release()
    return out
