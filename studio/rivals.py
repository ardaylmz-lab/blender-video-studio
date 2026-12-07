"""The other AI characters: their real logo shapes turned into glossy toy characters with big cartoon eyes, little arms
and feet (the standard set by the "Made by Claude in Blender" reference). Claude itself is the Claude Code mascot
(`mascot.agent(..., "plain")`), not built here. Root origin on the ground between the feet; faces -Y.
"""
import math, os
import bmesh, bpy
from mathutils import Vector
from . import core, logo_chars as LC, toon as T
from .materials import principled

LOGOS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "projects", "claude-made", "art", "logos")


def islands(mesh):
    """-> [(centre Vector, size Vector, n_verts)] for each loose part of a mesh, largest first."""
    bm = bmesh.new(); bm.from_mesh(mesh); bm.verts.ensure_lookup_table()
    seen, out = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, part = [v], []
        seen.add(v.index)
        while stack:
            a = stack.pop(); part.append(a.co.copy())
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in seen:
                    seen.add(b.index); stack.append(b)
        lo = Vector((min(p.x for p in part), min(p.y for p in part), min(p.z for p in part)))
        hi = Vector((max(p.x for p in part), max(p.y for p in part), max(p.z for p in part)))
        out.append(((lo + hi) / 2, hi - lo, len(part)))
    bm.free()
    return sorted(out, key=lambda t: -t[1].x * t[1].z)


def _limbs(root, body, name, mat, half_w, z_arm, foot_gap=0.026, foot_r=0.0075):
    feet = [T.capsule(f"HERO_{name}_foot_{s}", foot_r, 0.008, (sx * foot_gap / 2, -0.004, foot_r), mat, root, rot=(math.pi / 2, 0, 0))
            for sx, s in ((-1, "L"), (1, "R"))]
    arms = []
    for sx, s in ((-1, "L"), (1, "R")):
        sh = core.empty(f"RIG_{name}_arm_{s}", (sx * half_w, 0, z_arm), parent=body)
        T.capsule(f"HERO_{name}_arm_{s}", 0.0045, 0.014, (sx * 0.009, 0, -0.006), mat, sh, rot=(0, sx * math.radians(55), 0))
        arms.append(sh)
    return feet, arms


def _rig(name, loc):
    r = core.empty(f"RIG_{name}", loc)
    body = core.empty(f"RIG_{name}_body", (0, 0, 0.011), parent=r)
    return r, body


def chatgpt(name, loc):
    """The OpenAI knot in glossy white, standing on two little feet, big eyes in the middle."""
    r, body = _rig(name, loc)
    white = T.plastic("MAT_openai_white", "#F3F2EE")
    knot, w = LC.logo_body(os.path.join(LOGOS, "openai.svg"), f"HERO_{name}_knot", 0.090, 0.030, white, bevel=0.0035)
    knot.parent = body
    eyes = [T.eye(f"{name}_eye_{s}", (sx * 0.0145, -0.020, 0.047), 0.0125, body) for sx, s in ((-1, "L"), (1, "R"))]
    _limbs(r, body, name, white, w / 2 - 0.004, 0.040)
    r["kind"], r["body"], r["eyes"] = "chatgpt", body.name, [e.name for e in eyes]
    return r


def blender(name, loc):
    """The Blender logo in orange; its eye is the logo's circle: a big glossy eyeball with a blue iris."""
    r, body = _rig(name, loc)
    org = T.plastic("MAT_blender_orange", "#E87D0D")
    logo, w = LC.logo_body(os.path.join(LOGOS, "blender.svg"), f"HERO_{name}_logo", 0.080, 0.028, org, bevel=0.003)
    logo.parent = body
    parts = islands(logo.data)
    dot = min(parts, key=lambda p: p[1].x * p[1].z)                     # the logo's inner dot: where the eye goes
    c = dot[0]
    eye = T.eye(f"{name}_eye", (c.x, -0.017, c.z), dot[1].x * 0.82, body, iris="#2C6FB7")
    logo.data.materials.append(T.plastic("MAT_blender_white", "#F4F2EE"))
    _limbs(r, body, name, org, w / 2 - 0.012, 0.030, foot_gap=0.03)
    r["kind"], r["body"], r["eyes"] = "blender", body.name, [eye.name]
    return r


def grok(name, loc):
    """Grok: a glossy black orb inside a broken ring, cut by a white blade; white angry eyes."""
    r, body = _rig(name, loc)
    black = T.plastic("MAT_grok_black", "#121214", rough=0.18, coat=1.0)
    ring_m = principled("MAT_grok_ring", "#2A2B30", 0.25, metallic=0.9)
    blade_m = T.plastic("MAT_grok_blade", "#F5F5F5", rough=0.15)
    zc = 0.045
    T.sphere(f"HERO_{name}_orb", 0.033, (0, 0, zc), black, body, scale=(1, 0.8, 1))
    bm = bmesh.new()                                                     # the broken ring, thick and bevelled
    R, rr, N = 0.044, 0.0055, 96
    gaps = ((0.08, 0.17), (0.58, 0.67))
    for i in range(N):
        u0, u1 = i / N, (i + 1) / N
        if any(a <= (u0 + u1) / 2 <= b for a, b in gaps):
            continue
        for u in (u0,):
            pass
        ring = []
        for u in (u0, u1):
            a = 2 * math.pi * u
            cx, cz = R * math.cos(a), R * math.sin(a)
            ring.append([bm.verts.new((cx + rr * math.cos(b) * math.cos(a), rr * math.sin(b), cz + rr * math.cos(b) * math.sin(a)))
                         for b in [2 * math.pi * k / 12 for k in range(12)]])
        for k in range(12):
            bm.faces.new((ring[0][k], ring[0][(k + 1) % 12], ring[1][(k + 1) % 12], ring[1][k]))
    ringo = core._finish(f"HERO_{name}_ring", bm, ring_m, True, body, (0, 0, zc))
    ringo.rotation_euler.y = math.radians(-20)
    blade = T.capsule(f"HERO_{name}_blade", 0.0042, 0.12, (0.012, -0.024, zc - 0.012), blade_m, body, rot=(0, math.radians(-45), 0))
    blade.scale = (1.0, 0.45, 1.0)
    eyes = [T.eye(f"{name}_eye_{s}", (sx * 0.0125, -0.026, zc + 0.006), 0.0095, body, angry=1.0) for sx, s in ((-1, "L"), (1, "R"))]
    for e in eyes:                                                       # angry: top lids half closed, slanted inward
        T.lid_meshes(e, 0.0095, black)
        top = bpy.data.objects[f"{e.name}_lidT"]            # the lid empty: scale z = how far the lid comes down
        top.scale = (1, 1, 1.0)
        top.location.z = 0.0042
        top.rotation_euler.y = math.radians(22) * (1 if "_L" in e.name else -1)
    _limbs(r, body, name, black, 0.04, 0.038)
    r["kind"], r["body"], r["eyes"] = "grok", body.name, [e.name for e in eyes]
    return r
