"""Valid Iterations — desk set. Usage:
blender -b --factory-startup --python-exit-code 1 --python projects/valid-iterations/scene.py -- --shot hero --preset preview --out x.png
"""
import argparse, math, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import bpy
from studio import core, materials as M, props, character, lights, cameras, render, sets

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--shot", default="hero")
ap.add_argument("--preset", default="preview")
ap.add_argument("--out", required=True)
ap.add_argument("--flat", action="store_true", help="flat grey lighting A/B version")
ap.add_argument("--save", default=None)
ap.add_argument("--az", type=float, default=245)
ap.add_argument("--el", type=float, default=21)
ap.add_argument("--hdri_rot", type=float, default=120)
ap.add_argument("--gx", type=float, default=-0.3)
ap.add_argument("--gy", type=float, default=0.3)
a = ap.parse_args(argv)
t0 = time.time()

Z = 0.74  # desk top
core.reset_scene()

# --- environment: corner of the Valid office
ART = [os.path.join(HERE, "art", f"poster{n}.png") for n in (1, 2)]
sets.valid_office(art=ART, desk_z=Z)

# --- set dressing (brand colours live in the props)
props.laptop((0.07, 0.06, Z), os.path.join(HERE, "screens", "chat.png"), open_deg=106, rot_z=math.radians(-7), screen_strength=1.0)
props.mug((0.40, 0.10, Z)).rotation_euler.z = math.radians(200)
props.notebook((0.37, -0.17, Z), rot_z=math.radians(12))
props.pencil((0.33, -0.175, Z + 0.014 + 0.0033), rot_z=math.radians(100))
props.sticky_pad((-0.36, -0.02, Z), "#7EDEC8", rot_z=math.radians(-14))
props.sticky_pad((-0.29, -0.11, Z), "#FAF7EE", rot_z=math.radians(9), sheets=0.004)
props.sticky_pad((0.0, -0.31, Z), "#CDB2FF", rot_z=math.radians(22), sheets=0.006)
props.plant((-0.50, 0.22, Z))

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
    lights.world_hdri("lebombo", strength=0.5, rotation_z=math.radians(a.hdri_rot))
    lights.window_key((-0.1, -0.15, Z), azimuth_deg=a.az, elevation_deg=a.el, strength=9.0, angle_deg=1.0,
                      color=(1.0, 0.82, 0.62), gobo=None)
    lights.area("LGT_fill_bounce", (0.6, -1.3, Z + 0.6), (-0.1, -0.15, Z + 0.05), energy=5, size=1.4, color=(1.0, 0.94, 0.86))

# --- cameras
SHOTS = {
    "hero": dict(loc=(-0.30, -0.60, Z + 0.036), look=(-0.035, -0.15, Z + 0.068), lens=50, fstop=2.0, focus=(-0.10, -0.165, Z + 0.06)),
    "wide": dict(loc=(0.55, -2.3, Z + 0.45), look=(-0.25, 0.0, Z + 0.35), lens=32, fstop=4.0, focus=(0.07, 0.06, Z + 0.1)),
    "room": dict(loc=(2.6, -4.2, 1.5), look=(-0.6, -0.4, 1.2), lens=24, fstop=8.0, focus=(0.0, 0.0, Z)),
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
