"""Light rigs. One motivated key first; every other light answers a named problem."""
import math, os, random
import bpy, bmesh
from mathutils import Vector
from . import core


def world_hdri(asset_id, res="1k", strength=0.35, rotation_z=0.0):
    """HDRI as ambient only (never the key)."""
    path = os.path.join(core.ROOT, "assets_cache", "hdri", asset_id, f"{asset_id}_{res}.hdr")
    if not os.path.exists(path):
        raise FileNotFoundError(f"run scripts/fetch_assets.py hdri:{asset_id}:{res}")
    w = bpy.context.scene.world
    nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(path, check_existing=True)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0, 0, rotation_z)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength


def window_key(target, azimuth_deg, elevation_deg, strength=6.0, color=(1.0, 0.86, 0.70), angle_deg=1.2,
               gobo="blinds_plant", gobo_dist=2.2, window=(1.3, 1.5), slat=0.034, gap=0.05, seed=1, gobo_shift=(0.0, 0.0), blinds_top=0.15):
    """Sun through an off-screen window. azimuth = compass direction the light comes FROM (0 = +Y, 90 = +X),
    measured in the XY plane; elevation above horizon. The gobo is real geometry so shadows have true penumbra."""
    az, el = math.radians(azimuth_deg), math.radians(elevation_deg)
    to_sun = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
    ld = bpy.data.lights.new("LGT_key_sun", "SUN")
    ld.energy, ld.color, ld.angle = strength, color, math.radians(angle_deg)
    sun = core.link(bpy.data.objects.new("LGT_key_sun", ld))
    sun.location = Vector(target) + to_sun * 5
    sun.rotation_euler = (-to_sun).to_track_quat("-Z", "Y").to_euler()
    if not gobo:
        return sun
    rnd = random.Random(seed)
    root = core.empty("LGT_gobo", Vector(target) + to_sun * gobo_dist)
    q = to_sun.to_track_quat("Z", "Y")
    root.rotation_euler = q.to_euler()
    root.location += q @ Vector((gobo_shift[0], gobo_shift[1], 0.0))  # local Z faces the sun; XY is the window plane
    bm = bmesh.new()

    def quad(x0, y0, x1, y1, z=0.0, rot=0.0, cx=0.0, cy=0.0):
        pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        vs = []
        for x, y in pts:
            xr = cx + x * math.cos(rot) - y * math.sin(rot)
            yr = cy + x * math.sin(rot) + y * math.cos(rot)
            vs.append(bm.verts.new((xr, yr, z)))
        bm.faces.new(vs)

    w, h, B = window[0] / 2, window[1] / 2, 6.0
    quad(-B, h, B, B); quad(-B, -B, B, -h); quad(-B, -h, -w, h); quad(w, -h, B, h)   # wall around the window
    quad(-0.02, -h, 0.02, h); quad(-w, -0.02, w, 0.02)                               # mullions
    if "blinds" in gobo:
        y = -h
        while y < h * blinds_top:                                                           # blinds cover the lower part
            quad(-w, y, w, y + slat)
            y += slat + gap
    if "plant" in gobo:
        for i in range(26):                                                           # leaf blobs, upper area
            cx, cy = rnd.uniform(-w, w * 0.4), rnd.uniform(h * 0.05, h)
            L, wd = rnd.uniform(0.12, 0.26), rnd.uniform(0.03, 0.06)
            n = 8
            a0 = rnd.uniform(0, math.pi)
            vs = []
            for k in range(n * 2):
                t = k / (n * 2) * 2 * math.pi
                x, yv = L * math.cos(t), wd * math.sin(t) * (1 + 0.3 * math.cos(t))
                vs.append(bm.verts.new((cx + x * math.cos(a0) - yv * math.sin(a0), cy + x * math.sin(a0) + yv * math.cos(a0), 0.25)))
            bm.faces.new(vs)
    g = core._finish("LGT_gobo_mesh", bm, None, False, root)
    g.visible_camera = False
    g.visible_glossy = False
    g.visible_diffuse = False
    g.visible_transmission = False
    return sun


def area(name, loc, target, energy, size, color=(1, 1, 1), size_y=None):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy, ld.size, ld.color = energy, size, color
    if size_y:
        ld.shape, ld.size_y = "RECTANGLE", size_y
    o = core.link(bpy.data.objects.new(name, ld))
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o
