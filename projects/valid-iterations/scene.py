"""Valid Iterations — desk set. Usage:
blender -b --factory-startup --python-exit-code 1 --python projects/valid-iterations/scene.py -- --shot hero --preset preview --out x.png
"""
import argparse, math, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import bpy
from studio import core, materials as M, props, character, lights, cameras, render

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--shot", default="hero")
ap.add_argument("--preset", default="preview")
ap.add_argument("--out", required=True)
ap.add_argument("--flat", action="store_true", help="flat grey lighting A/B version")
ap.add_argument("--save", default=None)
ap.add_argument("--gx", type=float, default=-0.3)
ap.add_argument("--gy", type=float, default=0.3)
a = ap.parse_args(argv)
t0 = time.time()

Z = 0.74  # desk top
core.reset_scene()

# --- environment
wood = M.pbr_texture("MAT_desk_walnut", "american_walnut_veneer", size_m=0.9, rotation_z=math.pi / 2, rough_mul=0.5, coat=0.25,
                     normal_strength=0.6, value=1.4, tint="#9C5C3A")
wall = M.pbr_texture("MAT_wall_plaster", "painted_plaster_wall", size_m=1.6, tint="#FFF4E2", normal_strength=0.5, value=2.3)
floor = M.pbr_texture("MAT_floor", "american_walnut_veneer", size_m=1.4, rough_mul=0.8, value=0.5)
props.room(0.42, wall, floor)
props.desk(Z, mat=wood, leg_mat=M.principled("MAT_desk_leg", "#1B1B1C", 0.45, metallic=1.0, rough_var=0.08))

# --- set dressing (brand colours live in the props)
props.laptop((0.07, 0.06, Z), os.path.join(HERE, "screens", "chat.png"), open_deg=106, rot_z=math.radians(-7), screen_strength=1.0)
props.mug((0.40, 0.10, Z)).rotation_euler.z = math.radians(200)
props.notebook((0.37, -0.17, Z), rot_z=math.radians(12))
props.pencil((0.33, -0.175, Z + 0.014 + 0.0033), rot_z=math.radians(100))
props.sticky_pad((-0.36, -0.02, Z), "#7EDEC8", rot_z=math.radians(-14))
props.sticky_pad((-0.29, -0.11, Z), "#FAF7EE", rot_z=math.radians(9), sheets=0.004)
props.sticky_pad((0.0, -0.31, Z), "#CDB2FF", rot_z=math.radians(22), sheets=0.006)
props.plant((-0.50, 0.22, Z))
props.framed_print((0.50, 0.42, Z + 0.60))

# --- hero
hero = character.winner((-0.10, -0.15, Z))
hero.rotation_euler.z = math.radians(-14)

# --- light
if a.flat:
    w = bpy.context.scene.world
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.5, 0.5, 0.5, 1)
    bg.inputs["Strength"].default_value = 1.0
else:
    lights.world_hdri("lebombo", strength=0.35, rotation_z=math.radians(120))
    lights.window_key((-0.05, -0.05, Z), azimuth_deg=248, elevation_deg=23, strength=11.0, angle_deg=1.3, color=(1.0, 0.80, 0.58), gobo_shift=(a.gx, a.gy))
    lights.area("LGT_fill_bounce", (0.5, -1.2, Z + 0.5), (-0.1, -0.15, Z + 0.05), energy=6, size=1.4, color=(1.0, 0.93, 0.85))

# --- cameras
SHOTS = {
    "hero": dict(loc=(-0.30, -0.60, Z + 0.036), look=(-0.035, -0.15, Z + 0.068), lens=50, fstop=2.0, focus=(-0.10, -0.165, Z + 0.06)),
    "wide": dict(loc=(0.10, -1.55, Z + 0.38), look=(0.0, 0.0, Z + 0.12), lens=40, fstop=4.0, focus=(0.07, 0.06, Z + 0.1)),
}
s = SHOTS[a.shot]
cam = cameras.camera("CAM_" + a.shot, s["loc"], s["look"], s["lens"], 22 if a.flat else s["fstop"], s["focus"])
scene = render.setup(a.preset, exposure=0.45, look="AgX - Punchy")
scene.camera = cam
if a.save:
    bpy.ops.wm.save_as_mainfile(filepath=a.save)
t1 = time.time()
render.still(a.out)
print(f"## RESULT shot={a.shot} preset={a.preset} build_s={t1-t0:.1f} render_s={time.time()-t1:.1f}")
