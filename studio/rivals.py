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


def grok(name, loc):
    """Grok, after the reference: a chunky glossy black orb with a glowing smile, a thick slate crescent hooding it,
    a big flat blade out of its upper right, a cream 'x' sparkle, round black mitts and feet."""
    r, body = _rig(name, loc)
    black = T.plastic("MAT_grok_black", "#0E0E10", rough=0.22, coat=1.0)
    slate = principled("MAT_grok_slate", "#3F4B61", 0.34, coat=0.4, coat_rough=0.1)
    cream = T.plastic("MAT_grok_cream", "#EFE4D2", rough=0.35, coat=0.2)
    glow = principled("MAT_grok_glow", "#FFFFFF", 0.3, emission="#FFFFFF", emission_strength=6.0)
    zc = 0.038
    T.sphere(f"HERO_{name}_orb", 0.038, (0, 0, zc), black, body, scale=(1, 0.92, 0.98), segs=48)
    hood = _arc(f"HERO_{name}_hood", 0.041, 0.0105, 40, 215, slate, body, (0, 0.006, zc), taper=0.35)     # crescent over the top-left
    hood.rotation_euler.y = math.radians(-8)
    bm = bmesh.new()                                                     # the blade: a flat tapered wedge
    L_, W_, T_ = 0.075, 0.024, 0.007
    pts = [(0, -W_ / 2), (L_ * 0.82, -W_ / 2), (L_, W_ * 0.55), (0, W_ / 2)]
    vs = [[bm.verts.new((x, y, z)) for x, z in pts] for y in (-T_ / 2, T_ / 2)]
    bm.faces.new(vs[0][::-1]); bm.faces.new(vs[1])
    for k in range(4):
        bm.faces.new((vs[0][k], vs[0][(k + 1) % 4], vs[1][(k + 1) % 4], vs[1][k]))
    blade = core._finish(f"HERO_{name}_blade", bm, slate, False, body, (0.016, 0.010, zc + 0.012))
    blade.rotation_euler.y = math.radians(-42)
    core.add_bevel(blade, 0.0015, 2)
    x = core.empty(f"RIG_{name}_x", (-0.030, -0.020, zc + 0.026), parent=body)                       # the sparkle sticker
    for a in (45, -45):
        b = core.box(f"HERO_{name}_x", (0.016, 0.004, 0.0045), (0, 0, 0), cream, bevel=0.0019, segments=4, parent=x)
        b.rotation_euler.y = math.radians(a)
    x.rotation_euler.x = math.radians(-12)
    mouth = core.empty(f"RIG_{name}_mouth", (0.002, -0.0345, zc - 0.006), parent=body)              # glowing D-shaped smile
    bm = bmesh.new()
    rad_, n_ = 0.0125, 24
    ring = [bm.verts.new((rad_ * math.cos(math.pi + math.pi * k / n_), 0, rad_ * 0.85 * math.sin(math.pi + math.pi * k / n_))) for k in range(n_ + 1)]
    bm.faces.new(ring)
    sm = core._finish(f"HERO_{name}_smile", bm, glow, False, mouth)
    sm.rotation_euler.x = math.radians(-8)
    eyes = []
    for sx, s_ in ((-1, "L"), (1, "R")):                                  # small glowing eyes, squash to blink
        e = core.empty(f"RIG_{name}_eye_{s_}", (sx * 0.0115, -0.0352, zc + 0.012), parent=body)
        T.sphere(f"HERO_{name}_eye_{s_}", 0.0034, (0, 0, 0), glow, e, scale=(1, 0.3, 1.45), segs=16)
        eyes.append(e)
    for sx, s_ in ((-1, "L"), (1, "R")):                                  # mitts and feet
        T.sphere(f"HERO_{name}_mitt_{s_}", 0.0115, (sx * 0.043, -0.008, zc - 0.014), black, body, scale=(0.9, 0.9, 1.0))
        T.sphere(f"HERO_{name}_foot_{s_}", 0.0135, (sx * 0.018, -0.006, 0.0095), black, r, scale=(1.0, 1.2, 0.72))
    r["kind"], r["body"], r["eyes"], r["mouth"] = "grok", body.name, [e.name for e in eyes], mouth.name
    return r
