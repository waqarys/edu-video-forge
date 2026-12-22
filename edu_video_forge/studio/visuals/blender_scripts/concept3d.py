# Concept / diagram builder: primitives + labels from the lesson YAML, camera and lighting presets resolved in
# Python (visuals/blender_presets.py -> params["rig"]), brand colours, then _common.py applies output + device
# (EEVEE first; Cycles OPTIX -> CUDA -> HIP -> METAL -> CPU) and renders.
import json
import math
import sys

import bpy

p = json.load(open(sys.argv[sys.argv.index("--") + 1]))
N = max(1, int(p["frames"]))
R = p.get("rig") or {}
B = p.get("brand") or {}
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
try:
    sc.view_settings.view_transform = "AgX"
except Exception:
    sc.view_settings.view_transform = "Standard"


def lin(h, fallback=(0.8, 0.8, 0.8)):
    if not h or not str(h).startswith("#"):
        return fallback
    h = str(h).lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


ACCENT = lin(B.get("accent"), (0.027, 0.80, 0.63))
INK = lin(B.get("ink"), (0.0016, 0.0037, 0.0109))
TEXT = lin(B.get("text"), (0.90, 0.92, 0.96))

world = bpy.data.worlds.new("evf")
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (*INK, 1)
bg.inputs[1].default_value = float((R.get("lighting") or {}).get("world", 0.3))


def colour(c):
    return ACCENT if c in (None, "", "accent") else TEXT if c == "text" else lin(c)


def material(name, rgb, emit=0.0, rough=0.38):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    if emit:
        for key in ("Emission Color", "Emission"):
            if key in b.inputs:
                b.inputs[key].default_value = (*rgb, 1)
                break
        b.inputs["Emission Strength"].default_value = emit
    return m


def add_label(text, loc, size=0.35):
    bpy.ops.object.text_add(location=(loc[0], loc[1], loc[2]))
    t = bpy.context.object
    t.data.body = text
    t.data.align_x, t.data.align_y = "CENTER", "CENTER"
    t.data.size = size
    t.data.extrude = 0.01
    t.rotation_euler = (math.radians(80), 0, 0)
    t.data.materials.append(material("label", TEXT, emit=0.6))
    return t


ADD = {
    "sphere": lambda s: bpy.ops.mesh.primitive_uv_sphere_add(radius=s, segments=64, ring_count=32),
    "cube": lambda s: bpy.ops.mesh.primitive_cube_add(size=s * 1.6),
    "cylinder": lambda s: bpy.ops.mesh.primitive_cylinder_add(radius=s * 0.6, depth=s * 1.6, vertices=64),
    "cone": lambda s: bpy.ops.mesh.primitive_cone_add(radius1=s * 0.7, depth=s * 1.6, vertices=64),
    "torus": lambda s: bpy.ops.mesh.primitive_torus_add(major_radius=s, minor_radius=s * 0.08, major_segments=128),
    "plane": lambda s: bpy.ops.mesh.primitive_plane_add(size=s * 2),
    "monkey": lambda s: bpy.ops.mesh.primitive_monkey_add(size=s * 1.4),
}

for i, o in enumerate(R.get("objects") or []):
    loc = o["location"]
    if o["shape"] == "text":
        ob = add_label(o.get("text") or o.get("label") or "?", loc, size=o["size"] * 0.6)
    elif o["shape"] == "arrow":
        bpy.ops.mesh.primitive_cylinder_add(radius=0.05 * o["size"], depth=o["size"] * 1.6, location=loc)
        ob = bpy.context.object
        bpy.ops.mesh.primitive_cone_add(radius1=0.14 * o["size"], depth=0.35 * o["size"],
                                        location=(loc[0], loc[1], loc[2] + o["size"] * 0.95))
        tip = bpy.context.object
        tip.parent = ob
        tip.data.materials.append(material(f"o{i}_tip", colour(o["color"]), o["emit"]))
    else:
        ADD[o["shape"]](o["size"])
        ob = bpy.context.object
        ob.location = loc
        try:
            bpy.ops.object.shade_smooth()
        except Exception:
            pass
    ob.rotation_euler = tuple(math.radians(v) for v in o["rotation"])
    if o["shape"] != "text":
        ob.data.materials.append(material(f"o{i}", colour(o["color"]), o["emit"]))
    # pop in (scale 0 -> 1) at its appear time, then optional spin around Z for the whole shot
    f0 = max(1, int(o["appear"] * p["fps"]) + 1)
    ob.scale = (0.001, 0.001, 0.001)
    ob.keyframe_insert("scale", frame=f0)
    ob.scale = (1, 1, 1)
    ob.keyframe_insert("scale", frame=f0 + int(0.4 * p["fps"]))
    if o["spin"]:
        ob.keyframe_insert("rotation_euler", frame=1)
        ob.rotation_euler[2] += o["spin"] * 2 * math.pi * N / p["fps"] / 10
        ob.keyframe_insert("rotation_euler", frame=N)
    if o.get("label") and o["shape"] != "text":
        add_label(o["label"], (loc[0], loc[1] - o["size"] * 1.2, loc[2] - o["size"] * 0.9), size=0.32)

if R.get("floor", True):
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, -1.6))
    bpy.context.object.data.materials.append(material("floor", tuple(c * 1.6 for c in INK), rough=0.6))

for L in (R.get("lighting") or {}).get("lights", []):
    data = bpy.data.lights.new(L["name"], L["kind"])
    data.energy = L["energy"]
    data.color = lin(L["color"], TEXT) if str(L["color"]).startswith("#") else ACCENT
    if L["kind"] == "AREA":
        data.size = L.get("size", 2)
    lo = bpy.data.objects.new(L["name"], data)
    lo.location = L["pos"]
    sc.collection.objects.link(lo)
    tc = lo.constraints.new("TRACK_TO")
    tgt = bpy.data.objects.new(f"{L['name']}_aim", None)
    sc.collection.objects.link(tgt)
    tc.target = tgt

cam_r = R.get("camera") or {"start": (9, -3, 3.5), "end": (9, 3, 3.5), "lens": 40, "target": (0, 0, 0), "path": "line"}
cam_data = bpy.data.cameras.new("cam")
cam_data.lens = cam_r["lens"]
cam = bpy.data.objects.new("cam", cam_data)
sc.collection.objects.link(cam)
sc.camera = cam
aim = bpy.data.objects.new("aim", None)
aim.location = cam_r["target"]
sc.collection.objects.link(aim)
tr = cam.constraints.new("TRACK_TO")
tr.target = aim


def ease(x):
    return x * x * (3 - 2 * x)


step = max(1, N // 24)                        # ~24 keys per shot is plenty; Bezier smooths between them
for f in list(range(1, N + 1, step)) + [N]:
    k = ease((f - 1) / max(1, N - 1))
    if cam_r.get("path") == "arc":
        a = cam_r["arc"]
        d = a["distance"][0] + (a["distance"][1] - a["distance"][0]) * k
        h = a["height"][0] + (a["height"][1] - a["height"][0]) * k
        ang = math.radians(a["angle"][0] + (a["angle"][1] - a["angle"][0]) * k)
        t = cam_r["target"]
        cam.location = (t[0] + d * math.cos(ang), t[1] - d * math.sin(ang), t[2] + h)
    else:
        s, e = cam_r["start"], cam_r["end"]
        cam.location = tuple(s[i] + (e[i] - s[i]) * k for i in range(3))
    cam.keyframe_insert("location", frame=f)
print(f"[evf] concept3d: {len(R.get('objects') or [])} objects, camera {cam_r.get('preset')}, lights "
      f"{(R.get('lighting') or {}).get('preset')}", flush=True)
