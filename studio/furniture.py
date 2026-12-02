"""Office furniture at real scale, built from simple volumes. Each returns a root empty; origin on the floor at the
footprint centre unless noted. Front faces -Y before rot_z."""
import math
import bmesh
from . import core
from .materials import principled, image_flat

_M = {}


def mat(key, *a, **k):
    if key not in _M:
        _M[key] = principled("MAT_" + key, *a, **k)
    return _M[key]


def _root(name, loc, rot_z):
    r = core.empty(name, loc)
    r.rotation_euler.z = rot_z
    return r


def sit_stand_desk(name, loc, rot_z=0.0, size=(1.5, 0.75), top_z=0.74):
    r = _root(f"PRP_{name}", loc, rot_z)
    top = mat("desk_top", "#F4F2ED", 0.32, coat=0.35, coat_rough=0.12, rough_var=0.06, var_scale=25)
    leg = mat("desk_leg", "#101011", 0.5, metallic=0.6, rough_var=0.08)
    T = 0.026
    core.box(f"PRP_{name}_top", (size[0], size[1], T), (0, 0, top_z - T / 2), top, bevel=0.003, parent=r)
    for sx in (-1, 1):
        x = sx * (size[0] / 2 - 0.16)
        core.box(f"PRP_{name}_col", (0.08, 0.05, top_z - T - 0.03), (x, 0, 0.03 + (top_z - T - 0.03) / 2), leg, bevel=0.004, parent=r)
        core.box(f"PRP_{name}_foot", (0.075, size[1] - 0.06, 0.03), (x, 0, 0.015), leg, bevel=0.006, parent=r)
    core.box(f"PRP_{name}_beam", (size[0] - 0.32, 0.06, 0.04), (0, 0, top_z - T - 0.02), leg, bevel=0.003, parent=r)
    r["surface_z"] = top_z
    return r


def task_chair(name, loc, rot_z=0.0):
    """Black mesh office chair with headrest, five-star base."""
    r = _root(f"PRP_{name}", loc, rot_z)
    blk = mat("chair_black", "#151617", 0.6, rough_var=0.1, var_scale=200)
    core.cylinder(f"PRP_{name}_post", 0.03, 0.34, (0, 0, 0.12), blk, origin_bottom=True, parent=r)
    for k in range(5):
        a = 2 * math.pi * k / 5
        arm = core.box(f"PRP_{name}_star", (0.30, 0.04, 0.03), (0.15 * math.cos(a), 0.15 * math.sin(a), 0.075), blk, bevel=0.006, parent=r)
        arm.rotation_euler.z = a
        core.cylinder(f"PRP_{name}_wheel", 0.028, 0.04, (0.29 * math.cos(a), 0.29 * math.sin(a), 0.028), blk, parent=r).rotation_euler.x = math.pi / 2
    core.box(f"PRP_{name}_seat", (0.50, 0.48, 0.07), (0, 0, 0.48), blk, bevel=0.02, parent=r)
    back = core.box(f"PRP_{name}_back", (0.47, 0.05, 0.58), (0, 0.24, 0.84), blk, bevel=0.02, parent=r)
    back.rotation_euler.x = math.radians(-8)
    core.box(f"PRP_{name}_head", (0.28, 0.05, 0.16), (0, 0.29, 1.24), blk, bevel=0.02, parent=r)
    for sx in (-1, 1):
        core.box(f"PRP_{name}_arm", (0.05, 0.26, 0.03), (sx * 0.29, 0.02, 0.68), blk, bevel=0.008, parent=r)
        core.box(f"PRP_{name}_armpost", (0.03, 0.03, 0.2), (sx * 0.29, 0.06, 0.58), blk, parent=r)
    return r


def monitor(name, loc, rot_z=0.0, width=0.62, color="#1A1B1D", screen="#0B0C0E", glow=0.0):
    r = _root(f"PRP_{name}", loc, rot_z)
    body = mat("mon_" + color, color, 0.4, rough_var=0.05)
    h = width * 0.58
    core.box(f"PRP_{name}_panel", (width, 0.025, h), (0, 0, 0.13 + h / 2), body, bevel=0.004, parent=r)
    core.box(f"PRP_{name}_screen", (width - 0.02, 0.002, h - 0.02), (0, -0.0135, 0.13 + h / 2),
             principled(f"MAT_{name}_scr", screen, 0.12, coat=1.0, emission=screen, emission_strength=glow), parent=r)
    core.box(f"PRP_{name}_neck", (0.05, 0.03, 0.14), (0, 0.02, 0.07), body, parent=r)
    core.box(f"PRP_{name}_base", (0.22, 0.16, 0.012), (0, 0.02, 0.006), body, bevel=0.004, parent=r)
    return r


def armchair(name, loc, rot_z=0.0, leather="#1B1C1F"):
    """Mid-century lounge armchair: tufted leather cushions on a mahogany frame."""
    r = _root(f"PRP_{name}", loc, rot_z)
    wood = mat("mahogany", "#5A2A20", 0.35, coat=0.4, rough_var=0.08)
    lea = mat("leather_" + leather, leather, 0.38, rough_var=0.12, var_scale=90, coat=0.15)
    for sx in (-1, 1):
        for sy in (-1, 1):
            core.box(f"PRP_{name}_leg", (0.045, 0.045, 0.42 if sy < 0 else 0.62), (sx * 0.31, sy * 0.30, (0.42 if sy < 0 else 0.62) / 2), wood, bevel=0.006, parent=r)
        core.box(f"PRP_{name}_arm", (0.06, 0.66, 0.035), (sx * 0.31, 0, 0.56), wood, bevel=0.01, parent=r)
        core.box(f"PRP_{name}_rail", (0.03, 0.62, 0.05), (sx * 0.31, 0, 0.26), wood, bevel=0.005, parent=r)
    core.box(f"PRP_{name}_seat", (0.56, 0.58, 0.13), (0, -0.01, 0.37), lea, bevel=0.03, segments=4, parent=r)
    b = core.box(f"PRP_{name}_back", (0.56, 0.13, 0.52), (0, 0.27, 0.68), lea, bevel=0.03, segments=4, parent=r)
    b.rotation_euler.x = math.radians(-12)
    return r


def sling_chair(name, loc, rot_z=0.0):
    """Low wooden safari chair with a dark leather sling."""
    r = _root(f"PRP_{name}", loc, rot_z)
    wood = mat("teak", "#8A5A32", 0.45, rough_var=0.1)
    lea = mat("leather_sling", "#1E2026", 0.5, rough_var=0.12, var_scale=60)
    for sx in (-1, 1):
        core.box(f"PRP_{name}_side", (0.05, 0.78, 0.07), (sx * 0.34, 0, 0.22), wood, bevel=0.01, parent=r)
        core.box(f"PRP_{name}_arm", (0.07, 0.70, 0.035), (sx * 0.34, 0.02, 0.52), wood, bevel=0.012, parent=r)
        for sy in (-1, 1):
            core.box(f"PRP_{name}_leg", (0.055, 0.055, 0.52 if sy < 0 else 0.80), (sx * 0.34, sy * 0.33, (0.52 if sy < 0 else 0.80) / 2), wood, bevel=0.01, parent=r)
    s = core.box(f"PRP_{name}_seat", (0.60, 0.62, 0.02), (0, -0.03, 0.30), lea, bevel=0.006, parent=r)
    s.rotation_euler.x = math.radians(8)
    b = core.box(f"PRP_{name}_back", (0.60, 0.02, 0.50), (0, 0.30, 0.56), lea, bevel=0.006, parent=r)
    b.rotation_euler.x = math.radians(-18)
    return r


def round_table(name, loc, radius=0.6, height=0.74, top="#F6F5F2", wire=True):
    r = _root(f"PRP_{name}", loc, 0)
    core.cylinder(f"PRP_{name}_top", radius, 0.03, (0, 0, height - 0.015), mat("table_" + top, top, 0.2, coat=0.6), bevel=0.006, segments=72, parent=r)
    base = mat("wire_white", "#F0F0EE", 0.4, metallic=0.2)
    if wire:
        for k in range(16):
            a = 2 * math.pi * k / 16
            rod = core.cylinder(f"PRP_{name}_rod", 0.004, height - 0.03, (0.26 * math.cos(a), 0.26 * math.sin(a), 0), base, origin_bottom=True, segments=8, parent=r)
            rod.rotation_euler = (math.radians(14) * math.sin(a), -math.radians(14) * math.cos(a), 0)
        core.cylinder(f"PRP_{name}_ring", 0.34, 0.008, (0, 0, 0.004), base, parent=r, segments=48)
    else:
        blk = mat("table_leg_black", "#151515", 0.4, metallic=0.8)
        for k in range(2):
            b = core.box(f"PRP_{name}_x", (radius * 1.5, 0.02, 0.02), (0, 0, 0.01), blk, parent=r)
            b.rotation_euler.z = k * math.pi / 2
            for s in (-1, 1):
                core.box(f"PRP_{name}_xleg", (0.02, 0.02, height - 0.03), (s * radius * 0.7 * (1 - k), s * radius * 0.7 * k, (height - 0.03) / 2), blk, parent=r)
    r["surface_z"] = height
    return r


def side_chair(name, loc, rot_z=0.0, color="#241F33"):
    """Upholstered shell chair on a thin black sled frame (meeting table)."""
    r = _root(f"PRP_{name}", loc, rot_z)
    fab = mat("fabric_" + color, color, 0.85, rough_var=0.05, sheen=0.4)
    blk = mat("sled_black", "#111111", 0.45, metallic=0.8)
    core.box(f"PRP_{name}_seat", (0.46, 0.46, 0.06), (0, 0, 0.45), fab, bevel=0.025, segments=4, parent=r)
    b = core.box(f"PRP_{name}_back", (0.44, 0.05, 0.42), (0, 0.21, 0.68), fab, bevel=0.025, segments=4, parent=r)
    b.rotation_euler.x = math.radians(-10)
    for sx in (-1, 1):
        core.box(f"PRP_{name}_sled", (0.012, 0.46, 0.012), (sx * 0.21, 0, 0.006), blk, parent=r)
        for sy in (-1, 1):
            core.box(f"PRP_{name}_leg", (0.012, 0.012, 0.42), (sx * 0.21, sy * 0.21, 0.21), blk, parent=r)
    return r


def wire_chair(name, loc, rot_z=0.0):
    """White spindle-back tub chair with a patterned cushion."""
    r = _root(f"PRP_{name}", loc, rot_z)
    w = mat("wire_white", "#F0F0EE", 0.4, metallic=0.2)
    core.cylinder(f"PRP_{name}_seat", 0.27, 0.03, (0, 0, 0.42), w, bevel=0.008, parent=r)
    for k in range(13):
        a = math.pi * (0.0 + k / 12)
        core.cylinder(f"PRP_{name}_sp", 0.006, 0.36, (0.27 * math.cos(a), 0.27 * math.sin(a), 0.43), w, origin_bottom=True, segments=8, parent=r)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        core.cylinder(f"PRP_{name}_leg", 0.012, 0.42, (0.2 * math.cos(a), 0.2 * math.sin(a), 0), w, origin_bottom=True, segments=10, parent=r)
    c = core.box(f"PRP_{name}_cushion", (0.36, 0.10, 0.26), (0, 0.16, 0.58), mat("cushion", "#B9623A", 0.9, sheen=0.4), bevel=0.04, segments=4, parent=r)
    c.rotation_euler.x = math.radians(-12)
    return r


def sofa(name, loc, rot_z=0.0, length=2.1, color="#8C9097"):
    r = _root(f"PRP_{name}", loc, rot_z)
    fab = mat("sofa_" + color, color, 0.9, rough_var=0.05, sheen=0.5)
    core.box(f"PRP_{name}_base", (length, 0.92, 0.30), (0, 0, 0.26), fab, bevel=0.03, segments=4, parent=r)
    core.box(f"PRP_{name}_back", (length, 0.22, 0.48), (0, 0.35, 0.56), fab, bevel=0.05, segments=5, parent=r)
    for sx in (-1, 1):
        core.box(f"PRP_{name}_arm", (0.2, 0.92, 0.36), (sx * (length / 2 - 0.1), 0, 0.50), fab, bevel=0.05, segments=5, parent=r)
    n = 3
    cw = (length - 0.44) / n
    for k in range(n):
        core.box(f"PRP_{name}_cush", (cw - 0.02, 0.62, 0.14), (-length / 2 + 0.22 + cw * (k + 0.5), -0.09, 0.47), fab, bevel=0.04, segments=5, parent=r)
    for sx in (-1, 1):
        for sy in (-1, 1):
            core.cylinder(f"PRP_{name}_leg", 0.02, 0.11, (sx * (length / 2 - 0.12), sy * 0.36, 0), mat("leg_wood", "#6B4A2E", 0.5), origin_bottom=True, parent=r)
    return r


def valid_booth(name, loc, rot_z=0.0):
    """White phone booth with the dark 'Valid.' header band and a rounded glass window (front faces -Y)."""
    r = _root(f"PRP_{name}", loc, rot_z)
    white = mat("booth_white", "#F3F1EA", 0.4, rough_var=0.05)
    W, D, Hh = 1.0, 1.0, 2.2
    core.box(f"PRP_{name}_body", (W, D, Hh), (0, 0, Hh / 2 + 0.03), white, bevel=0.01, parent=r)
    core.box(f"PRP_{name}_plinth", (W + 0.08, D + 0.08, 0.06), (0, 0, 0.03), white, bevel=0.01, parent=r)
    core.box(f"PRP_{name}_band", (W + 0.004, D + 0.004, 0.13), (0, 0, Hh - 0.06), mat("petrol", "#17323A", 0.5), parent=r)
    core.box(f"PRP_{name}_window", (0.52, 0.01, 1.05), (0, -D / 2 - 0.002, 1.35), mat("glass_dark", "#0B0D10", 0.06, coat=1.0), bevel=0.004, parent=r)
    core.box(f"PRP_{name}_winframe", (0.62, 0.012, 1.15), (0, -D / 2 + 0.002, 1.35), white, bevel=0.03, segments=4, parent=r)
    return r


def phone_pod(name, loc, rot_z=0.0, size=(1.1, 1.1, 2.25)):
    """Dark charcoal acoustic pod with a glass door and oak pull handles (front faces -Y)."""
    r = _root(f"PRP_{name}", loc, rot_z)
    ch = mat("pod_charcoal", "#2A2F36", 0.75, rough_var=0.05, sheen=0.3)
    W, D, Hh = size
    core.box(f"PRP_{name}_body", (W, D, Hh), (0, 0, Hh / 2 + 0.04), ch, bevel=0.012, parent=r)
    core.box(f"PRP_{name}_door", (W * 0.72, 0.012, Hh - 0.3), (0, -D / 2 - 0.003, Hh / 2 + 0.04), mat("glass_smoke", "#15181C", 0.05, coat=1.0), bevel=0.003, parent=r)
    core.box(f"PRP_{name}_handle", (0.035, 0.03, 0.9), (W * 0.26, -D / 2 - 0.03, 1.15), mat("oak", "#C99A62", 0.5), bevel=0.008, parent=r)
    for sx in (-1, 1):
        core.cylinder(f"PRP_{name}_caster", 0.03, 0.04, (sx * (W / 2 - 0.1), 0, 0), mat("chair_black", "#151617", 0.6), origin_bottom=True, parent=r)
    return r


def wall_tv(name, loc, rot_z=0.0, width=1.45, tilt_deg=0.0):
    """Origin at the wall surface, centre of the screen. Faces -Y."""
    r = _root(f"PRP_{name}", loc, rot_z)
    h = width * 0.5625
    p = core.box(f"PRP_{name}_panel", (width, 0.04, h), (0, -0.05, 0), mat("tv_black", "#0C0C0D", 0.25, coat=0.6), bevel=0.004, parent=r)
    p.rotation_euler.x = math.radians(tilt_deg)
    core.box(f"PRP_{name}_mount", (0.3, 0.05, 0.3), (0, -0.02, 0), mat("chair_black", "#151617", 0.6), parent=r)
    return r


def whiteboard(name, loc, rot_z=0.0, size=(2.6, 1.2), glass=False):
    """Origin at wall surface, board centre. Faces -Y."""
    r = _root(f"PRP_{name}", loc, rot_z)
    if glass:
        core.box(f"PRP_{name}_glass", (size[0], 0.008, size[1]), (0, -0.03, 0), mat("glassboard", "#EEF2F0", 0.04, coat=1.0), bevel=0.002, parent=r)
        for sx in (-1, 1):
            for sz in (-1, 1):
                core.cylinder(f"PRP_{name}_standoff", 0.012, 0.03, (sx * (size[0] / 2 - 0.06), -0.015, sz * (size[1] / 2 - 0.06)), mat("steel", "#B9BCC0", 0.3, metallic=1.0), parent=r).rotation_euler.x = math.pi / 2
    else:
        core.box(f"PRP_{name}_board", (size[0], 0.02, size[1]), (0, -0.012, 0), mat("whiteboard", "#FBFBF9", 0.18, coat=0.5), bevel=0.002, parent=r)
        core.box(f"PRP_{name}_tray", (size[0], 0.06, 0.015), (0, -0.04, -size[1] / 2 - 0.008), mat("steel", "#B9BCC0", 0.3, metallic=1.0), parent=r)
    return r


def sideboard(name, loc, rot_z=0.0, size=(1.6, 0.42, 0.75)):
    r = _root(f"PRP_{name}", loc, rot_z)
    w = mat("cab_white", "#F2F1EC", 0.3, coat=0.3)
    core.box(f"PRP_{name}_body", size, (0, 0, size[2] / 2), w, bevel=0.004, parent=r)
    for k in range(-1, 2, 2):
        core.box(f"PRP_{name}_gap", (0.004, 0.002, size[2] - 0.06), (k * size[0] / 4 * 0 + 0, -size[1] / 2 - 0.001, size[2] / 2), mat("gap", "#B5B3AC", 0.6), parent=r)
    r["surface_z"] = size[2]
    return r


def shelf_cart(name, loc, rot_z=0.0, size=(0.8, 0.38, 0.8)):
    r = _root(f"PRP_{name}", loc, rot_z)
    blk = mat("sled_black", "#111111", 0.45, metallic=0.8)
    for z in (0.12, 0.45, size[2]):
        core.box(f"PRP_{name}_shelf", (size[0], size[1], 0.02), (0, 0, z), mat("shelf_wood", "#5B4634", 0.6), parent=r)
    for sx in (-1, 1):
        for sy in (-1, 1):
            core.box(f"PRP_{name}_post", (0.02, 0.02, size[2]), (sx * (size[0] / 2 - 0.01), sy * (size[1] / 2 - 0.01), size[2] / 2), blk, parent=r)
    return r


def floor_lamp(name, loc, on=True):
    r = _root(f"PRP_{name}", loc, 0)
    w = mat("lamp_white", "#F1EFE8", 0.5)
    for k in range(3):
        a = 2 * math.pi * k / 3
        leg = core.cylinder(f"PRP_{name}_leg", 0.008, 1.35, (0.22 * math.cos(a), 0.22 * math.sin(a), 0), w, origin_bottom=True, segments=10, parent=r)
        leg.rotation_euler = (math.radians(9.5) * math.sin(a), -math.radians(9.5) * math.cos(a), 0)
    core.cylinder(f"PRP_{name}_shade", 0.24, 0.30, (0, 0, 1.33), principled(f"MAT_{name}_shade", "#F7F3E8", 0.8, emission="#FFE9C8", emission_strength=1.2 if on else 0.0),
                  radius_top=0.22, origin_bottom=True, parent=r)
    return r


def fridge(name, loc, rot_z=0.0):
    r = _root(f"PRP_{name}", loc, rot_z)
    st = mat("stainless", "#B4B7BA", 0.32, metallic=1.0, rough_var=0.06, var_scale=8)
    core.box(f"PRP_{name}_body", (0.7, 0.7, 1.75), (0, 0, 0.875), st, bevel=0.008, parent=r)
    core.box(f"PRP_{name}_split", (0.702, 0.004, 0.006), (0, -0.351, 0.62), mat("gap", "#3A3A3A", 0.6), parent=r)
    for z in (0.4, 1.15):
        core.box(f"PRP_{name}_handle", (0.02, 0.03, 0.34), (-0.27, -0.37, z), st, bevel=0.005, parent=r)
    return r


def glass_door(name, loc, rot_z=0.0, width=0.92, height=2.1):
    """Origin on the floor at the wall surface, door centre. White frame, one large glass lite."""
    r = _root(f"PRP_{name}", loc, rot_z)
    w = mat("trim_white", "#F2EFE8", 0.5, rough_var=0.1, var_scale=30)
    core.box(f"PRP_{name}_leaf", (width, 0.045, height), (0, 0, height / 2), w, bevel=0.004, parent=r)
    core.box(f"PRP_{name}_lite", (width - 0.3, 0.05, height - 0.5), (0, 0, height / 2 + 0.08), mat("glass_door", "#C9D6DC", 0.03, coat=1.0, emission="#DCE9F0", emission_strength=0.6), parent=r)
    for sx in (-1, 1):
        core.box(f"PRP_{name}_jamb", (0.09, 0.14, height + 0.09), (sx * (width / 2 + 0.045), 0, (height + 0.09) / 2), w, bevel=0.004, parent=r)
    core.box(f"PRP_{name}_head", (width + 0.18, 0.14, 0.09), (0, 0, height + 0.045), w, bevel=0.004, parent=r)
    core.cylinder(f"PRP_{name}_knob", 0.012, 0.12, (width / 2 - 0.08, -0.05, 1.0), mat("steel", "#B9BCC0", 0.3, metallic=1.0), parent=r).rotation_euler.y = math.pi / 2
    return r


def solid_door(name, loc, rot_z=0.0, width=0.95, height=2.15):
    r = _root(f"PRP_{name}", loc, rot_z)
    w = mat("trim_white", "#F2EFE8", 0.5, rough_var=0.1, var_scale=30)
    core.box(f"PRP_{name}_leaf", (width, 0.045, height), (0, 0, height / 2), w, bevel=0.004, parent=r)
    for sx in (-1, 1):
        core.box(f"PRP_{name}_jamb", (0.1, 0.16, height + 0.1), (sx * (width / 2 + 0.05), 0, (height + 0.1) / 2), w, bevel=0.004, parent=r)
    core.box(f"PRP_{name}_head", (width + 0.2, 0.16, 0.1), (0, 0, height + 0.05), w, bevel=0.004, parent=r)
    core.cylinder(f"PRP_{name}_lever", 0.01, 0.13, (width / 2 - 0.12, -0.06, 1.0), mat("brass", "#B79A5A", 0.3, metallic=1.0), parent=r).rotation_euler.y = math.pi / 2
    core.box(f"PRP_{name}_exit", (0.32, 0.03, 0.2), (0, -0.03, height + 0.35), principled(f"MAT_{name}_exit", "#F4F4F0", 0.5, emission="#35E06A", emission_strength=1.5), bevel=0.004, parent=r)
    return r


def leaning_mirror(name, loc, rot_z=0.0, size=(0.7, 1.75)):
    r = _root(f"PRP_{name}", loc, rot_z)
    m = core.box(f"PRP_{name}_glass", (size[0], 0.02, size[1]), (0, 0.10, size[1] / 2), mat("mirror", "#E8ECEE", 0.02, metallic=1.0), bevel=0.003, parent=r)
    m.rotation_euler.x = math.radians(-7)
    return r


def pouf(name, loc):
    r = _root(f"PRP_{name}", loc, 0)
    core.cylinder(f"PRP_{name}_body", 0.30, 0.34, (0, 0, 0), mat("pouf_tan", "#A9703F", 0.55, rough_var=0.12, var_scale=40), radius_top=0.24, origin_bottom=True, bevel=0.08, parent=r)
    return r


def ladder(name, loc, rot_z=0.0, height=1.9):
    """Decorative wooden blanket ladder leaning on a wall (+Y side)."""
    r = _root(f"PRP_{name}", loc, rot_z)
    wood = mat("ladder_wood", "#C7A46B", 0.6, rough_var=0.1)
    lean = math.radians(-10)
    for sx in (-1, 1):
        p = core.box(f"PRP_{name}_rail", (0.035, 0.035, height), (sx * 0.2, 0.16, height / 2), wood, bevel=0.006, parent=r)
        p.rotation_euler.x = lean
    for k in range(5):
        z = 0.25 + k * 0.36
        core.cylinder(f"PRP_{name}_rung", 0.014, 0.4, (0, 0.33 - z * math.tan(-lean) , z), wood, segments=12, parent=r).rotation_euler.y = math.pi / 2
    return r


def bicycle(name, loc, rot_z=0.0):
    """Road bike reduced to two wheels and a diamond frame; reads correctly at distance and through blur."""
    r = _root(f"PRP_{name}", loc, rot_z)
    blk = mat("bike_black", "#121314", 0.35, coat=0.5)
    tyre = mat("tyre", "#0C0C0C", 0.8)
    wb, R = 1.0, 0.34
    for sx in (-1, 1):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=False, segments=48, radius1=R, radius2=R, depth=0.025)
        o = core._finish(f"PRP_{name}_wheel", bm, tyre, True, r, (sx * wb / 2, 0, R))
        o.rotation_euler.x = math.pi / 2
        s = o.modifiers.new("Solidify", "SOLIDIFY")
        s.thickness = 0.022
        core.cylinder(f"PRP_{name}_hub", 0.02, 0.06, (sx * wb / 2, 0, R), blk, parent=r).rotation_euler.x = math.pi / 2

    def tube(a, b, rad=0.016):
        from mathutils import Vector
        a, b = Vector(a), Vector(b)
        d = b - a
        t = core.cylinder(f"PRP_{name}_tube", rad, d.length, tuple((a + b) / 2), blk, segments=12, parent=r)
        t.rotation_euler = d.to_track_quat("Z", "Y").to_euler()

    bb, seat, head, rear, front = (-0.05, 0, 0.28), (-0.17, 0, 0.84), (0.33, 0, 0.84), (-wb / 2, 0, R), (wb / 2, 0, R)
    for a, b in ((bb, seat), (seat, head), (bb, head), (bb, rear), (seat, rear), (head, front)):
        tube(a, b)
    tube((-0.19, 0, 0.84), (-0.21, 0, 0.95), 0.012)
    core.box(f"PRP_{name}_saddle", (0.24, 0.10, 0.03), (-0.22, 0, 0.96), blk, bevel=0.012, parent=r)
    tube((0.33, 0, 0.84), (0.36, 0, 0.98), 0.012)
    core.cylinder(f"PRP_{name}_bar", 0.012, 0.42, (0.40, 0, 0.98), blk, parent=r).rotation_euler.x = math.pi / 2
    return r


def olive_tree(name, loc, height=1.7, seed=4):
    import random
    rnd = random.Random(seed)
    r = _root(f"PRP_{name}", loc, 0)
    core.cylinder(f"PRP_{name}_pot", 0.17, 0.32, (0, 0, 0), mat("pot_grey", "#B7B4AC", 0.8, rough_var=0.1), radius_top=0.21, origin_bottom=True, bevel=0.01, parent=r)
    core.cylinder(f"PRP_{name}_trunk", 0.018, height * 0.55, (0, 0, 0.3), mat("bark", "#5B4A3A", 0.9), origin_bottom=True, segments=10, parent=r)
    leaf = mat("olive_leaf", "#7C8A66", 0.6, rough_var=0.15, var_scale=20)
    bm = bmesh.new()
    for k in range(260):
        a, b = rnd.uniform(0, 2 * math.pi), rnd.uniform(0, 1)
        rad = 0.34 * math.sin(math.pi * (0.15 + 0.85 * b)) * rnd.uniform(0.5, 1.0)
        c = (rad * math.cos(a), rad * math.sin(a), 0.75 + b * (height - 0.75))
        g = bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1.0)
        import mathutils
        m = mathutils.Euler((rnd.uniform(0, 3), rnd.uniform(0, 3), rnd.uniform(0, 3))).to_matrix()
        for v in g["verts"]:
            v.co = mathutils.Vector(c) + m @ mathutils.Vector((v.co.x * 0.012, v.co.y * 0.045, 0))
    core._finish(f"PRP_{name}_leaves", bm, leaf, False, r)
    return r


def mic_stand(name, loc):
    r = _root(f"PRP_{name}", loc, 0)
    blk = mat("chair_black", "#151617", 0.6)
    core.cylinder(f"PRP_{name}_pole", 0.01, 1.1, (0, 0, 0.06), blk, origin_bottom=True, segments=10, parent=r)
    for k in range(3):
        a = 2 * math.pi * k / 3
        leg = core.box(f"PRP_{name}_leg", (0.3, 0.014, 0.014), (0.14 * math.cos(a), 0.14 * math.sin(a), 0.035), blk, parent=r)
        leg.rotation_euler = (0, math.radians(12), a)
    core.cylinder(f"PRP_{name}_mic", 0.022, 0.12, (0, 0, 1.2), mat("steel", "#B9BCC0", 0.3, metallic=1.0), parent=r)
    return r


def extinguisher(name, loc, rot_z=0.0):
    r = _root(f"PRP_{name}", loc, rot_z)
    core.cylinder(f"PRP_{name}_body", 0.065, 0.38, (0, -0.08, 0), mat("fire_red", "#C4201C", 0.3, coat=0.6), origin_bottom=True, bevel=0.02, parent=r)
    core.cylinder(f"PRP_{name}_valve", 0.02, 0.08, (0, -0.08, 0.38), mat("chair_black", "#151617", 0.6), origin_bottom=True, parent=r)
    return r
