"""Camera and lighting presets for Blender scenes, resolved in Python (testable without Blender) and shipped to the
headless job in params.json as numbers. The builder script blender_scripts/concept3d.py applies them; custom
.blend files and other scripts can read `params["rig"]` too.

lesson.yaml:
  - type: blender
    script: concept3d
    shot: orbit              # camera preset: orbit | dolly | turntable | top | closeup | crane
                             # (`camera:` stays the face-cam layout: off | pip | full | side)
    lighting: studio         # studio | soft | dramatic | daylight | neon
    objects:
      - {shape: sphere, label: "Nucleus", color: "#FF6B6B", size: 1.0, location: [0, 0, 0]}
      - {shape: torus, size: 2.2, color: "#2EE8D0", spin: 0.5}
"""
from __future__ import annotations

import math

CAMERAS = {
    # start/end: (distance, height, angle_deg); lens in mm. The camera tracks the target the whole time.
    "orbit": {"start": (9.0, 3.5, 30), "end": (9.0, 3.5, 120), "lens": 40},
    "dolly": {"start": (12.0, 2.5, 45), "end": (6.5, 1.8, 45), "lens": 45},
    "turntable": {"start": (9.0, 2.0, 0), "end": (9.0, 2.0, 360), "lens": 50},
    "top": {"start": (0.5, 11.0, 0), "end": (0.5, 9.0, 60), "lens": 35},
    "closeup": {"start": (4.5, 1.2, 20), "end": (3.8, 1.0, 40), "lens": 70},
    "crane": {"start": (10.0, 0.6, 60), "end": (8.0, 6.5, 80), "lens": 35},
}

LIGHTS = {
    # kind, energy (W for area/point/spot, strength for sun), colour, position (x, y, z), size; world = ambient strength
    "studio": {"world": 0.25, "lights": [
        {"name": "key", "kind": "AREA", "energy": 900, "color": "#FFF4E6", "pos": (5, -5, 6), "size": 4},
        {"name": "fill", "kind": "AREA", "energy": 300, "color": "#E6F0FF", "pos": (-6, -3, 3), "size": 6},
        {"name": "rim", "kind": "AREA", "energy": 600, "color": "accent", "pos": (0, 7, 5), "size": 3}]},
    "soft": {"world": 0.6, "lights": [
        {"name": "sky", "kind": "AREA", "energy": 500, "color": "#FFFFFF", "pos": (0, 0, 9), "size": 12}]},
    "dramatic": {"world": 0.05, "lights": [
        {"name": "spot", "kind": "SPOT", "energy": 2500, "color": "#FFF0DC", "pos": (4, -4, 8), "size": 0.3},
        {"name": "rim", "kind": "AREA", "energy": 800, "color": "accent", "pos": (-3, 6, 3), "size": 2}]},
    "daylight": {"world": 0.8, "lights": [
        {"name": "sun", "kind": "SUN", "energy": 4.0, "color": "#FFF6E0", "pos": (6, -6, 10), "size": 0.1}]},
    "neon": {"world": 0.03, "lights": [
        {"name": "teal", "kind": "AREA", "energy": 700, "color": "accent", "pos": (-5, -3, 3), "size": 3},
        {"name": "magenta", "kind": "AREA", "energy": 700, "color": "#FF4FD8", "pos": (5, -3, 3), "size": 3},
        {"name": "top", "kind": "AREA", "energy": 250, "color": "#FFFFFF", "pos": (0, 0, 8), "size": 6}]},
}

SHAPES = ("sphere", "cube", "cylinder", "cone", "torus", "plane", "monkey", "text", "arrow")


def _pos(distance: float, height: float, angle_deg: float, target=(0.0, 0.0, 0.0)) -> tuple[float, float, float]:
    a = math.radians(angle_deg)
    return (round(target[0] + distance * math.cos(a), 4), round(target[1] - distance * math.sin(a), 4), round(target[2] + height, 4))


def camera_rig(name: str = "orbit", target=(0.0, 0.0, 0.0), overrides: dict | None = None) -> dict:
    if name not in CAMERAS:
        raise ValueError(f"unknown camera preset {name!r}; one of {sorted(CAMERAS)}")
    c = {**CAMERAS[name], **(overrides or {})}
    target = tuple(float(x) for x in target)
    return {"preset": name, "lens": float(c["lens"]), "target": target,
            "start": _pos(*c["start"], target=target), "end": _pos(*c["end"], target=target),
            "path": "arc" if name in ("orbit", "turntable", "top") else "line",
            "arc": {"distance": [c["start"][0], c["end"][0]], "height": [c["start"][1], c["end"][1]],
                    "angle": [c["start"][2], c["end"][2]]}}


def lighting(name: str = "studio", accent: str = "#2EE8D0", scale: float = 1.0) -> dict:
    if name not in LIGHTS:
        raise ValueError(f"unknown lighting preset {name!r}; one of {sorted(LIGHTS)}")
    L = LIGHTS[name]
    return {"preset": name, "world": L["world"],
            "lights": [{**l, "color": accent if l["color"] == "accent" else l["color"],
                        "energy": round(l["energy"] * scale, 3)} for l in L["lights"]]}


def objects(items: list | None) -> list[dict]:
    out = []
    for i, o in enumerate(items or []):
        shape = (o.get("shape") or "sphere").lower()
        if shape not in SHAPES:
            raise ValueError(f"object #{i + 1}: shape {shape!r} not in {SHAPES}")
        out.append({"shape": shape, "label": o.get("label", ""), "text": o.get("text", ""),
                    "color": o.get("color", "accent"), "size": float(o.get("size", 1.0)),
                    "location": [float(v) for v in (o.get("location") or [0, 0, 0])],
                    "rotation": [float(v) for v in (o.get("rotation") or [0, 0, 0])],
                    "spin": float(o.get("spin", 0.0)), "emit": float(o.get("emit", 0.0)),
                    "appear": float(o.get("appear", i * 0.15))})
    return out


def rig(data: dict, accent: str = "#2EE8D0") -> dict:
    """Everything concept3d.py needs from the scene's YAML: camera, lights, objects."""
    cam = data.get("shot") or "orbit"
    cam_name, cam_over = (cam, None) if isinstance(cam, str) else (cam.get("preset", "orbit"), {k: v for k, v in cam.items() if k != "preset"})
    light = data.get("lighting") or "studio"
    return {"camera": camera_rig(cam_name, data.get("target") or (0, 0, 0), cam_over),
            "lighting": lighting(light, accent, float(data.get("light_scale", 1.0))),
            "objects": objects(data.get("objects")), "floor": bool(data.get("floor", True))}
