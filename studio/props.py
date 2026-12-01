"""Parametric props at real scale (metres). Each returns a root empty named RIG_/PRP_ with children."""
import math, random
import bpy, bmesh
from . import core
from .materials import principled, pbr_texture, screen_emissive


def desk(top_z=0.74, size=(1.6, 0.75), thickness=0.032, mat=None, leg_mat=None):
    root = core.empty("PRP_desk")
    core.box("PRP_desk_top", (size[0], size[1], thickness), (0, 0, top_z - thickness / 2), mat, bevel=0.004, parent=root)
    for sx in (-1, 1):
        for sy in (-1, 1):
            core.box("PRP_desk_leg", (0.04, 0.04, top_z - thickness),
                     (sx * (size[0] / 2 - 0.06), sy * (size[1] / 2 - 0.06), (top_z - thickness) / 2), leg_mat, bevel=0.003, parent=root)
    return root


def room(wall_y=0.42, wall_mat=None, floor_mat=None, width=5.0, height=2.8):
    root = core.empty("ENV_room")
    w = core.box("ENV_wall_back", (width, 0.1, height), (0, wall_y + 0.05, height / 2), wall_mat, parent=root)
    f = core.box("ENV_floor", (width, 4.0, 0.05), (0, wall_y - 2.0, -0.025), floor_mat, parent=root)
    core.box("ENV_skirting", (width, 0.015, 0.09), (0, wall_y - 0.0075, 0.045),
             principled("MAT_skirting", "#EFEAE0", 0.45, rough_var=0.08), bevel=0.003, parent=root)
    return root


def laptop(loc, screen_image, open_deg=108.0, rot_z=0.0, body_mat=None, screen_strength=1.6):
    """13-inch style laptop. Origin at centre of the base footprint on the desk. Screen faces -Y before rot_z."""
    W, D, H = 0.304, 0.212, 0.0115
    body_mat = body_mat or principled("MAT_laptop_alu", "#3A3D40", 0.38, metallic=1.0, rough_var=0.05, var_scale=300)
    key_mat = principled("MAT_laptop_keys", "#0E0F10", 0.55, rough_var=0.08, var_scale=200)
    well_mat = principled("MAT_laptop_well", "#16181A", 0.6)
    root = core.empty("PRP_laptop", loc)
    root.rotation_euler.z = rot_z
    core.box("PRP_laptop_base", (W, D, H), (0, 0, H / 2), body_mat, bevel=0.0035, segments=4, parent=root)
    # keyboard well + keys (single mesh)
    core.box("PRP_laptop_well", (0.272, 0.108, 0.0006), (0, 0.032, H + 0.0001), well_mat, parent=root)
    bm = bmesh.new()
    cols, rows, kw, kd, gap = 14, 5, 0.0162, 0.0162, 0.0029
    x0 = -(cols * kw + (cols - 1) * gap) / 2 + kw / 2
    y0 = 0.032 + (rows * kd + (rows - 1) * gap) / 2 - kd / 2
    for r in range(rows):
        c = 0
        while c < cols:
            span = 1
            if r == rows - 1 and c == 4:
                span = 5  # space bar
            w = span * kw + (span - 1) * gap
            cx = x0 + c * (kw + gap) + (w - kw) / 2
            geom = bmesh.ops.create_cube(bm, size=1.0)
            for v in geom["verts"]:
                v.co.x = v.co.x * w + cx
                v.co.y = v.co.y * kd + (y0 - r * (kd + gap))
                v.co.z = v.co.z * 0.0014 + H + 0.0011
            c += span
    keys = core._finish("PRP_laptop_keys", bm, key_mat, True, root)
    core.add_bevel(keys, 0.0006, 2)
    core.box("PRP_laptop_trackpad", (0.12, 0.072, 0.0004), (0, -0.064, H + 0.0001),
             principled("MAT_laptop_trackpad", "#34373A", 0.25, metallic=1.0), parent=root)
    # lid: built hanging from the hinge along -Y, then opened
    hinge = core.empty("RIG_laptop_hinge", (0, D / 2 - 0.004, H + 0.001), parent=root)
    hinge.rotation_euler.x = -math.radians(open_deg)
    LD, LT = 0.208, 0.005
    core.box("PRP_laptop_lid", (W, LD, LT), (0, -LD / 2, LT / 2), body_mat, bevel=0.002, segments=3, parent=hinge)
    core.box("PRP_laptop_bezel", (W - 0.006, LD - 0.006, 0.0006), (0, -LD / 2, -0.0002),
             principled("MAT_laptop_bezel", "#050506", 0.2, coat=1.0), parent=hinge)
    sw, sh = W - 0.022, LD - 0.026
    scr = core.plane("PRP_laptop_screen", sw, sh, (0, -LD / 2 - 0.002, -0.0007), None, parent=hinge)
    scr.rotation_euler = (math.pi, 0, 0)  # normal toward -Z (inner face); flips V so image top is far from hinge
    scr.data.materials.append(screen_emissive("MAT_laptop_screen", screen_image, screen_strength))
    return root


def mug(loc, color="#F3EEE2", height=0.092, radius=0.041):
    root = core.empty("PRP_mug", loc)
    m = principled("MAT_mug_ceramic", color, 0.22, coat=0.6, rough_var=0.06, var_scale=60)
    bm = bmesh.new()
    # lathe profile: outer wall, rim, inner wall, inner floor
    prof = [(0.0, 0.0), (radius * 0.86, 0.0), (radius * 0.97, 0.004), (radius, 0.012), (radius, height - 0.003),
            (radius - 0.0015, height), (radius - 0.0035, height - 0.001), (radius - 0.0045, 0.01), (0.0, 0.008)]
    seg = 64
    rings = []
    for r, z in prof:
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z))
                      for i in range(seg)] if r > 0 else [bm.verts.new((0, 0, z))])
    for a, b in zip(rings, rings[1:]):
        if len(a) == 1:
            for i in range(seg):
                bm.faces.new((a[0], b[i], b[(i + 1) % seg]))
        elif len(b) == 1:
            for i in range(seg):
                bm.faces.new((a[i], b[0], a[(i + 1) % seg]))
        else:
            for i in range(seg):
                bm.faces.new((a[i], b[i], b[(i + 1) % seg], a[(i + 1) % seg]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    core._finish("PRP_mug_body", bm, m, True, root)
    # handle: torus section
    bm = bmesh.new()
    R, r, n, k = 0.026, 0.0055, 24, 12
    for i in range(n + 1):
        a = -math.pi / 2 + math.pi * i / n
        cx, cz = radius - 0.004 + R * math.cos(a) * 0.9, height * 0.5 + R * math.sin(a)
        for j in range(k):
            t = 2 * math.pi * j / k
            bm.verts.new((cx + r * math.cos(t) * math.cos(a), r * math.sin(t) * 1.25, cz + r * math.cos(t) * math.sin(a)))
    bm.verts.ensure_lookup_table()
    for i in range(n):
        for j in range(k):
            a, b = i * k + j, i * k + (j + 1) % k
            bm.faces.new((bm.verts[a], bm.verts[b], bm.verts[b + k], bm.verts[a + k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    core._finish("PRP_mug_handle", bm, m, True, root)
    core.cylinder("PRP_mug_coffee", radius - 0.0046, 0.001, (0, 0, height - 0.014),
                  principled("MAT_coffee", "#1B0F08", 0.05), parent=root)
    return root


def notebook(loc, rot_z=0.0, cover="#142426", size=(0.148, 0.21, 0.014)):
    root = core.empty("PRP_notebook", loc)
    root.rotation_euler.z = rot_z
    core.box("PRP_notebook_pages", (size[0] - 0.004, size[1] - 0.004, size[2] - 0.003), (0.001, 0, size[2] / 2),
             principled("MAT_paper_edge", "#EDE7D8", 0.8), parent=root)
    cm = principled("MAT_notebook_cover", cover, 0.62, rough_var=0.12, var_scale=120, sheen=0.3)
    core.box("PRP_notebook_cover_top", (size[0], size[1], 0.0018), (0, 0, size[2] - 0.0009), cm, bevel=0.0007, parent=root)
    core.box("PRP_notebook_cover_bot", (size[0], size[1], 0.0018), (0, 0, 0.0009), cm, bevel=0.0007, parent=root)
    core.box("PRP_notebook_band", (0.009, size[1] + 0.001, size[2] + 0.001), (size[0] * 0.32, 0, size[2] / 2),
             principled("MAT_notebook_band", "#D4F35C", 0.7), parent=root)
    return root


def pencil(loc, rot_z=0.0, color="#142426", length=0.175, radius=0.0036):
    root = core.empty("PRP_pencil", loc)
    root.rotation_euler = (0, math.pi / 2, rot_z)
    body = core.cylinder("PRP_pencil_body", radius, length, (0, 0, 0), principled("MAT_pencil_paint", color, 0.3, coat=0.5),
                         segments=6, parent=root)
    core.cylinder("PRP_pencil_cone", radius, 0.014, (0, 0, length / 2 + 0.007), principled("MAT_pencil_wood", "#D9B88A", 0.75),
                  radius_top=0.0011, segments=6, parent=root)
    core.cylinder("PRP_pencil_lead", 0.0011, 0.004, (0, 0, length / 2 + 0.0155), principled("MAT_graphite", "#1A1A1C", 0.35, metallic=0.4),
                  radius_top=0.0002, segments=12, parent=root)
    core.cylinder("PRP_pencil_ferrule", radius * 1.03, 0.012, (0, 0, -length / 2 - 0.006),
                  principled("MAT_ferrule", "#B9BCC0", 0.3, metallic=1.0), segments=24, parent=root)
    core.cylinder("PRP_pencil_eraser", radius * 0.98, 0.008, (0, 0, -length / 2 - 0.016),
                  principled("MAT_eraser", "#E8A0A8", 0.85), segments=24, bevel=0.0008, parent=root)
    return root


def sticky_pad(loc, color="#D4F35C", rot_z=0.0, sheets=0.008, size=0.076, curl=True, seed=0):
    root = core.empty("PRP_sticky", loc)
    root.rotation_euler.z = rot_z
    m = principled("MAT_sticky_" + color.strip("#"), color, 0.78, rough_var=0.06, var_scale=150)
    core.box("PRP_sticky_pad", (size, size, sheets), (0, 0, sheets / 2), m, bevel=0.0003, segments=1, parent=root)
    if curl:  # top sheet lifting at the free edge
        bm = bmesh.new()
        n = 12
        g = [[bm.verts.new((-size / 2 + size * i / n, -size / 2 + size * j / n,
                            sheets + 0.0003 + 0.006 * max(0.0, (0.35 - j / n) / 0.35) ** 2)) for j in range(n + 1)]
             for i in range(n + 1)]
        for i in range(n):
            for j in range(n):
                bm.faces.new((g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]))
        o = core._finish("PRP_sticky_top", bm, m, True, root)
        s = o.modifiers.new("Solidify", "SOLIDIFY")
        s.thickness = 0.0001
    return root


def plant(loc, pot_color="#C9683F", seed=3, height=0.26):
    """Terracotta pot with broad leaves on arching stems. Simple, reads through blur."""
    rnd = random.Random(seed)
    root = core.empty("PRP_plant", loc)
    pot = principled("MAT_terracotta", pot_color, 0.82, rough_var=0.1, var_scale=80)
    core.cylinder("PRP_plant_pot", 0.045, 0.085, (0, 0, 0), pot, radius_top=0.06, origin_bottom=True, bevel=0.002, parent=root)
    core.cylinder("PRP_plant_rim", 0.064, 0.014, (0, 0, 0.078), pot, origin_bottom=True, bevel=0.002, parent=root)
    core.cylinder("PRP_plant_soil", 0.056, 0.004, (0, 0, 0.082), principled("MAT_soil", "#2A1D14", 0.95), parent=root)
    leaf = principled("MAT_leaf", "#2F5D3A", 0.42, rough_var=0.12, var_scale=30, coat=0.2)
    bm = bmesh.new()
    for s in range(9):
        az = 2 * math.pi * s / 9 + rnd.uniform(-0.3, 0.3)
        L = height * rnd.uniform(0.7, 1.15)
        lean = rnd.uniform(0.25, 0.75)
        n = 10
        pts = []
        for i in range(n + 1):
            t = i / n
            r = lean * L * t * t * 0.9
            z = 0.085 + L * t * (1 - 0.35 * t * lean)
            pts.append((r * math.cos(az), r * math.sin(az), z))
        wmax = rnd.uniform(0.028, 0.042)
        px, py = -math.sin(az), math.cos(az)
        prev = None
        for i, (x, y, z) in enumerate(pts):
            t = i / n
            w = wmax * (0.12 + math.sin(math.pi * min(1, max(0, (t - 0.25) / 0.75))) ) if t > 0.25 else 0.004
            a = bm.verts.new((x - px * w, y - py * w, z - 0.004 * (w / wmax)))
            c = bm.verts.new((x, y, z))
            b = bm.verts.new((x + px * w, y + py * w, z - 0.004 * (w / wmax)))
            if prev:
                bm.faces.new((prev[0], prev[1], c, a))
                bm.faces.new((prev[1], prev[2], b, c))
            prev = (a, c, b)
    o = core._finish("PRP_plant_leaves", bm, leaf, True, root)
    s = o.modifiers.new("Solidify", "SOLIDIFY")
    s.thickness = 0.0012
    sub = o.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = sub.render_levels = 1
    return root


def framed_print(loc, size=(0.42, 0.56), frame="#2A2018", paper="#FAF7EE", shape="#142426", accent="#D4F35C"):
    """Framed abstract print hanging on a wall whose surface is at loc.y (print faces -Y)."""
    root = core.empty("PRP_print", loc)
    fm = principled("MAT_frame_wood", frame, 0.45, rough_var=0.1, var_scale=60)
    w, h, t, d = size[0], size[1], 0.018, 0.022
    for sx in (-1, 1):
        core.box("PRP_print_frame_v", (t, d, h), (sx * (w - t) / 2, -d / 2, 0), fm, bevel=0.002, parent=root)
    for sz in (-1, 1):
        core.box("PRP_print_frame_h", (w, d, t), (0, -d / 2, sz * (h - t) / 2), fm, bevel=0.002, parent=root)
    core.box("PRP_print_paper", (w - t, 0.002, h - t), (0, -0.006, 0), principled("MAT_print_paper", paper, 0.85), parent=root)
    c = core.cylinder("PRP_print_disc", 0.105, 0.001, (0.02, -0.0078, 0.07), principled("MAT_print_ink", shape, 0.8), segments=96, parent=root)
    c.rotation_euler.x = math.pi / 2
    core.box("PRP_print_bar", (0.2, 0.001, 0.05), (-0.03, -0.0082, -0.13), principled("MAT_print_accent", accent, 0.8), parent=root)
    return root
