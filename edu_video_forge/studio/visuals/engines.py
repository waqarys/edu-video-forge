"""Visual engines: which renderer draws each scene, whether it can run on this machine, and the fallback chain.

  manim      Manim Community, Cairo renderer (default)   templates in manim_scenes.py; always available
  manim-gl   Manim Community, OpenGL renderer            `renderer: opengl` per scene or visuals.manim_renderer
  shader     ModernGL GLSL fragment shaders              shader.py: wave interference, fields, fractals, f(x, y) plots
  webgl      Three.js page captured frame-exact          webgl.py: Playwright/Chromium headless, or live in OBS
  blender    headless bpy (EEVEE / Cycles)               blender.py: laptop GPU, Mac Studio over SSH, CPU fallback
  screen     OBS screen captures                         capture.py (zoom/pan/cursor)
  camera     you on camera (facecam scenes, PiP layers)  OBS recordings/
  broll      your own clips / stills                     render.broll

Every GPU/optional engine fails soft: a scene whose engine is missing (or crashes) falls back to the Manim
template, and the review notes it, so a lesson always renders.
"""
from __future__ import annotations

import functools
import importlib.util
import platform

ENGINES = {
    "manim": {"label": "Manim (Cairo)", "kind": "2d", "install": "uv sync"},
    "manim-gl": {"label": "Manim (OpenGL renderer)", "kind": "2d/3d gpu", "install": "uv sync (moderngl ships with manim)"},
    "shader": {"label": "ModernGL GLSL shader", "kind": "gpu", "install": "uv sync --extra opengl"},
    "webgl": {"label": "Three.js / WebGL", "kind": "3d gpu", "install": "uv sync --extra webgl && uv run playwright install chromium"},
    "blender": {"label": "Blender (bpy headless)", "kind": "3d", "install": "winget install BlenderFoundation.Blender"},
    "screen": {"label": "OBS screen capture", "kind": "human", "install": "OBS Studio"},
    "camera": {"label": "OBS face cam", "kind": "human", "install": "OBS Studio"},
    "broll": {"label": "B-roll clip", "kind": "media", "install": "-"},
    "slides": {"label": "Your slides (PPTX/PDF/PNG)", "kind": "human", "install": "LibreOffice for PPTX"},
    "drawing": {"label": "Your tablet drawing / pen recording", "kind": "human", "install": "-"},
}
HUMAN = {"screen", "camera", "slides", "drawing"}
TYPE_ENGINE = {"slides": "slides", "drawing": "drawing", "facecam": "camera", "capture": "screen", "ide": "screen", "colab": "screen", "jupyter": "screen",
               "blender": "blender", "broll": "broll", "webgl": "webgl", "shader": "shader"}
ROUTE_ENGINE = {"slides": "slides", "drawing": "drawing", "custom-manim": "manim", "library": "manim",
                "capture": "screen", "clip": "blender", "blender": "blender", "broll": "broll", "webgl": "webgl",
                "shader": "shader", "manim": "manim", "manim-gl": "manim-gl"}


class EngineUnavailable(RuntimeError):
    """Raised by an engine adapter when its dependency is missing; the caller falls back to Manim."""


def _has(mod: str) -> bool:
    try:
        return importlib.util.find_spec(mod) is not None
    except (ImportError, ValueError):
        return False


@functools.lru_cache(maxsize=1)
def gl_context() -> tuple[bool, str]:
    """Can ModernGL open a headless OpenGL 3.3+ context here? (WGL on Windows, CGL on macOS, EGL/X11 on Linux)."""
    if not _has("moderngl"):
        return False, "moderngl not installed"
    import moderngl
    last = ""
    for kw in ({}, {"backend": "egl"}):
        try:
            ctx = moderngl.create_standalone_context(**kw)
            info = f"{ctx.info.get('GL_RENDERER', '?')} · GL {ctx.version_code}"
            ctx.release()
            return True, info
        except Exception as e:      # no display / driver: try the next backend
            last = str(e).splitlines()[0][:160] if str(e) else type(e).__name__
    return False, last


def manim_version() -> str | None:
    try:
        from importlib.metadata import version
        return version("manim")
    except Exception:
        return None


def playwright_ok() -> tuple[bool, str]:
    if not _has("playwright"):
        return False, "playwright not installed (uv sync --extra webgl; then uv run playwright install chromium)"
    return True, "playwright installed (run `uv run playwright install chromium` once)"


@functools.lru_cache(maxsize=1)
def probe() -> dict:
    """{engine: {'ok': bool, 'detail': str}} for doctor / `evf engines` / the mixer."""
    out = {}
    mv = manim_version()
    out["manim"] = {"ok": bool(mv), "detail": f"manim {mv}" if mv else "manim not installed"}
    gl_ok, gl_det = gl_context()
    has_gl_renderer = _has("manim.renderer.opengl_renderer")
    out["manim-gl"] = {"ok": bool(mv) and gl_ok and has_gl_renderer,
                       "detail": gl_det if gl_ok else f"OpenGL context unavailable ({gl_det}); Cairo fallback"}
    out["shader"] = {"ok": gl_ok, "detail": gl_det}
    pw, pw_det = playwright_ok()
    out["webgl"] = {"ok": pw, "detail": pw_det}
    try:
        from .blender import binary
        bl = binary()
    except Exception:
        bl = None
    out["blender"] = {"ok": bool(bl), "detail": bl or "Blender not found (local); remote Mac or clips/ still work"}
    for k in ("screen", "camera", "broll"):
        out[k] = {"ok": True, "detail": "media you record/drop in the lesson folder"}
    out["slides"] = {"ok": True, "detail": "your PPTX/PDF/PNG slides (LibreOffice needed only for PPTX/ODP)"}
    out["drawing"] = {"ok": True, "detail": "your tablet drawings or OBS pen recordings"}
    return out


def manim_renderer(cfg: dict, scene_data: dict | None = None, gl_ok: bool | None = None) -> str:
    """'opengl' or 'cairo'. Scene `renderer:` wins over visuals.manim_renderer; 'auto' = OpenGL when a context opens."""
    want = str((scene_data or {}).get("renderer") or ((cfg.get("visuals") or {}).get("manim_renderer")) or "cairo").lower()
    if want not in ("opengl", "auto"):
        return "cairo"
    if gl_ok is None:
        gl_ok = gl_context()[0] and _has("manim.renderer.opengl_renderer")
    return "opengl" if gl_ok else "cairo"


def engine_for(scene, route: str | None = None) -> str:
    """Engine label of a scene: from the actual render route when known (visuals/index.json), else from its type."""
    if route:
        if "->" in route:                       # e.g. "webgl->manim": fell back
            return "manim"
        return ROUTE_ENGINE.get(route, "manim")
    t = scene.type if hasattr(scene, "type") else scene.get("type")
    data = scene.data if hasattr(scene, "data") else scene
    if t == "terminal" and (data or {}).get("capture"):
        return "screen"
    eng = TYPE_ENGINE.get(t, "manim")
    if eng == "manim" and str((data or {}).get("renderer", "")).lower() == "opengl":
        return "manim-gl"
    return eng


def hardware_notes(nvidia: dict | None = None, mac: bool | None = None) -> list[str]:
    mac = platform.system() == "Darwin" if mac is None else mac
    notes = []
    if nvidia:
        notes += [f"{nvidia.get('name', 'NVIDIA GPU')}: Manim OpenGL + ModernGL shaders run on the GPU through WGL/GLX;"
                  " WebGL capture uses Chromium's ANGLE/D3D11 path; Blender EEVEE first, Cycles OptiX/CUDA with"
                  " 4 GB tiling; final encode NVENC.",
                  "Keep shader/WebGL scenes at 1080p60 on a 4 GB card; render 1440p/4K with Cycles via the Mac Studio."]
    if mac:
        notes += ["Apple Silicon: ModernGL uses the OpenGL 4.1 core profile (Metal-backed; deprecated but works);"
                  " Chromium WebGL runs on Metal via ANGLE; Blender Cycles on Metal; encode with VideoToolbox."]
    if not notes:
        notes = ["No GPU detected: shader/WebGL/OpenGL engines still run on a software rasteriser (llvmpipe / SwiftShader),"
                 " just slower; keep them short or render on the RTX laptop / Mac Studio."]
    return notes
