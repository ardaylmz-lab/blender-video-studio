"""Logo characters: an SVG mark extruded into a thick, bevelled toy, standing on two little feet, with a face in the house style
(black rounded bar eyes, a small mouth). Root origin on the ground between the feet; faces -Y. Height given in metres.
"""
import math
import bpy
from mathutils import Vector
from . import core
from .materials import principled


def import_svg(path, name):
    before = set(bpy.data.objects)
    bpy.ops.import_curve.svg(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for c in bpy.data.collections:
        if c.name.endswith(".svg") and not c.objects:
            bpy.data.collections.remove(c)
    if len(new) > 1:                                    # join the curve paths into one object
        with bpy.context.temp_override(active_object=new[0], selected_editable_objects=new, selected_objects=new):
            bpy.ops.object.join()
    o = new[0]
    o.name = name
    for c in list(o.users_collection):                  # move it into the scene collection
        c.objects.unlink(o)
    bpy.context.scene.collection.objects.link(o)
    return o


def logo_body(path, name, height, depth, mat, bevel=0.0025):
    """-> mesh object: the SVG extruded and bevelled, standing upright, centred in x, bottom at z=0, front at y=-depth/2."""
    o = import_svg(path, name)
    cu = o.data
    cu.dimensions = "2D"
    cu.fill_mode = "BOTH"
    cu.extrude = 0.5
    cu.bevel_depth = 0.0
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    m = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(m)
    xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]; zs = [v.co.z for v in me.vertices]
    w, h, d = max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)
    s = height / h
    cx, cy, cz = (max(xs) + min(xs)) / 2, min(ys), (max(zs) + min(zs)) / 2
    for v in me.vertices:                               # SVG XY -> world XZ (upright), extrude Z -> world Y (depth)
        x, y, z = (v.co.x - cx) * s, (v.co.y - cy) * s, (v.co.z - cz) / d * depth
        v.co = (x, z, y)
    me.update()
    m.data.materials.clear()
    m.data.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    core.add_bevel(m, bevel, 3)
    return m, w * s


def face(root, name, z, y_front, eye_gap, eye_h, mouth_w, black=None, parent=None, eye_w=None):
    """House-style face on a flat front: two rounded bar eyes and a mouth (an empty you can scale to talk)."""
    black = black or principled("MAT_face_black", "#0B0B0C", 0.6)
    par = parent or root
    eyes = []
    for sx, s in ((-1, "L"), (1, "R")):
        eyes.append(core.box(f"HERO_{name}_eye_{s}", (eye_w or eye_h * 0.38, 0.0016, eye_h), (sx * eye_gap / 2, y_front - 0.0008, z),
                             black, bevel=min(eye_h, eye_w or eye_h * 0.38) * 0.45, segments=4, parent=par))
    mouth = core.empty(f"RIG_{name}_mouth", (0, y_front - 0.0008, z - eye_h * 0.95), parent=par)
    core.box(f"HERO_{name}_mouth_b", (mouth_w, 0.0016, mouth_w * 0.32), (0, 0, 0), black, bevel=mouth_w * 0.14, segments=4, parent=mouth)
    return eyes, mouth


def feet(root, name, gap, size, mat):
    out = []
    for sx, s in ((-1, "L"), (1, "R")):
        out.append(core.box(f"HERO_{name}_foot_{s}", (size, size * 1.3, size * 0.7), (sx * gap / 2, 0, size * 0.35), mat, bevel=size * 0.3, segments=4, parent=root))
    return out
