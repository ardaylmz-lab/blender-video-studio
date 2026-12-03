"""Blocky orange desk mascot ("agent") in five types. Root origin on the ground between the legs; faces -Y.
Built from boxes like the printed toy: wide body, a nub on each side, four legs, flat black foam features on the front.
Each type keeps the same body so a group reads as one species with different jobs.
"""
import math
from . import core
from .materials import principled

W, H, D, LEG = 0.080, 0.052, 0.046, 0.021
TYPES = ("plain", "happy", "prof", "cool", "captain")


def _mats(color):
    return (principled(f"MAT_agent_{color}", color, 0.42, rough_var=0.06, var_scale=120),
            principled("MAT_agent_black", "#0B0B0C", 0.85),
            principled("MAT_agent_white", "#F2F0EA", 0.6),
            principled("MAT_agent_grey", "#3A3A3E", 0.8))


def agent(name, loc, kind="plain", color="#F0560E"):
    """-> root empty. Custom props: legs (4 names), eyes (names), mouth (name or ""), kind. Total height 0.073 m without hat."""
    assert kind in TYPES, kind
    org, blk, wht, gry = _mats(color)
    r = core.empty(f"RIG_{name}", loc)
    body = core.empty(f"RIG_{name}_body", (0, 0, 0), parent=r)          # squash and lean happen here, legs stay planted
    core.box(f"HERO_{name}_body", (W, D, H), (0, 0, LEG + H / 2), org, bevel=0.0035, segments=4, parent=body)
    for sx in (-1, 1):
        core.box(f"HERO_{name}_nub", (0.011, 0.024, 0.017), (sx * (W / 2 + 0.0045), 0, LEG + H * 0.40), org, bevel=0.002, parent=body)
    legs = []
    for i, x in enumerate((-0.031, -0.0145, 0.0145, 0.031)):
        legs.append(core.box(f"HERO_{name}_leg{i}", (0.0115, D * 0.74, LEG + 0.004), (x, 0, (LEG + 0.004) / 2), org, bevel=0.002, parent=r))
    F = -D / 2 - 0.0009          # front plane for features
    EZ = LEG + H * 0.60
    eyes, mouth = [], None

    def feat(n, size, x, z, m=blk, par=body, bev=0.0006, y=F):
        return core.box(f"HERO_{name}_{n}", size, (x, y, z), m, bevel=bev, segments=2, parent=par)

    if kind == "plain":
        for sx, s in ((-1, "L"), (1, "R")):
            eyes.append(feat(f"eye_{s}", (0.0068, 0.0016, 0.0175), sx * 0.0175, EZ))
    elif kind == "happy":
        for sx, s in ((-1, "L"), (1, "R")):
            e = core.empty(f"RIG_{name}_eye_{s}", (sx * 0.0185, F, EZ), parent=body)
            for sz in (-1, 1):
                b = core.box(f"HERO_{name}_eye_{s}{sz}", (0.0135, 0.0016, 0.0046), (0, 0, sz * 0.0034), blk, bevel=0.0006, segments=2, parent=e)
                b.rotation_euler.y = math.radians(27) * sz * sx
            eyes.append(e)
    else:
        lens = []
        if kind == "prof":
            for sx, s in ((-1, "L"), (1, "R")):
                e = core.empty(f"RIG_{name}_eye_{s}", (sx * 0.0185, F, EZ), parent=body)
                for nm, rad_, m, dy in (("rim", 0.0128, blk, 0.0), ("glass", 0.0088, wht, -0.0006), ("pupil", 0.0034, blk, -0.0011)):
                    c = core.cylinder(f"HERO_{name}_{nm}_{s}", rad_, 0.0018, (0, dy, 0), m, segments=40, parent=e)
                    c.rotation_euler.x = math.pi / 2
                eyes.append(e)
            feat("bridge", (0.012, 0.0016, 0.0036), 0, EZ + 0.001)
            for sx in (-1, 1):
                feat("temple", (0.014, 0.0016, 0.0036), sx * 0.037, EZ + 0.001)
            mouth = core.empty(f"RIG_{name}_mouth", (0, F, LEG + H * 0.22), parent=body)
            core.box(f"HERO_{name}_mouth_b", (0.036, 0.0016, 0.0145), (0, 0, 0), blk, bevel=0.0012, segments=2, parent=mouth)
            for k in range(5):
                core.box(f"HERO_{name}_tooth{k}", (0.0048, 0.0016, 0.0095), ((k - 2) * 0.0062, -0.0006, 0), wht, bevel=0.0004, segments=2, parent=mouth)
        else:
            for sx, s in ((-1, "L"), (1, "R")):
                e = core.empty(f"RIG_{name}_eye_{s}", (sx * 0.0185, F, EZ), parent=body)
                core.box(f"HERO_{name}_lens_{s}", (0.0235, 0.0016, 0.0125), (0, 0, -0.0012), blk, bevel=0.0026 if kind == "captain" else 0.0006, segments=3, parent=e)
                if kind == "cool":
                    for px, pz in ((-0.005, 0.0015), (0.0, -0.0015)):
                        core.box(f"HERO_{name}_pix_{s}", (0.003, 0.0016, 0.003), (px, -0.0006, pz), wht, parent=e)
                else:
                    core.box(f"HERO_{name}_pix_{s}", (0.0036, 0.0016, 0.0036), (-0.0045, -0.0006, 0.0012), wht, parent=e)
                eyes.append(e)
            feat("bar", (W + 0.006, 0.0016, 0.004), 0, EZ + 0.0036)
            mouth = core.empty(f"RIG_{name}_mouth", (0, F, LEG + H * 0.22), parent=body)
            if kind == "cool":
                core.box(f"HERO_{name}_mouth_b", (0.027, 0.0016, 0.0115), (0, 0, 0), blk, bevel=0.0035, segments=4, parent=mouth)
                core.box(f"HERO_{name}_mouth_w", (0.019, 0.0016, 0.0052), (0, -0.0006, -0.0022), wht, bevel=0.002, segments=3, parent=mouth)
            else:
                for sx in (-1, 1):
                    m = core.box(f"HERO_{name}_stache", (0.021, 0.0018, 0.0078), (sx * 0.0085, 0, 0), blk, bevel=0.0028, segments=3, parent=mouth)
                    m.rotation_euler.y = math.radians(24) * sx
    TOP = LEG + H
    if kind == "prof":       # mortarboard
        core.cylinder(f"HERO_{name}_cap", 0.021, 0.012, (0.004, 0.002, TOP), blk, segments=32, parent=body, origin_bottom=True)
        b = core.box(f"HERO_{name}_board", (0.066, 0.066, 0.0035), (0.004, 0.002, TOP + 0.0135), blk, bevel=0.0008, parent=body)
        b.rotation_euler = (math.radians(-6), math.radians(5), math.radians(12))
    elif kind == "cool":     # top hat
        core.cylinder(f"HERO_{name}_brim", 0.031, 0.003, (0, 0.002, TOP), gry, segments=40, bevel=0.0008, parent=body, origin_bottom=True)
        core.cylinder(f"HERO_{name}_band", 0.0212, 0.008, (0, 0.002, TOP + 0.003), wht, segments=40, parent=body, origin_bottom=True)
        core.cylinder(f"HERO_{name}_crown", 0.0205, 0.024, (0, 0.002, TOP + 0.011), gry, segments=40, bevel=0.0012, parent=body, origin_bottom=True)
    elif kind == "captain":  # sailor cap, worn at an angle
        h = core.empty(f"RIG_{name}_hat", (0.006, 0.002, TOP), parent=body)
        h.rotation_euler = (math.radians(-5), math.radians(-9), 0)
        core.cylinder(f"HERO_{name}_capband", 0.024, 0.008, (0, 0, 0), wht, segments=40, parent=h, origin_bottom=True)
        core.cylinder(f"HERO_{name}_captop", 0.033, 0.008, (0, 0, 0.008), gry, segments=40, bevel=0.0025, radius_top=0.035, parent=h, origin_bottom=True)
    r["legs"] = [o.name for o in legs]
    r["eyes"] = [o.name for o in eyes]
    r["mouth"] = mouth.name if mouth else ""
    r["body"] = body.name
    r["kind"] = kind
    return r
