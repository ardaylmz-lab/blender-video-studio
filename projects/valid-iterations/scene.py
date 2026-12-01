"""Valid Iterations — desk set. Usage:
blender -b --factory-startup --python-exit-code 1 --python projects/valid-iterations/scene.py -- --shot hero --preset preview --out x.png
"""
import argparse, math, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import bpy
from studio import core, materials as M, props, character, lights, cameras, render, sets, anim, easing as E

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--shot", default="hero")
ap.add_argument("--preset", default="preview")
ap.add_argument("--out", required=True)
ap.add_argument("--flat", action="store_true", help="flat grey lighting A/B version")
ap.add_argument("--save", default=None)
ap.add_argument("--anim", default=None, help="animated test shot name")
ap.add_argument("--voice", default="jessica")
ap.add_argument("--fs", type=int, default=None)
ap.add_argument("--fe", type=int, default=None)
ap.add_argument("--step", type=int, default=1)
ap.add_argument("--device", default="CPU")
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
scene = render.setup(a.preset, exposure=0.45, look="AgX - Punchy", motion_blur=bool(a.anim), device=a.device)
scene.camera = cam

if a.anim == "talk":
    import json
    from mathutils import Vector
    FPS, VO0 = 24, 16                       # voice starts 16 frames in, after the landing
    mouth_data = json.load(open(os.path.join(HERE, "audio", f"vo_{a.voice}_mouth.json")))
    end_s = next(w for w in mouth_data["words"] if w[0] == "one.")[2]
    N = VO0 + int(end_s * FPS) + 10
    anim.begin(1, N, FPS)
    mouth = bpy.data.objects["HERO_winner_mouth"]
    m0 = mouth.location.copy()
    MH = 0.0035
    eyes = [bpy.data.objects["HERO_winner_eye_L"], bpy.data.objects["HERO_winner_eye_R"]]
    focus = bpy.data.objects[cam["focus_empty"]]
    H = Vector((-0.10, -0.15, Z))
    BLINKS = (30, 31, 66, 67)
    w = {x[0]: x for x in mouth_data["words"]}
    only0 = VO0 + int(w["The"][1] * FPS)
    prev = None
    for f in range(1, N + 1):
        t = (f - 1) / (N - 1)
        # hero: drop in, squash, settle; then speech bob; then a look left/right on "the only one"
        land = 9
        if f <= land:
            u = (f - 1) / (land - 1)
            z = 0.075 * (1 - u * u)
            sq = 1.0 + 0.10 * (1 - u)       # stretched while falling
        else:
            u = min(1.0, (f - land) / 14)
            z = 0.0
            sq = 1.0 - 0.22 * (2.718 ** (-5 * u)) * __import__("math").cos(u * 2.4 * 2 * 3.14159)
        vi = f - VO0
        op = mouth_data["open"][vi] if 0 <= vi < len(mouth_data["open"]) else 0.0
        sh = mouth_data["shape"][vi] if 0 <= vi < len(mouth_data["shape"]) else 0.0
        bob = 0.03 * op
        look = 0.0
        if f >= only0:
            k = (f - only0) / max(1, N - only0)
            look = math.radians(26) * math.sin(k * 2 * math.pi) * E.smooth(min(1, k * 4))
        lean = math.radians(5) * math.sin(t * 2 * math.pi * 1.5) * (1 if f > land else 0)
        anim.key(hero, f, loc=(H.x, H.y, H.z + z), rot=(math.radians(-3) * op, lean * 0.4, math.radians(-14) + look),
                 scale=(1 / (sq + bob) ** 0.5, 1 / (sq + bob) ** 0.5, sq + bob))
        mz = 1.0 + 2.2 * op
        anim.key(mouth, f, loc=(m0.x, m0.y, m0.z - MH * (mz - 1) / 2),
                 scale=(1.0 + 0.25 * sh * (op > 0.05) - 0.18 * op, 1.0, mz))
        for e in eyes:
            anim.key(e, f, scale=(1.0, 1.0, 0.12 if f in BLINKS else 1.0 + 0.05 * op))
        # camera: orbit + push-in + rise, never resting
        d = E.drift(t, 0.55)
        ang = math.radians(E.lerp(-30, 16, d))
        r = E.lerp(0.60, 0.44, d)
        pos = (H.x + r * math.sin(ang), H.y - r * math.cos(ang), Z + E.lerp(0.035, 0.07, d))
        tgt = (H.x + 0.02, H.y, Z + 0.06 + z * 0.6)
        prev = anim.aim(cam, pos, tgt, f, prev=prev)
        anim.key(focus, f, loc=(H.x, H.y - 0.012, Z + 0.06 + z))
    fs, fe = a.fs or 1, a.fe or N
    os.makedirs(a.out, exist_ok=True)
    print(f"## ANIM frames={N} vo_offset={VO0} render={fs}-{fe} step={a.step}")
    for f in range(fs, fe + 1, a.step):
        out = os.path.join(a.out, f"{f:04d}.png")
        if os.path.exists(out) and os.path.getsize(out) > 1000:
            continue                                # resume
        tf = time.time()
        scene.frame_set(f)
        scene.render.filepath = out + ".tmp.png"
        bpy.ops.render.render(write_still=True)
        os.replace(out + ".tmp.png", out)
        print(f"## FRAME {f} {time.time()-tf:.1f}s", flush=True)
    sys.exit(0)

if a.save:
    bpy.ops.wm.save_as_mainfile(filepath=a.save)
t1 = time.time()
render.still(a.out)
print(f"## RESULT shot={a.shot} preset={a.preset} build_s={t1-t0:.1f} render_s={time.time()-t1:.1f}")
