"""Sets: whole locations assembled from props, at real scale. Each returns a dict of named anchors."""
import math
import bpy
from . import core
from .materials import principled, pbr_texture, image_flat


def framed_art(name, loc, image_path, size=(0.50, 0.64), mat_border=0.07, frame_w=0.022, rot_x=0.0):
    """Black frame, white mat, printed art. Hangs on a wall whose surface is at loc.y; faces -Y."""
    root = core.empty(f"PRP_{name}", loc)
    root.rotation_euler.x = rot_x
    fm = principled(f"MAT_{name}_frame", "#0C0C0D", 0.35, rough_var=0.08, var_scale=80)
    w, h, d = size[0], size[1], 0.028
    for sx in (-1, 1):
        core.box(f"PRP_{name}_fv", (frame_w, d, h), (sx * (w - frame_w) / 2, -d / 2, 0), fm, bevel=0.002, parent=root)
    for sz in (-1, 1):
        core.box(f"PRP_{name}_fh", (w, d, frame_w), (0, -d / 2, sz * (h - frame_w) / 2), fm, bevel=0.002, parent=root)
    core.box(f"PRP_{name}_mat", (w - frame_w, 0.003, h - frame_w), (0, -0.008, 0),
             principled(f"MAT_{name}_mat", "#F6F3EC", 0.9), parent=root)
    aw, ah = w - 2 * frame_w - 2 * mat_border, h - 2 * frame_w - 2 * mat_border
    art_mat = image_flat(f"MAT_{name}_art", image_path) if image_path else principled(f"MAT_{name}_art_blank", "#D9D4C7", 0.8)
    art = core.plane(f"PRP_{name}_art", aw, ah, (0, -0.0102, 0), art_mat, parent=root)
    art.rotation_euler.x = math.pi / 2
    return root


def standing_desk(top_z=0.74, size=(1.5, 0.75), loc=(0, 0), name="desk"):
    """White laminate sit-stand desk with black T-legs, as in the Valid office."""
    root = core.empty(f"PRP_{name}", (loc[0], loc[1], 0))
    top = principled(f"MAT_{name}_top", "#F4F2ED", 0.32, coat=0.35, coat_rough=0.12, rough_var=0.06, var_scale=25)
    leg = principled(f"MAT_{name}_leg", "#101011", 0.5, metallic=0.6, rough_var=0.08)
    T = 0.026
    core.box(f"PRP_{name}_top", (size[0], size[1], T), (0, 0, top_z - T / 2), top, bevel=0.003, parent=root)
    for sx in (-1, 1):
        x = sx * (size[0] / 2 - 0.16)
        core.box(f"PRP_{name}_col", (0.08, 0.05, top_z - T - 0.03), (x, 0, 0.03 + (top_z - T - 0.03) / 2), leg, bevel=0.004, parent=root)
        core.box(f"PRP_{name}_foot", (0.075, size[1] - 0.06, 0.03), (x, 0, 0.015), leg, bevel=0.006, parent=root)
        core.box(f"PRP_{name}_arm", (0.05, size[1] - 0.12, 0.03), (x, 0, top_z - T - 0.015), leg, bevel=0.003, parent=root)
    core.box(f"PRP_{name}_beam", (size[0] - 0.32, 0.06, 0.04), (0, 0, top_z - T - 0.02), leg, bevel=0.003, parent=root)
    return root


def valid_office(art=(), wall_y=0.42, win_x=-2.4, ceiling=3.4, desk_z=0.74):
    """Corner of the Valid office: white painted brick, pale plank floor, tall sash windows on the left wall,
    white column, white desk against the back wall, black-framed art above it. Desk top centre is at the origin XY."""
    root = core.empty("ENV_office")
    brick = pbr_texture("MAT_brick_white", "painted_brick", size_m=1.8, saturation=0.0, value=2.2, tint="#FFF8EE",
                        normal_strength=1.1, rough_mul=1.1, wash=0.55, wash_color="#F4EFE6")
    floor = pbr_texture("MAT_floor_planks", "laminate_floor_02", size_m=1.7, value=1.9, saturation=0.8, rough_mul=0.75, coat=0.15)
    white = principled("MAT_trim_white", "#F2EFE8", 0.5, rough_var=0.1, var_scale=30)
    x1 = 4.2
    core.box("ENV_wall_back", (x1 - win_x, 0.25, ceiling), ((x1 + win_x) / 2, wall_y + 0.125, ceiling / 2), brick, parent=root)
    core.box("ENV_floor", (x1 - win_x + 1.0, 7.0, 0.06), ((x1 + win_x) / 2, wall_y - 3.5, -0.03), floor, parent=root)
    core.box("ENV_ceiling", (x1 - win_x + 1.0, 7.0, 0.06), ((x1 + win_x) / 2, wall_y - 3.5, ceiling + 0.03), white, parent=root)
    # window wall along -X side, from y = wall_y back toward the camera
    sill, wh, ww, t = 0.75, 2.3, 1.25, 0.3
    centers = (-1.2, -3.0, -4.8)
    y_far, y_near = wall_y, wall_y - 7.0
    edges = [y_far] + [e for c in centers for e in (c + ww / 2, c - ww / 2)] + [y_near]
    for a, b in zip(edges[0::2], edges[1::2]):                      # piers
        core.box("ENV_wall_pier", (t, a - b, ceiling), (win_x - t / 2, (a + b) / 2, ceiling / 2), brick, parent=root)
    for c in centers:
        core.box("ENV_wall_sill", (t, ww, sill), (win_x - t / 2, c, sill / 2), brick, parent=root)
        hh = ceiling - sill - wh
        core.box("ENV_wall_head", (t, ww, hh), (win_x - t / 2, c, sill + wh + hh / 2), brick, parent=root)
        fx = win_x - 0.12
        for sy in (-1, 1):
            core.box("ENV_win_jamb", (0.1, 0.07, wh), (fx, c + sy * (ww / 2 - 0.035), sill + wh / 2), white, bevel=0.004, parent=root)
        for z, th in ((sill + 0.035, 0.07), (sill + wh - 0.035, 0.07), (sill + wh * 0.5, 0.055)):
            core.box("ENV_win_rail", (0.1, ww, th), (fx, c, z), white, bevel=0.004, parent=root)
        core.box("ENV_win_stool", (0.16, ww + 0.1, 0.035), (win_x + 0.03, c, sill + 0.0175), white, bevel=0.005, parent=root)
        core.box("ENV_win_shade", (0.012, ww - 0.14, 0.42), (fx + 0.04, c, sill + wh - 0.07 - 0.21),
                 principled("MAT_shade", "#EDE8DC", 0.9), parent=root)
    # exterior diagonal steel brace seen through the windows (as on the real building): breaks up the light
    brace = core.box("ENV_brace", (0.14, 9.0, 0.22), (win_x - 1.1, -2.6, 2.0), principled("MAT_brace", "#B9B4AA", 0.6), parent=root)
    brace.rotation_euler.x = math.radians(27)
    # column and beam
    core.box("ENV_column", (0.42, 0.42, ceiling), (2.3, -0.9, ceiling / 2), white, bevel=0.006, parent=root)
    core.box("ENV_beam", (x1 - win_x, 0.42, 0.35), ((x1 + win_x) / 2, -0.9, ceiling - 0.175), white, bevel=0.006, parent=root)
    # track light rail with heads (practicals)
    rail = principled("MAT_track", "#F0EEE8", 0.5)
    core.box("ENV_track", (4.5, 0.035, 0.03), (0.6, -1.9, ceiling - 0.015), rail, parent=root)
    bulb = principled("MAT_bulb", "#FFE9C8", 0.3, emission="#FFE2B8", emission_strength=18)
    for i in range(5):
        x = -1.4 + i
        core.cylinder("ENV_track_head", 0.04, 0.11, (x, -1.9, ceiling - 0.09), rail, parent=root, bevel=0.004)
        core.cylinder("ENV_track_bulb", 0.03, 0.004, (x, -1.9, ceiling - 0.147), bulb, parent=root)
    standing_desk(desk_z)
    standing_desk(desk_z, loc=(2.9, 0.0), name="desk_b")
    for i, img in enumerate(art):
        framed_art(f"art{i}", (-0.33 + i * 0.66, wall_y, desk_z + 0.86), img)
    return {"root": root, "desk_z": desk_z}
