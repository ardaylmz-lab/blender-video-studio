"""Toy-cartoon parts for logo characters: big glossy eyes (sclera, iris, pupil, glint, lids), capsule arms and feet,
and glossy plastic materials. Sizes in metres; characters are about 8-10 cm tall like the Claude Code mascot.
"""
import math
import bmesh, bpy
from mathutils import Vector
from . import core
from .materials import principled


def plastic(name, color, rough=0.22, coat=0.8):
    return principled(name, color, rough, coat=coat, coat_rough=0.06, rough_var=0.03, var_scale=200)


def sphere(name, r, loc, mat, parent=None, scale=(1, 1, 1), segs=32):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=segs // 2, radius=r)
    o = core._finish(name, bm, mat, True, parent, loc)
    o.scale = scale
    return o


def capsule(name, r, length, loc, mat, parent=None, rot=(0, 0, 0)):
    """A rounded stick along local Z."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=r)
    for v in bm.verts:
        v.co.z += length / 2 if v.co.z > 0 else -length / 2
    o = core._finish(name, bm, mat, True, parent, loc)
    o.rotation_euler = rot
    return o


def eye(name, loc, r, parent, iris=None, angry=0.0):
    """-> rig empty. A white glossy dome facing -Y with an iris, a pupil, a glint and two lids.
    Animate: rig['pupil'] (move in local XZ to look), lids' scale z for blinks, rig rotation for angle."""
    rig = core.empty(f"RIG_{name}", loc, parent=parent)
    white = principled("MAT_eye_white", "#FBFAF7", 0.12, coat=1.0, coat_rough=0.02)
    black = principled("MAT_eye_black", "#0A0A0B", 0.15, coat=1.0, coat_rough=0.02)
    glint = principled("MAT_eye_glint", "#FFFFFF", 0.2, emission="#FFFFFF", emission_strength=3.0)
    sphere(f"HERO_{name}_white", r, (0, 0, 0), white, rig, scale=(1, 0.55, 1.12))
    look = core.empty(f"RIG_{name}_look", (0, -r * 0.5, 0), parent=rig)
    if iris:
        c = core.cylinder(f"HERO_{name}_iris", r * 0.55, 0.0008, (0, -0.0012, 0), principled("MAT_iris_" + iris, iris, 0.15, coat=1.0), segments=40, parent=look)
        c.rotation_euler.x = math.pi / 2
    p = core.cylinder(f"HERO_{name}_pupil", r * (0.30 if iris else 0.48), 0.0008, (0, -0.0018, 0), black, segments=40, parent=look)
    p.rotation_euler.x = math.pi / 2
    g = core.cylinder(f"HERO_{name}_glint", r * 0.13, 0.0006, (-r * 0.16, -0.0024, r * 0.2), glint, segments=24, parent=look)
    g.rotation_euler.x = math.pi / 2
    lids = []
    for sz in (1, -1):                                       # lids: half-domes of the body colour, closed by scaling z
        lid = core.empty(f"RIG_{name}_lid{'T' if sz > 0 else 'B'}", (0, 0, 0), parent=rig)
        lids.append(lid)
    rig["look"] = look.name
    rig["angry"] = angry
    return rig


def lid_meshes(rig, r, mat):
    """Upper and lower lids in the body's material, parented to the lid empties (scale z of the empty 0..1 to close)."""
    out = []
    for sz, nm in ((1, "T"), (-1, "B")):
        e = bpy.data.objects[f"{rig.name}_lid{nm}"]
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=14, radius=r * 1.04)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z * sz < -1e-6], context="VERTS")
        o = core._finish(e.name.replace("RIG_", "HERO_"), bm, mat, True, e)
        o.scale = (1.0, 0.6, 1.16)
        out.append(o)
        e.scale = (1, 1, 0.0)
    return out
