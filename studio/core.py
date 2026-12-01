"""Scene basics: clean slate, mesh builders (data API only), bevels, parenting, aiming."""
import math, os
import bpy, bmesh
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def reset_scene():
    for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.lights, bpy.data.cameras,
                 bpy.data.materials, bpy.data.images, bpy.data.worlds):
        for b in list(coll):
            coll.remove(b)
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new("WORLD")
    scene.unit_settings.system = "METRIC"
    return scene


def link(obj, parent=None):
    bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None)
    o.location = loc
    return link(o, parent)


def _finish(name, bm, mat=None, smooth=True, parent=None, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    if mat is not None:
        me.materials.append(mat)
    o.location = loc
    return link(o, parent)


def box(name, size, loc=(0, 0, 0), mat=None, bevel=0.0, segments=3, parent=None, origin_bottom=False):
    """Axis-aligned box of `size` (x, y, z) metres centred on loc (or sitting on loc if origin_bottom)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]; v.co.y *= size[1]; v.co.z *= size[2]
        if origin_bottom:
            v.co.z += size[2] / 2
    o = _finish(name, bm, mat, True, parent, loc)
    if bevel > 0:
        add_bevel(o, bevel, segments)
    return o


def cylinder(name, radius, depth, loc=(0, 0, 0), mat=None, bevel=0.0, segments=48, radius_top=None,
             parent=None, origin_bottom=False, cap=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=segments,
                          radius1=radius, radius2=radius if radius_top is None else radius_top, depth=depth)
    if origin_bottom:
        for v in bm.verts:
            v.co.z += depth / 2
    o = _finish(name, bm, mat, True, parent, loc)
    if bevel > 0:
        add_bevel(o, bevel, 3)
    return o


def plane(name, sx, sy, loc=(0, 0, 0), mat=None, parent=None, uv=True):
    bm = bmesh.new()
    vs = [bm.verts.new((x * sx / 2, y * sy / 2, 0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = bm.faces.new(vs)
    if uv:
        l = bm.loops.layers.uv.new("UVMap")
        for loop, co in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            loop[l].uv = co
    return _finish(name, bm, mat, False, parent, loc)


def add_bevel(obj, width, segments=3):
    m = obj.modifiers.new("Bevel", "BEVEL")
    m.width = width
    m.segments = segments
    m.limit_method = "ANGLE"
    m.angle_limit = math.radians(40)
    m.harden_normals = False
    w = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    w.keep_sharp = False
    return m


def look_at(obj, target, roll=0.0):
    d = Vector(target) - obj.matrix_world.translation if obj.parent else Vector(target) - obj.location
    q = d.to_track_quat("-Z", "Y")
    obj.rotation_euler = q.to_euler()
    obj.rotation_euler.rotate_axis("Z", roll)
