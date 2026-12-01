"""Phase 0 smoke scene. Usage:
blender --background --factory-startup --python projects/_hello/hello.py -- --engine CYCLES --out path.png [--res 640x360] [--samples 64]
Builds a tiny lit scene with the data API only (no bpy.ops), renders one frame, prints timing.
"""
import argparse, math, sys, time
import bpy, bmesh
from mathutils import Vector

t0 = time.time()
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--engine", default="CYCLES", choices=["CYCLES", "BLENDER_EEVEE", "BLENDER_WORKBENCH"])
ap.add_argument("--out", required=True)
ap.add_argument("--res", default="640x360")
ap.add_argument("--samples", type=int, default=64)
a = ap.parse_args(argv)

# clean slate
for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.lights, bpy.data.cameras, bpy.data.materials):
    for b in list(coll):
        coll.remove(b)
scene = bpy.context.scene
root = scene.collection


def mat(name, color, rough=0.5, metallic=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    return m


def obj_from_bm(name, bm, material, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    o.data.materials.append(material)
    root.objects.link(o)
    return o


# ground
bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=3.0)
ground = obj_from_bm("ENV_ground", bm, mat("MAT_ground", (0.55, 0.42, 0.30), 0.6))

# hero: beveled box, 0.2 m, resting on ground
bm = bmesh.new()
bmesh.ops.create_cube(bm, size=0.2)
bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.012, segments=4, affect="EDGES", profile=0.5)
hero = obj_from_bm("HERO_box", bm, mat("MAT_hero", (0.85, 0.33, 0.22), 0.45), smooth=True)
hero.location = (0, 0, 0.1)
hero.rotation_euler = (0, 0, math.radians(25))

# secondary: sphere touching ground
bm = bmesh.new()
bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=0.07)
ball = obj_from_bm("PRP_ball", bm, mat("MAT_metal", (0.9, 0.75, 0.4), 0.25, 1.0), smooth=True)
ball.location = (0.22, -0.08, 0.07)

# lights: one warm motivated key, one soft cool fill
kd = bpy.data.lights.new("LGT_key", "AREA")
kd.energy, kd.size, kd.color = 60, 0.5, (1.0, 0.82, 0.62)
key = bpy.data.objects.new("LGT_key", kd)
key.location = (0.9, -0.7, 1.0)
root.objects.link(key)
fd = bpy.data.lights.new("LGT_fill", "AREA")
fd.energy, fd.size, fd.color = 8, 2.0, (0.7, 0.8, 1.0)
fill = bpy.data.objects.new("LGT_fill", fd)
fill.location = (-1.2, -0.8, 0.6)
root.objects.link(fill)
for L in (key, fill):
    d = Vector((0, 0, 0.08)) - L.location
    L.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

world = bpy.data.worlds.new("WORLD") if not scene.world else scene.world
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.02, 0.025, 0.035, 1)

# camera near subject height with DOF
cd = bpy.data.cameras.new("CAM_main")
cd.lens = 50
cd.dof.use_dof = True
cd.dof.focus_object = hero
cd.dof.aperture_fstop = 2.0
cam = bpy.data.objects.new("CAM_main", cd)
cam.location = (0.15, -0.85, 0.22)
d = Vector((0.05, 0, 0.09)) - cam.location
cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
root.objects.link(cam)
scene.camera = cam

# render settings
w, h = (int(v) for v in a.res.split("x"))
r = scene.render
r.engine = a.engine
r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
r.image_settings.media_type = "IMAGE"
r.image_settings.file_format = "PNG"
r.filepath = a.out
scene.view_settings.view_transform = "AgX"
device = "n/a"
if a.engine == "CYCLES":
    c = scene.cycles
    c.samples = a.samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.02
    c.use_denoising = True
    c.device = "CPU"
    device = "CPU"
elif a.engine == "BLENDER_EEVEE":
    scene.eevee.taa_render_samples = a.samples

t1 = time.time()
bpy.ops.render.render(write_still=True)
t2 = time.time()
print(f"HELLO_RESULT engine={a.engine} res={w}x{h} samples={a.samples} device={device} build_s={t1-t0:.2f} render_s={t2-t1:.2f} blender={bpy.app.version_string}")
