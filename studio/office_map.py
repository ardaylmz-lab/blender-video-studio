"""The Valid office as one reusable map.

Source: three phone videos (`references/office/`), dimensions estimated by eye, so positions are approximate (±0.5 m).
Coordinates in metres: origin at the inside south-west corner, X runs east along the window wall, Y runs north along
the long brick wall, Z up. Nobody is in the map. Every zone, desk and useful surface carries a tag (see TAGS and
`build()`), exported to `studio/data/valid_office_map.json` so a film script can say `OFFICE["DESK_A1"]`.
"""
import json, math, os
import bpy
from mathutils import Vector
from . import core, furniture as F, sets
from .materials import principled, pbr_texture

CEIL = 3.5
MAIN = (0.0, 10.0, 0.0, 11.5)      # x0, x1, y0, y1 of the main room
NOOK = (10.0, 14.0, 0.0, 4.2)      # entry lounge
WIN_SILL, WIN_H, WIN_W = 0.75, 2.3, 1.25
WINDOWS_X = (1.6, 2.95, 4.9, 6.25, 7.6, 10.3, 11.65, 13.0)   # window centres along the south wall
PI = math.pi
FACE = {"N": PI, "S": 0.0, "E": PI / 2, "W": -PI / 2}         # rot_z that makes a default (-Y facing) prop face this way

TAGS = {}


def tag(name, kind, pos, desc, size=None, surface_z=None, cams=None, facing=None):
    """Register a named place. kind: zone | desk | surface | wall | prop. cams: [(position, look_at, lens_mm)]."""
    TAGS[name] = {"kind": kind, "pos": [round(v, 3) for v in pos], "desc": desc}
    if size:
        TAGS[name]["size"] = list(size)
    if surface_z is not None:
        TAGS[name]["surface_z"] = surface_z
    if facing:
        TAGS[name]["facing"] = facing
    if cams:
        TAGS[name]["cams"] = [{"pos": list(p), "look": list(l), "lens": f} for p, l, f in cams]
    e = core.empty("TAG_" + name, pos)
    e["kind"], e["desc"] = kind, desc
    return e


def _window(root, cx, white, brace=True):
    """Tall sash window in the south wall (wall inner face at y = 0)."""
    fy = -0.12
    for sx in (-1, 1):
        core.box("ENV_win_jamb", (0.07, 0.1, WIN_H), (cx + sx * (WIN_W / 2 - 0.035), fy, WIN_SILL + WIN_H / 2), white, bevel=0.004, parent=root)
    for z, th in ((WIN_SILL + 0.035, 0.07), (WIN_SILL + WIN_H - 0.035, 0.07), (WIN_SILL + WIN_H * 0.5, 0.055)):
        core.box("ENV_win_rail", (WIN_W, 0.1, th), (cx, fy, z), white, bevel=0.004, parent=root)
    core.box("ENV_win_stool", (WIN_W + 0.1, 0.16, 0.035), (cx, 0.03, WIN_SILL + 0.0175), white, bevel=0.005, parent=root)
    core.box("ENV_win_shade", (WIN_W - 0.14, 0.012, 0.30), (cx, fy + 0.04, WIN_SILL + WIN_H - 0.07 - 0.15),
             F.mat("shade", "#EDE8DC", 0.9), parent=root)


def build(art=None, ceiling=True, lights_on=True):
    """Build the whole office. art: {frame tag: image path} to fill the wall frames. Returns TAGS."""
    TAGS.clear()
    F._M.clear()        # cached materials die with reset_scene(); never reuse them across builds
    # default artwork = the prints that hang in the real office, cropped from Arda's own videos
    real = {"FRAME_LOUNGE": "lucky.png", "FRAME_PAIR_L": "redbull.png", "FRAME_PAIR_R": "rolls.png", "FRAME_TWA": "twa.png"}
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "office_art")
    art = {**{k: os.path.join(here, v) for k, v in real.items()}, **(art or {})}
    root = core.empty("ENV_valid_office")
    brick = pbr_texture("MAT_brick_white", "painted_brick", size_m=1.8, saturation=0.0, value=2.2, tint="#FFF8EE",
                        normal_strength=1.1, rough_mul=1.1, wash=0.55, wash_color="#F4EFE6")
    floor = pbr_texture("MAT_floor_planks", "laminate_floor_02", size_m=1.7, value=1.9, saturation=0.8, rough_mul=0.75, coat=0.15)
    white = principled("MAT_trim_white", "#F2EFE8", 0.5, rough_var=0.1, var_scale=30)
    plaster = principled("MAT_plaster_white", "#F1EFE9", 0.75, rough_var=0.06, var_scale=12)
    sage = principled("MAT_plaster_sage", "#C3C8BB", 0.75, rough_var=0.06, var_scale=12)
    x0, x1, y0, y1 = MAIN
    nx0, nx1, ny0, ny1 = NOOK
    T = 0.3

    # ---- floor, ceiling
    core.box("ENV_floor_main", (x1 - x0, y1 - y0, 0.06), ((x0 + x1) / 2, (y0 + y1) / 2, -0.03), floor, parent=root)
    core.box("ENV_floor_nook", (nx1 - nx0, ny1 - ny0, 0.06), ((nx0 + nx1) / 2, (ny0 + ny1) / 2, -0.03), floor, parent=root)
    if ceiling:
        core.box("ENV_ceiling_main", (x1 - x0, y1 - y0, 0.06), ((x0 + x1) / 2, (y0 + y1) / 2, CEIL + 0.03), white, parent=root)
        core.box("ENV_ceiling_nook", (nx1 - nx0, ny1 - ny0, 0.06), ((nx0 + nx1) / 2, (ny0 + ny1) / 2, CEIL + 0.03), white, parent=root)

    # ---- south window wall (y = 0), x 0..14
    edges = [0.0] + [e for c in WINDOWS_X for e in (c - WIN_W / 2, c + WIN_W / 2)] + [nx1]
    for a, b in zip(edges[0::2], edges[1::2]):
        if b - a > 0.01:
            core.box("ENV_wall_S_pier", (b - a, T, CEIL), ((a + b) / 2, -T / 2, CEIL / 2), brick, parent=root)
    for c in WINDOWS_X:
        core.box("ENV_wall_S_sill", (WIN_W, T, WIN_SILL), (c, -T / 2, WIN_SILL / 2), brick, parent=root)
        hh = CEIL - WIN_SILL - WIN_H
        core.box("ENV_wall_S_head", (WIN_W, T, hh), (c, -T / 2, WIN_SILL + WIN_H + hh / 2), brick, parent=root)
        _window(root, c, white)
    brace = core.box("ENV_fire_escape_brace", (14.0, 0.14, 0.22), (7.0, -1.3, 2.0), F.mat("brace", "#B9B4AA", 0.6), parent=root)
    brace.rotation_euler.y = math.radians(-24)
    core.cylinder("ENV_pipe", 0.05, CEIL, (8.75, 0.07, 0), white, origin_bottom=True, parent=root)

    # ---- west brick wall (x = 0), north plaster wall (y = 11.5) with kitchen opening and glass door
    core.box("ENV_wall_W", (T, y1 - y0, CEIL), (-T / 2, (y0 + y1) / 2, CEIL / 2), brick, parent=root)
    core.box("ENV_wall_W_pier", (0.35, 0.5, CEIL), (0.175, 4.85, CEIL / 2), brick, parent=root)
    KX0, KX1, DX = 2.6, 3.6, 7.75
    for a, b in ((x0, KX0), (KX1, DX - 0.55), (DX + 0.55, x1)):
        core.box("ENV_wall_N", (b - a, T, CEIL), ((a + b) / 2, y1 + T / 2, CEIL / 2), plaster, parent=root)
    core.box("ENV_wall_N_head_k", (KX1 - KX0, T, CEIL - 2.2), ((KX0 + KX1) / 2, y1 + T / 2, 2.2 + (CEIL - 2.2) / 2), plaster, parent=root)
    core.box("ENV_wall_N_head_d", (1.1, T, CEIL - 2.19), (DX, y1 + T / 2, 2.19 + (CEIL - 2.19) / 2), plaster, parent=root)
    F.glass_door("door_glass", (DX, y1 + 0.05, 0), FACE["S"])
    # kitchen alcove behind the opening
    core.box("ENV_kitchen_floor", (2.4, 1.9, 0.06), (3.1, y1 + T + 0.95, -0.03), floor, parent=root)
    core.box("ENV_kitchen_back", (2.4, 0.1, CEIL), (3.1, y1 + T + 1.9, CEIL / 2), plaster, parent=root)
    for sx in (-1, 1):
        core.box("ENV_kitchen_side", (0.1, 1.9, CEIL), (3.1 + sx * 1.2, y1 + T + 0.95, CEIL / 2), plaster, parent=root)
    core.box("ENV_kitchen_counter", (1.0, 0.6, 0.9), (3.75, y1 + T + 1.5, 0.45), F.mat("cab_white", "#F2F1EC", 0.3, coat=0.3), bevel=0.005, parent=root)
    F.fridge("fridge", (2.75, y1 + T + 1.45, 0), FACE["S"])

    # ---- east side: sage TV wall (x = 10, y 4.2..11.5), nook walls
    core.box("ENV_wall_E_sage", (T, y1 - ny1, CEIL), (x1 + T / 2, (ny1 + y1) / 2, CEIL / 2), sage, parent=root)
    DOORX = 12.8
    for a, b in ((nx0, DOORX - 0.6), (DOORX + 0.6, nx1)):
        core.box("ENV_wall_nook_N", (b - a, T, CEIL), ((a + b) / 2, ny1 + T / 2, CEIL / 2), plaster, parent=root)
    core.box("ENV_wall_nook_N_head", (1.2, T, CEIL - 2.25), (DOORX, ny1 + T / 2, 2.25 + (CEIL - 2.25) / 2), plaster, parent=root)
    F.solid_door("door_entry", (DOORX, ny1 + 0.05, 0), FACE["S"])
    core.box("ENV_wall_nook_E", (T, ny1 - ny0, CEIL), (nx1 + T / 2, (ny0 + ny1) / 2, CEIL / 2), brick, parent=root)

    # ---- structure: columns, beams, track lights
    COLS = ((5.2, 3.9), (5.2, 8.2))
    for k, (cx, cy) in enumerate(COLS):
        core.box(f"ENV_column_{k + 1}", (0.4, 0.4, CEIL), (cx, cy, CEIL / 2), white, bevel=0.006, parent=root)
        core.box(f"ENV_column_{k + 1}_base", (0.46, 0.46, 0.12), (cx, cy, 0.06), white, bevel=0.006, parent=root)
    F.extinguisher("extinguisher", (4.98, 3.9, 0.85), FACE["W"])
    if ceiling:   # beams and track lights hang from the ceiling: left out of the floor-plan build
        core.box("ENV_beam_NS", (0.42, y1 - y0, 0.38), (5.2, (y0 + y1) / 2, CEIL - 0.19), white, bevel=0.006, parent=root)
        core.box("ENV_beam_EW", (5.2, 0.5, 0.42), (2.6, 4.85, CEIL - 0.21), white, bevel=0.006, parent=root)
        rail = F.mat("track", "#F0EEE8", 0.5)
        bulb = principled("MAT_bulb", "#FFE9C8", 0.3, emission="#FFE2B8", emission_strength=22 if lights_on else 0)
        for tx, ya, yb in ((2.6, 1.0, 10.8), (7.6, 4.8, 10.8), (12.0, 0.8, 3.6)):
            core.box("ENV_track", (0.035, yb - ya, 0.03), (tx, (ya + yb) / 2, CEIL - 0.015), rail, parent=root)
            n = max(2, int((yb - ya) / 1.6))
            for i in range(n):
                y = ya + (yb - ya) * (i + 0.5) / n
                core.cylinder("ENV_track_head", 0.04, 0.11, (tx, y, CEIL - 0.09), rail, parent=root, bevel=0.004)
                core.cylinder("ENV_track_bulb", 0.03, 0.004, (tx, y, CEIL - 0.147), bulb, parent=root)

    # ---- wall art (frames are placed exactly; the artwork inside is supplied by the caller)
    def frame(name, loc, facing, size=(0.50, 0.64)):
        img = art.get(name)
        if img and os.path.exists(img):
            f = sets.framed_art(name, loc, img, size=size)
        else:
            f = sets.framed_art(name, loc, None, size=size)
        f.rotation_euler.z = FACE[facing]
        tag(name, "wall", loc, f"Framed print on the wall, faces {facing}", size=size, facing=facing)

    frame("FRAME_LOUNGE", (9.25, 0.0, 1.75), "N")
    frame("FRAME_DOTS", (3.9, 0.0, 1.65), "N", size=(0.6, 0.6))
    frame("FRAME_PAIR_L", (0.0, 2.55, 1.75), "E")
    frame("FRAME_PAIR_R", (0.0, 3.3, 1.75), "E")
    frame("FRAME_TWA", (0.0, 5.9, 1.75), "E")

    # ---- ENTRY + LOUNGE (nook)
    F.valid_booth("booth_valid", (12.9, 1.15, 0), FACE["N"])
    F.sling_chair("sling_chair", (11.7, 1.0, 0), FACE["N"] + 0.25)
    F.round_table("coffee_table", (10.9, 2.0, 0), radius=0.45, height=0.42, top="#EFEDE8", wire=False)
    F.wire_chair("wire_chair", (10.15, 1.0, 0), FACE["N"] - 0.3)
    F.bicycle("bicycle", (8.05, 0.42, 0), 0.0)
    tag("ENTRY", "zone", (12.8, 3.4, 0), "Entry door (room 510), opens onto the Valid booth and the lounge windows",
        cams=[((12.75, 3.95, 1.55), (12.9, 1.0, 1.3), 20)])
    tag("BOOTH_VALID", "prop", (12.9, 1.15, 0), "White phone booth with the 'Valid.' header band", size=(1.0, 1.0, 2.2), facing="N")
    tag("LOUNGE", "zone", (10.9, 1.7, 0), "Sling chair, marble coffee table, white spindle chair, bicycle, by the windows",
        cams=[((9.6, 3.6, 1.3), (11.2, 1.2, 0.7), 28), ((12.2, 2.9, 0.6), (10.9, 1.9, 0.45), 40)])
    tag("COFFEE_TABLE", "surface", (10.9, 2.0, 0.42), "Low round marble table top, 0.9 m across", surface_z=0.42, size=(0.9, 0.9))

    # ---- MEETING (round table by the windows)
    F.round_table("meeting_table", (6.3, 2.3, 0), radius=0.65, height=0.74)
    for k in range(5):
        a = 2 * PI * k / 5 + 0.4
        # a chair's front is -Y: rotating by (a - 90 deg) points it at the table centre
        F.side_chair(f"meeting_chair_{k + 1}", (6.3 + 1.0 * math.cos(a), 2.3 + 1.0 * math.sin(a), 0), a - PI / 2)
    tag("MEETING", "zone", (6.3, 2.3, 0), "Round white meeting table with five dark chairs, next to the windows",
        cams=[((8.3, 4.2, 1.4), (6.3, 2.2, 0.8), 30), ((6.9, 3.3, 0.86), (6.3, 2.3, 0.78), 50)])
    tag("MEETING_TABLE", "surface", (6.3, 2.3, 0.74), "Round table top, 1.3 m across", surface_z=0.74, size=(1.3, 1.3))

    # ---- WINDOW DESK + ARMCHAIRS (south-west corner)
    F.olive_tree("olive_tree", (0.55, 0.75, 0))
    F.sit_stand_desk("desk_window", (2.3, 1.1, 0), 0.0)
    F.task_chair("chair_window", (2.3, 1.85, 0), FACE["S"])
    for dx in (-0.33, 0.33):
        F.monitor(f"imac_window_{'L' if dx < 0 else 'R'}", (2.3 + dx, 0.92, 0.74), FACE["N"], width=0.6, color="#C9CCD0")
    tag("WINDOW_DESK", "zone", (2.3, 1.3, 0), "Single desk under the windows in the south-west corner, two silver displays",
        cams=[((3.6, 2.9, 1.2), (2.2, 1.0, 0.85), 35)])
    tag("DESK_WINDOW", "desk", (2.3, 1.1, 0.74), "Desk top 1.5 x 0.75 m, user sits on the north side facing the window",
        surface_z=0.74, size=(1.5, 0.75), cams=[((2.9, 1.7, 0.80), (2.3, 1.1, 0.80), 50)])
    F.armchair("armchair_black", (0.6, 2.45, 0), FACE["E"], "#1B1C1F")
    F.armchair("armchair_blue", (0.6, 3.5, 0), FACE["E"], "#1F3550")
    F.mic_stand("mic_stand", (1.55, 3.0, 0))
    tag("ARMCHAIRS", "zone", (0.9, 3.0, 0), "Two tufted leather armchairs (black, navy) under the pair of frames, mic stand in front",
        cams=[((3.4, 3.0, 1.2), (0.3, 3.0, 1.0), 35), ((2.2, 2.2, 0.7), (0.6, 3.4, 0.6), 50)])

    # ---- GALLERY WALL (west brick wall, middle): TWA frame, glass whiteboard, TV
    F.whiteboard("glassboard", (0.0, 7.4, 1.45), FACE["E"], size=(1.9, 0.95), glass=True)
    F.wall_tv("tv_brick", (0.0, 9.1, 1.25), FACE["E"], width=1.1)
    tag("GALLERY_WALL", "zone", (0.6, 6.6, 0), "Open stretch of white brick: pier, single frame, glass whiteboard",
        cams=[((3.8, 6.4, 1.5), (0.0, 6.6, 1.4), 30)])
    tag("GLASSBOARD", "wall", (0.0, 7.4, 1.45), "Frameless glass whiteboard on the brick wall", size=(1.9, 0.95), facing="E")

    # ---- DESKS_A (north-west team cluster): 2 x 2 desks facing each other
    for name, (dx, dy), side in (("A1", (1.6, 9.0), "N"), ("A2", (3.1, 9.0), "N"), ("A3", (1.6, 9.78), "S"), ("A4", (3.1, 9.78), "S")):
        F.sit_stand_desk(f"desk_{name}", (dx, dy, 0), 0.0)
        cy = dy - 0.75 if side == "N" else dy + 0.75
        F.task_chair(f"chair_{name}", (dx, cy, 0), FACE["N"] if side == "N" else FACE["S"])
        my = dy + 0.2 if side == "N" else dy - 0.2
        F.monitor(f"monitor_{name}", (dx, my, 0.74), FACE["S"] if side == "N" else FACE["N"], width=0.62)
        tag(f"DESK_{name}", "desk", (dx, dy, 0.74), f"Team desk {name}, 1.5 x 0.75 m, user faces {side}", surface_z=0.74, size=(1.5, 0.75),
            cams=[((dx + 0.5, cy + (-0.1 if side == "N" else 0.1), 0.80), (dx, dy, 0.80), 50)])
    tag("DESKS_A", "zone", (2.35, 9.4, 0), "Team cluster of four sit-stand desks with monitors in the north-west corner, TV on the brick wall behind",
        cams=[((4.6, 7.2, 1.5), (2.2, 9.5, 0.9), 28), ((4.3, 10.9, 1.3), (2.2, 9.2, 0.9), 30)])

    # ---- north wall: kitchen opening, big whiteboard, glass door, mirror corner
    F.whiteboard("whiteboard_main", (5.4, y1, 1.5), FACE["S"], size=(2.8, 1.25))
    tag("KITCHEN", "zone", (3.1, 11.2, 0), "Opening in the north wall to the kitchenette, fridge visible inside",
        cams=[((3.25, 11.05, 1.5), (3.0, 13.2, 1.15), 18)])
    tag("WHITEBOARD_MAIN", "wall", (5.4, y1, 1.5), "Large whiteboard on the north wall", size=(2.8, 1.25), facing="S")
    tag("GLASS_DOOR", "wall", (DX, y1, 1.05), "White door with a full glass lite in the north wall", size=(0.92, 2.1), facing="S")
    F.ladder("ladder", (8.3, y1 - 0.45, 0), 0.0)
    F.leaning_mirror("mirror", (8.95, y1 - 0.14, 0), 0.0)
    F.pouf("pouf", (8.65, 10.55, 0))
    tag("MIRROR_CORNER", "zone", (8.7, 10.8, 0), "Leaning mirror, wooden blanket ladder and tan leather pouf beside the glass door",
        cams=[((7.0, 8.0, 1.4), (8.7, 11.0, 0.9), 28)])

    # ---- DESKS_D (pair in front of the whiteboard) and DESKS_C (pair in the middle, facing the TV wall)
    for name, (dx, dy) in (("D1", (6.0, 9.7)), ("D2", (6.0, 10.45))):
        F.sit_stand_desk(f"desk_{name}", (dx, dy, 0), 0.0)
        tag(f"DESK_{name}", "desk", (dx, dy, 0.74), f"Empty desk {name} in front of the main whiteboard", surface_z=0.74, size=(1.5, 0.75),
            cams=[((dx + 0.55, dy - 0.75, 0.80), (dx, dy, 0.80), 50)])
    F.task_chair("chair_D", (6.0, 11.05, 0), FACE["S"])
    tag("DESKS_D", "zone", (6.0, 10.1, 0), "Two empty desks pushed together under the main whiteboard",
        cams=[((7.6, 8.2, 1.4), (5.8, 10.6, 1.0), 30)])
    for name, (dx, dy) in (("C1", (7.2, 6.4)), ("C2", (7.96, 6.4))):
        F.sit_stand_desk(f"desk_{name}", (dx, dy, 0), PI / 2)
        tag(f"DESK_{name}", "desk", (dx, dy, 0.74), f"Empty desk {name} in the middle of the room, long side runs north-south", surface_z=0.74, size=(0.75, 1.5),
            cams=[((dx - 0.2, dy - 1.05, 0.80), (dx, dy, 0.80), 50)])
    tag("DESKS_C", "zone", (7.58, 6.4, 0), "Two clear white desks side by side, best empty hero surface: brick wall or TV wall as background",
        cams=[((6.3, 4.9, 1.3), (7.7, 6.5, 0.8), 30), ((7.58, 5.2, 0.80), (7.58, 6.4, 0.80), 50)])

    # ---- TV LOUNGE (sofa facing the sage wall), PODS
    F.sofa("sofa", (6.45, 8.1, 0), FACE["E"])
    F.wall_tv("tv_sage", (x1, 6.6, 1.7), FACE["W"], width=1.45, tilt_deg=6)
    F.sideboard("sideboard", (x1 - 0.24, 6.3, 0), FACE["W"])
    F.shelf_cart("shelf_cart", (x1 - 0.22, 4.95, 0), FACE["W"])
    F.floor_lamp("floor_lamp", (9.45, 7.75, 0), on=lights_on)
    tag("TV_LOUNGE", "zone", (8.2, 7.4, 0), "Grey sofa facing the sage wall: large TV, white sideboard, floor lamp, snack shelf",
        cams=[((6.2, 5.2, 1.4), (9.6, 6.8, 1.2), 28)])
    tag("SIDEBOARD", "surface", (x1 - 0.24, 6.3, 0.75), "White sideboard top under the TV, 1.6 x 0.42 m", surface_z=0.75, size=(0.42, 1.6))
    F.phone_pod("pod_1", (9.35, 10.15, 0), FACE["W"])
    F.phone_pod("pod_2", (9.35, 9.0, 0), FACE["W"])
    tag("PODS", "zone", (9.35, 9.6, 0), "Two dark charcoal phone pods with glass doors against the east wall",
        cams=[((8.1, 6.6, 1.5), (9.2, 9.7, 1.2), 24)])
    tag("COLUMN_1", "prop", (5.2, 3.9, 0), "White column with fire extinguisher, between meeting table and desks", size=(0.4, 0.4, CEIL))
    tag("COLUMN_2", "prop", (5.2, 8.2, 0), "White column beside the sofa", size=(0.4, 0.4, CEIL))
    tag("OVERVIEW", "zone", (5.0, 5.75, 0), "Whole room",
        cams=[((13.5, 2.7, 1.6), (3.0, 3.4, 1.2), 22), ((9.4, 0.9, 1.6), (2.0, 8.5, 1.1), 22), ((0.9, 10.9, 1.6), (9.0, 2.5, 1.0), 22)])
    return TAGS


def export(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump({"units": "metres", "origin": "inside south-west corner; X east along the window wall, Y north along the brick wall",
               "main_room": MAIN, "entry_nook": NOOK, "ceiling": CEIL, "accuracy": "estimated from phone video, about +-0.5 m",
               "tags": TAGS}, open(path, "w"), indent=1)
