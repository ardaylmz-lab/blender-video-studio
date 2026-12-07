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


def _arc(name, R, rr, a0, a1, mat, parent, loc, n=64, taper=0.0):
    """A thick round tube bent into an arc from angle a0 to a1 (degrees) in the XZ plane, capped, optionally tapering."""
    bm = bmesh.new()
    rings = []
    for i in range(n + 1):
        u = i / n
        a = math.radians(a0 + (a1 - a0) * u)
        r_ = rr * (1 - taper * u)
        cx, cz = R * math.cos(a), R * math.sin(a)
        rings.append([bm.verts.new((cx + r_ * math.cos(b) * math.cos(a), r_ * math.sin(b), cz + r_ * math.cos(b) * math.sin(a)))
                      for b in [2 * math.pi * k / 16 for k in range(16)]])
    for i in range(n):
        for k in range(16):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % 16], rings[i + 1][(k + 1) % 16], rings[i + 1][k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    return core._finish(name, bm, mat, True, parent, loc)


def _rounded_box(name, size, radius, mat, parent, loc, seg=8):
    o = core.box(name, size, loc, mat, bevel=radius, segments=seg, parent=parent)
    return o


def _tapered_arc(name, R, rr, a0, a1, mat, parent, loc, taper0=0.0, taper1=0.0, n=48):
    """A flattened white ribbon bent into an arc (XZ plane, facing -Y); its ends taper to points like the Grok mark."""
    bm = bmesh.new()
    rings = []
    for i in range(n + 1):
        u = i / n
        a = math.radians(a0 + (a1 - a0) * u)
        w = rr * (1 - taper0 * max(0.0, 1 - u / 0.35)) * (1 - taper1 * max(0.0, (u - 0.65) / 0.35))
        w = max(w, rr * 0.06)
        cx, cz = R * math.cos(a), R * math.sin(a)
        rings.append([bm.verts.new((cx + w * math.cos(b) * math.cos(a), 0.45 * rr * math.sin(b), cz + w * math.cos(b) * math.sin(a)))
                      for b in [2 * math.pi * k / 12 for k in range(12)]])
    for i in range(n):
        for k in range(12):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % 12], rings[i + 1][(k + 1) % 12], rings[i + 1][k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    return core._finish(name, bm, mat, True, parent, loc)


def _spike(name, p0, p1, r0, mat, parent):
    """A round cone from p0 (radius r0) to a sharp point at p1, in the XZ plane at y=0."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    o = core.cylinder(name, r0, d.length, tuple((p0 + p1) / 2), mat, segments=24, radius_top=0.0002, parent=parent)
    o.rotation_euler = Vector((0, 0, 1)).rotation_difference(d).to_euler()
    return o


def grok(name, loc):
    """Grok as its logo in 3D, per Arda: a glossy black sphere in the middle with a white eye inside it; around it only
    the logo's open ring; and the logo's two sharp points, one up to the right, one down to the left. Little arms and feet."""
    r, body = _rig(name, loc)
    black = T.plastic("MAT_grok_black", "#0B0B0D", rough=0.12, coat=1.0)
    ring_m = T.plastic("MAT_grok_ring", "#2B2E36", rough=0.22, coat=0.8)
    glow = principled("MAT_grok_glow", "#FFFFFF", 0.3, emission="#FFFFFF", emission_strength=5.0)
    zc = 0.036
    logo = core.empty(f"RIG_{name}_logo", (0, 0, zc), parent=body)
    eye = core.empty(f"RIG_{name}_eye", (0, 0, 0), parent=logo)
    T.sphere(f"HERO_{name}_orb", 0.024, (0, 0, 0), black, eye, segs=48)
    pupil = core.empty(f"RIG_{name}_pupil", (0, -0.0225, 0.001), parent=eye)
    T.sphere(f"HERO_{name}_iris", 0.0062, (0, 0, 0), glow, pupil, scale=(0.75, 0.3, 1.35), segs=24)
    R = 0.034
    _tapered_arc(f"HERO_{name}_ringA", R, 0.0052, 62, 205, ring_m, logo, (0, 0, 0), taper0=0.92, taper1=0.15)   # upper-left: opens at the top right
    _tapered_arc(f"HERO_{name}_ringB", R, 0.0052, 240, 382, ring_m, logo, (0, 0, 0), taper0=0.15, taper1=0.92)  # lower-right
    a = math.radians(205)                                                     # the tail: off the ring's lower-left end, down to a point
    _spike(f"HERO_{name}_down", (R * math.cos(a), 0, R * math.sin(a)), (-0.056, 0, -0.030), 0.0052, ring_m, logo)
    b = math.radians(45)                                                      # the slash: from beside the sphere up past the ring to a point
    _spike(f"HERO_{name}_up", (0.026 * math.cos(b) - 0.004, 0, 0.026 * math.sin(b) - 0.004), (0.060, 0, 0.060), 0.0050, ring_m, logo)
    for sx, s_ in ((-1, "L"), (1, "R")):
        T.capsule(f"HERO_{name}_foot_{s_}", 0.0078, 0.010, (sx * 0.013, -0.004, 0.0078), black, r, rot=(math.pi / 2, 0, 0))
        sh = core.empty(f"RIG_{name}_arm_{s_}", (sx * 0.036, -0.002, zc - 0.004), parent=body)
        T.capsule(f"HERO_{name}_arm_{s_}", 0.0045, 0.012, (sx * 0.008, -0.002, -0.005), black, sh, rot=(0, sx * math.radians(55), 0))
    r["kind"], r["body"], r["eyes"], r["pupil"] = "grok", body.name, [eye.name], pupil.name
    return r
