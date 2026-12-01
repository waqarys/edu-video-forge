# Brand 3D logo sting (default The_Practical_Guide): teal compass ring + north tick + extruded "PG" on ink, slow camera push-in.
import json
import math
import sys

import bpy

p = json.load(open(sys.argv[sys.argv.index("--") + 1]))
N = p["frames"]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
world = bpy.data.worlds.new("ink")
sc.world = world
world.use_nodes = True
sc.view_settings.view_transform = "Standard"
B = p.get("brand") or {}


def lin(h, fallback):
    """sRGB hex -> linear RGB tuple (brand profile colours; defaults = The_Practical_Guide)."""
    if not h:
        return fallback
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


world.node_tree.nodes["Background"].inputs[0].default_value = (*lin(B.get("ink"), (0.0016, 0.0037, 0.0109)), 1)


def mat(name, rgb, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = 0.35
    if emit:
        b.inputs["Emission Color"].default_value = (*rgb, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


teal = mat("teal", lin(B.get("accent"), (0.027, 0.80, 0.63)), emit=1.1)        # accent (#2EE8D0)
white = mat("white", lin(B.get("text"), (0.90, 0.92, 0.96)), emit=1.0)
bpy.ops.mesh.primitive_torus_add(major_radius=2.0, minor_radius=0.07, major_segments=160)
ring = bpy.context.object
ring.data.materials.append(teal)
ring.rotation_euler = (math.pi / 2, 0, 0)
bpy.ops.mesh.primitive_torus_add(major_radius=1.82, minor_radius=0.015, major_segments=160)
inner = bpy.context.object
inner.data.materials.append(teal)
inner.rotation_euler = (math.pi / 2, 0, 0)
bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.16, depth=0.05, location=(0, 0, 1.62))
tick = bpy.context.object
tick.rotation_euler = (math.pi / 2, 0, math.pi / 2 * 0)
tick.data.materials.append(teal)
bpy.ops.object.text_add(location=(0, 0, -0.12))
t = bpy.context.object
t.data.body = p["data"].get("text", B.get("monogram", "PG"))
t.data.align_x, t.data.align_y = "CENTER", "CENTER"
t.data.size = 1.5
t.data.extrude = 0.12
t.data.bevel_depth = 0.015
t.rotation_euler = (math.pi / 2, 0, 0)
t.data.materials.append(white)
for o in (ring, inner, tick, t):
    o.rotation_mode = "XYZ"
# animation: ring spins in, text rises, gentle orbit
ring.rotation_euler[1] = math.radians(-120)
ring.keyframe_insert("rotation_euler", frame=1)
ring.rotation_euler[1] = 0
ring.keyframe_insert("rotation_euler", frame=max(2, int(N * 0.55)))
t.location[2] = -0.9
t.scale = (0.6, 0.6, 0.6)
t.keyframe_insert("location", frame=max(1, int(N * 0.15)))
t.keyframe_insert("scale", frame=max(1, int(N * 0.15)))
t.location[2] = -0.12
t.scale = (1, 1, 1)
t.keyframe_insert("location", frame=max(2, int(N * 0.6)))
t.keyframe_insert("scale", frame=max(2, int(N * 0.6)))
bpy.ops.object.camera_add(location=(0, -17, 0.4), rotation=(math.radians(90), 0, 0))
cam = bpy.context.object
sc.camera = cam
cam.data.lens = 50
cam.keyframe_insert("location", frame=1)
cam.location = (0.0, -12.5, 0.1)
cam.keyframe_insert("location", frame=N)
bpy.ops.object.light_add(type="AREA", location=(3, -4, 4))
bpy.context.object.data.energy = 600
