# Visual engines: Manim, OpenGL, WebGL, Blender (and you)

Every scene in `lesson.yaml` is rendered by one engine. Mixing engines in one lesson is the easiest way to make
videos that never look like one flat slide template (YPP guardrail 2) and to keep viewers watching (a visual change
every 45–90 s). `evf engines` shows what works on this machine; `evf mix <lesson>` shows the engine timeline.

| Engine | Scene | Runs on | Falls back to |
|---|---|---|---|
| **Manim (Cairo)** | `title agenda concept dsa code terminal ide colab jupyter recap quiz outro` | CPU, Manim Community ≥ 0.19 (locked 0.22) | – |
| **Manim (OpenGL renderer)** | any Manim scene with `renderer: opengl` (or `visuals.manim_renderer: opengl/auto`) | GPU via ModernGL (WGL / CGL / EGL) | Cairo, automatically |
| **ModernGL shader** | `type: shader` (`preset: interference \| field \| mandelbrot \| surface` or your `glsl:`) | GPU, any OpenGL 3.3 context; llvmpipe works headless | Manim card |
| **WebGL / Three.js** | `type: webgl` (`preset: orbit \| molecule \| surface \| bars \| vectors \| custom`) | Chromium via Playwright (D3D11/Metal/SwiftShader) | Manim card |
| **Blender** | `type: blender` (`.blend`, `script:`, or `script: concept3d` + `objects:`) | EEVEE / Cycles OptiX-CUDA-Metal; Mac Studio over SSH | CPU retry, then card |
| **OBS screen / camera** | `capture ide colab jupyter terminal` + `captures/`, `facecam`, PiP `camera:` | your recordings | Manim slot card |

Engines that are missing never break a render: the scene falls back (route `webgl->manim`, `shader->manim` in
`visuals/index.json`) and `evf review` / `evf ypp` show it.

## Install

```powershell
uv sync                                   # Manim CE (Cairo + OpenGL renderer, ModernGL)
uv sync --extra opengl                    # pins moderngl explicitly (shader scenes)
uv sync --extra webgl                     # Playwright, then once:
uv run playwright install chromium
winget install BlenderFoundation.Blender  # or render Blender on the Mac Studio (docs/REMOTE_BLENDER.md)
uv run evf engines                        # what works here + hardware notes
```

## Manim (Cairo and OpenGL)

```yaml
- type: concept
  renderer: opengl          # GPU renderer for this scene; Cairo if no GL context or it crashes
  bullets: [...]
```

`studio.yaml` → `visuals.manim_renderer: cairo | opengl | auto`. The OpenGL renderer can end a few frames early;
the visual stage pads the last frame so timing stays exact. For the smoothest motion on GPU-heavy lessons set
`video.fps: 60` (course `defaults:` or lesson `config:`).

## OpenGL shaders (ModernGL)

```yaml
- type: shader
  title: "Two sources, one pattern"
  preset: interference      # interference | field | mandelbrot | surface
  params: {sources: [[-0.3, 0], [0.3, 0]], wavelength: 0.08, speed: 0.5}
  # field:      params: {charges: [[-0.4, 0, 1], [0.4, 0, -1]]}
  # mandelbrot: params: {center: [-0.7436, 0.1318], zoom_rate: 0.35}
  # surface:    params: {a: 1.0, b: 1.3}
  # custom:     glsl: shaders/my.frag   (define vec3 shade(vec2 uv, float t))
```

Frames render off-screen at the lesson resolution and pipe straight into ffmpeg (exact frame count). Brand colours
come from the active brand profile. `visuals.shader.supersample: 2` gives 2×2 SSAA.

## WebGL / Three.js

```yaml
- type: webgl
  title: "Planets on their orbits"
  preset: orbit             # orbit | molecule | surface | bars | vectors | custom
  view: {distance: 13, height: 6, orbit_speed: 0.06}    # camera path (camera: stays the face-cam layout)
  caption: "Planets closer to the Sun move faster"
  params: {planets: [{name: Earth, radius: 4, size: 0.3, color: "#4FA3FF", speed: 1.0}]}
  # surface: params: {expr: "sin(x + t) * cos(y)", range: 6, height: 2.5}
  # vectors: params: {fx: "-y", fy: "x"}
  # custom:  script: webgl/my_scene.js
```

A custom module exports `default ({THREE, scene, camera, params, colors, label, duration}) => (t) => { ... }`.

Each page is used twice:

1. **Rendered**: Playwright opens `?capture=1`, calls `EVF.render(t)` for every frame (deterministic, any fps), and
   pipes screenshots to ffmpeg. `visuals.webgl.gpu: software` forces SwiftShader for CI.
2. **Live in OBS**: `evf prep` writes `recording/webgl/<scene>.html`; the OBS collection's **Live WebGL + Face PiP**
   scene loads it as a Browser Source. Right-click → Interact to orbit/zoom with the mouse while you explain on
   camera: a real, human-driven segment.

Three.js loads from unpkg (`three@0.170.0`); set `visuals.webgl.three_url` to a vendored `three.module.js` to render
offline.

## Blender: camera and lighting presets

```yaml
- type: blender
  title: "Earth spins like a top"
  script: concept3d         # builder: primitives + labels from YAML
  shot: orbit               # orbit | dolly | turntable | top | closeup | crane   (or {preset: dolly, lens: 70})
  lighting: dramatic        # studio | soft | dramatic | daylight | neon
  objects:
    - {shape: sphere, label: Earth, color: "#4FA3FF", size: 1.2, rotation: [0, 23.5, 0], spin: 1.0}
    - {shape: sphere, label: Sun, color: "#FFC857", size: 0.6, location: [5, 2, 1], emit: 4}
  seconds: 8
```

Shapes: `sphere cube cylinder cone torus plane monkey text arrow`. Presets are resolved in Python
(`visuals/blender_presets.py`, unit-tested) and shipped as numbers in `params["rig"]`, so `.blend` files and other
scripts can use them too. Device policy (unchanged): EEVEE first; Cycles OPTIX → CUDA → HIP → METAL → CPU with 4 GB
VRAM tiling. New: if a local GPU render fails (out of VRAM, driver hiccup) the same job is retried on the CPU.

## Hardware notes

* **RTX 3050 laptop (4 GB)**: Manim OpenGL + shaders on the GPU (WGL); WebGL via Chromium's ANGLE/D3D11; Blender
  EEVEE, Cycles OptiX/CUDA with tiling; NVENC encode. Keep shader/WebGL at 1080p60; send 1440p/4K Cycles to the Mac.
* **Mac Studio (Apple Silicon)**: ModernGL uses the OpenGL 4.1 core profile (Metal-backed); Chromium WebGL on Metal;
  Cycles on Metal; VideoToolbox encode.
* **No GPU (CI / the bot box)**: everything still runs on llvmpipe / SwiftShader, just slower.

## The visual-variety mixer

`evf mix <lesson>`:

```
solar-system: 9 scenes · 109s · engines manim 48%, webgl 18%, manim-gl 15%, camera 13%, blender 7% · human 13%
      0.0s + 14.0s  s01    facecam   OBS face cam  + face full
     32.1s + 19.1s  s04    webgl     Three.js / WebGL
     ...
suggestions / pattern interrupts to add: ...
```

The same timeline drives the YPP visual checks, the OBS pop-in prompts and the CapCut INSERT markers. Thresholds:
`studio.yaml` → `mixer:` (`interrupt_min_s: 45`, `interrupt_max_s: 90`, `max_same_engine_run: 4`, `min_engines: 2`).
