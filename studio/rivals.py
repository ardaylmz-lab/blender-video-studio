"""The other AI characters, built in the Claude Code mascot's toy language (block body, four legs, side nubs, flat features),
each told apart by its brand colour and its logo worked into the body. Same scale and pivot as `mascot.agent`.
"""
import math, os
import bpy
from . import core, mascot, logo_chars as LC
from .materials import principled

LOGOS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "projects", "claude-made", "art", "logos")
TOP = mascot.LEG + mascot.H
FRONT = -mascot.D / 2 - 0.0009


def _body(root):
    return bpy.data.objects[root["body"]]


def chatgpt(name, loc):
    """Cream-white block; the OpenAI knot stands on its head like a crest."""
    r = mascot.agent(name, loc, "plain", color="#EEEBE4")
    knot, _ = LC.logo_body(os.path.join(LOGOS, "openai.svg"), f"HERO_{name}_knot", 0.042, 0.010, principled("MAT_knot", "#141414", 0.3, coat=0.5), bevel=0.0012)
    knot.parent = _body(r); knot.location = (0, 0.004, TOP - 0.002)
    r["kind"] = "chatgpt"
    return r


def grok(name, loc):
    """Black block with white eyes, a hard slash across its face and angry brows."""
    r = mascot.agent(name, loc, "plain", color="#17171B")
    white = principled("MAT_grok_white", "#F2F2F2", 0.35, emission="#FFFFFF", emission_strength=0.15)
    for n in r["eyes"]:
        o = bpy.data.objects[n]; o.data.materials.clear(); o.data.materials.append(white)
    body = _body(r)
    s = core.box(f"HERO_{name}_slash", (0.0055, 0.004, 0.118), (0.002, FRONT - 0.002, mascot.LEG + mascot.H * 0.52), white, bevel=0.0016, parent=body)
    s.rotation_euler.y = math.radians(-48)
    for sx in (-1, 1):                                     # brows angled down toward the middle
        b = core.box(f"HERO_{name}_brow", (0.016, 0.003, 0.0035), (sx * 0.0175, FRONT - 0.0015, mascot.LEG + mascot.H * 0.86), white, bevel=0.001, parent=body)
        b.rotation_euler.y = math.radians(18) * sx
    r["kind"] = "grok"
    return r


def blender(name, loc):
    """Blender-blue block whose face is the Blender logo: one big orange ring eye with a blue pupil, three orange prongs."""
    r = mascot.agent(name, loc, "plain", color="#1B4470")
    for n in r["eyes"]:                                    # replace the two bar eyes with the logo eye
        bpy.data.objects[n].hide_render = True; bpy.data.objects[n].hide_viewport = True
    body = _body(r)
    org = principled("MAT_blender_orange", "#E06400", 0.35, coat=0.3)
    wht = principled("MAT_blender_white", "#F4F2EE", 0.4)
    blu = principled("MAT_blender_blue", "#163C66", 0.3, coat=0.6)
    zc = mascot.LEG + mascot.H * 0.55
    eye = core.empty(f"RIG_{name}_eye", (0.006, FRONT, zc), parent=body)
    for nm, rad_, m, dy in (("ring", 0.0205, org, 0.0), ("white", 0.0145, wht, -0.0012), ("pupil", 0.0085, blu, -0.0024)):
        c = core.cylinder(f"HERO_{name}_{nm}", rad_, 0.003, (0, dy, 0), m, segments=48, bevel=0.0008, parent=eye)
        c.rotation_euler.x = math.pi / 2
    for k, (ang, ln) in enumerate(((158, 0.030), (180, 0.036), (202, 0.026))):   # prongs out to the left, like the logo
        a = math.radians(ang)
        p = core.box(f"HERO_{name}_prong{k}", (ln, 0.0032, 0.0062), (0.006 + math.cos(a) * (0.019 + ln / 2), FRONT - 0.0006, zc + math.sin(a) * (0.019 + ln / 2)),
                     org, bevel=0.0024, segments=3, parent=body)
        p.rotation_euler.y = -a
    r["eyes"] = [eye.name]
    r["kind"] = "blender"
    return r
