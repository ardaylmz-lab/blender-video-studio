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


def grok(name, loc):
    """Grok as its app icon, per Arda: a closed, thick, glossy black rounded square; on its face the white Grok mark
    (an open ring with hooked, tapering ends and a sharp diagonal slash); in the ring's centre a sphere holding one eye.
    Little black feet and arms like the others."""
    r, body = _rig(name, loc)
    black = T.plastic("MAT_grok_black", "#0B0B0D", rough=0.16, coat=1.0)
    white = T.plastic("MAT_grok_white", "#F4F4F2", rough=0.25, coat=0.6)
    glass = principled("MAT_grok_glass", "#16171B", 0.08, coat=1.0, coat_rough=0.02)
    glow = principled("MAT_grok_glow", "#FFFFFF", 0.3, emission="#FFFFFF", emission_strength=5.0)
    S, Dp = 0.084, 0.036
    zc = 0.004 + S / 2
    _rounded_box(f"HERO_{name}_tile", (S, Dp, S), 0.022, black, body, (0, 0, zc))
    face = core.empty(f"RIG_{name}_face", (0, -Dp / 2 - 0.0008, zc), parent=body)
    R = 0.0215
    _tapered_arc(f"HERO_{name}_ringA", R, 0.0038, 58, 212, white, face, (0, 0, 0), taper0=0.9, taper1=0.0)      # upper-left half, opening at the top right
    _tapered_arc(f"HERO_{name}_ringB", R, 0.0038, 232, 392, white, face, (0, 0, 0), taper0=0.0, taper1=0.9)     # lower-right half
    bm = bmesh.new()                                                     # the slash: a long blade, sharp at both ends, lower left to upper right
    pts = [(-0.040, 0.0), (-0.004, -0.0042), (0.040, 0.0), (-0.004, 0.0042)]
    vs = [[bm.verts.new((x, y, z)) for x, z in pts] for y in (-0.0012, 0.0012)]
    bm.faces.new(vs[0][::-1]); bm.faces.new(vs[1])
    for k in range(4):
        bm.faces.new((vs[0][k], vs[0][(k + 1) % 4], vs[1][(k + 1) % 4], vs[1][k]))
    slash = core._finish(f"HERO_{name}_slash", bm, white, False, face, (0.002, -0.0010, 0.002))
    slash.rotation_euler.y = math.radians(-45)
    eye = core.empty(f"RIG_{name}_eye", (0, -0.006, 0), parent=face)      # the sphere in the middle, one eye inside it
    T.sphere(f"HERO_{name}_orb", 0.0135, (0, 0, 0), glass, eye, scale=(1, 0.85, 1), segs=40)
    pupil = core.empty(f"RIG_{name}_pupil", (0, -0.0113, 0.0008), parent=eye)
    T.sphere(f"HERO_{name}_iris", 0.0045, (0, 0, 0), glow, pupil, scale=(0.8, 0.3, 1.4), segs=24)
    for sx, s_ in ((-1, "L"), (1, "R")):
        T.capsule(f"HERO_{name}_foot_{s_}", 0.0075, 0.010, (sx * 0.020, -0.004, 0.0075), black, r, rot=(math.pi / 2, 0, 0))
        sh = core.empty(f"RIG_{name}_arm_{s_}", (sx * (S / 2 - 0.002), 0, zc - 0.006), parent=body)
        T.capsule(f"HERO_{name}_arm_{s_}", 0.0048, 0.014, (sx * 0.009, 0, -0.006), black, sh, rot=(0, sx * math.radians(55), 0))
    r["kind"], r["body"], r["eyes"], r["pupil"] = "grok", body.name, [eye.name], pupil.name
    return r
