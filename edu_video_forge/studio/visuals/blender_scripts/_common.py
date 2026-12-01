# Runs inside Blender after the scene exists (from a .blend or a builder script): apply output settings and render.
# Device policy: EEVEE first (fast, fine on a 4 GB RTX 3050). Cycles picks OPTIX -> CUDA -> HIP -> METAL -> CPU
# and sizes tiles / texture limits to the GPU memory passed in "vram_gb" so 4 GB laptops do not run out of VRAM.
import json
import os
import sys

import bpy

pj = sys.argv[sys.argv.index("--") + 1]
p = json.load(open(pj))
sc = bpy.context.scene
out = p["out"]
if not os.path.isabs(out):                       # remote jobs ship relative paths (job folder = params folder)
    out = os.path.join(os.path.dirname(os.path.abspath(pj)), out)
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = p["width"], p["height"], 100
sc.render.fps = p["fps"]
sc.frame_start = 1
sc.frame_end = p["frames"]
sc.render.image_settings.file_format = "PNG"
sc.render.filepath = out
engines = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
engine = p["engine"]
if engine == "BLENDER_EEVEE_NEXT" and engine not in engines:
    engine = "BLENDER_EEVEE"
if engine == "BLENDER_EEVEE" and engine not in engines and "BLENDER_EEVEE_NEXT" in engines:
    engine = "BLENDER_EEVEE_NEXT"
sc.render.engine = engine


def pick_cycles_device(order):
    """Enable the first GPU backend that has devices; returns its name or 'CPU'."""
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
    except Exception:
        return "CPU"
    for kind in order:
        if kind == "CPU":
            break
        try:
            prefs.compute_device_type = kind
        except Exception:
            continue
        try:
            prefs.refresh_devices()
        except Exception:
            prefs.get_devices()
        devs = [d for d in prefs.devices if d.type == kind]
        if devs:
            for d in prefs.devices:
                d.use = d.type == kind            # GPU only; mixing the laptop CPU in slows OptiX down
            return kind
    return "CPU"


if engine == "CYCLES":
    want = (p.get("device") or "auto").upper()
    order = ["OPTIX", "CUDA", "HIP", "METAL", "ONEAPI", "CPU"] if want == "AUTO" else [want, "CPU"]
    if p.get("metal") and want == "AUTO":
        order = ["METAL", "CPU"]
    kind = pick_cycles_device(order)
    sc.cycles.device = "GPU" if kind != "CPU" else "CPU"
    sc.cycles.samples = p["samples"]
    try:
        sc.cycles.use_adaptive_sampling = True
        sc.cycles.adaptive_threshold = 0.02
    except Exception:
        pass
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPTIX" if kind == "OPTIX" else "OPENIMAGEDENOISE"
    except Exception:
        sc.cycles.use_denoising = bool(getattr(bpy.app.build_options, "openimagedenoise", False))
    vram = float(p.get("vram_gb") or 0)
    if kind != "CPU" and vram and vram <= 6:
        # 4 GB class GPU: tile the frame so big frames (1440p/4K) fit, cap textures, keep BVH small, persistent data
        # off (it holds the scene in VRAM between frames).
        try:
            sc.cycles.use_auto_tile = True
            sc.cycles.tile_size = 512 if vram <= 4 else 1024
        except Exception:
            pass
        try:
            sc.cycles.texture_limit_render = "2048" if vram <= 4 else "4096"
        except Exception:
            pass
        sc.render.use_persistent_data = False
        try:
            sc.cycles.max_bounces = min(sc.cycles.max_bounces, 8)
        except Exception:
            pass
    else:
        try:
            sc.cycles.use_auto_tile = True
            sc.cycles.tile_size = 2048
        except Exception:
            pass
        sc.render.use_persistent_data = kind != "CPU"
    print(f"[evf] cycles device {kind} samples {p['samples']} vram {vram or '?'} GB", flush=True)
else:
    try:
        sc.eevee.taa_render_samples = p["samples"]
    except Exception:
        pass
    print(f"[evf] {engine} samples {p['samples']}", flush=True)
bpy.ops.render.render(animation=True)
