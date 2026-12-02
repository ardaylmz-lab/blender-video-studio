"""Valid Iterations — the film. Every animated value is a function of (shot, local frame).
Usage:
  blender -b --factory-startup --python-exit-code 1 --python projects/valid-iterations/film.py -- \
      --preset look --device GPU --out /path/frames [--mod K N] [--probe 3] [--shots S4,S5]
Frames are written as <film_frame:04d>.png (0-based film frame). Resumable.
"""
import argparse, json, math, os, random, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import bpy
from mathutils import Vector
from studio import core, materials as M, props, character, lights, cameras, render, sets, anim, screens, easing as E
from studio.clock import Timeline, PAD

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--preset", default="tiny")
ap.add_argument("--device", default="CPU")
ap.add_argument("--out", required=True)
ap.add_argument("--mod", nargs=2, type=int, default=None, help="K N: render only frames with index %% N == K")
ap.add_argument("--probe", type=int, default=0, help="render only this many evenly spaced frames per shot")
ap.add_argument("--shots", default=None)
ap.add_argument("--voice", default="jessica")
ap.add_argument("--keep-seq", action="store_true", help="do not rebuild the screen sequence (parallel workers)")
ap.add_argument("--dump", default=None, help="write timeline json (shots, vo placement) and exit")
a = ap.parse_args(argv)
t0 = time.time()
FPS = 24
Z = 0.74
rad = math.radians

# ---------------------------------------------------------------- timeline
SHOTS = [("S1", 44), ("S2", 58), ("S3", 30), ("S4", 54), ("S5", 34), ("S6", 52), ("S7", 44), ("S8", 58),
         ("S9", 18), ("S10", 18), ("S11", 18), ("S12", 50), ("S13", 66), ("S14", 60), ("S15", 54)]
TL = Timeline(SHOTS, FPS)
MD = json.load(open(os.path.join(HERE, "audio", f"vo_{a.voice}_mouth.json")))
W = MD["words"]
# voice segments: (first word, last word, shot, frame offset inside the shot)
VO = [(0, 4, "S4", 4), (5, 7, "S5", 3), (8, 13, "S6", 4), (14, 18, "S7", 3), (19, 24, "S8", 6), (25, 27, "S9", 4),
      (28, 31, "S12", 6), (32, 37, "S13", 4), (38, 40, "S14", 8), (41, 43, "S15", 6)]


def vo_time(shot, lf):
    """Voice-file time (s) playing at this shot frame, or None."""
    for w0, w1, sh, off in VO:
        s = TL[sh]
        film = TL[shot].film_start + lf
        start = s.film_start + off
        t = W[w0][1] + (film - start) / FPS
        if W[w0][1] - 0.02 <= t <= W[w1][2] + 0.05:
            return t
    return None


if a.dump:
    json.dump({"fps": FPS, "film_frames": TL.film_frames,
               "shots": [{"name": s.name, "n": s.n, "film_start": s.film_start, "scene_start": s.scene_start} for s in TL.shots],
               "vo": [{"src_start": W[w0][1], "src_end": W[w1][2] + 0.12, "film_time": (TL[sh].film_start + off) / FPS,
                       "text": " ".join(x[0] for x in W[w0:w1 + 1])} for w0, w1, sh, off in VO]},
              open(a.dump, "w"), indent=1)
    print("## DUMP", a.dump, "film_frames", TL.film_frames)
    sys.exit(0)

# ---------------------------------------------------------------- set
core.reset_scene()
ART = [os.path.join(HERE, "art", f"poster{n}.png") for n in (1, 2)]
sets.valid_office(art=ART, desk_z=Z)
lap = props.laptop((0.07, 0.06, Z), os.path.join(HERE, "screens", "states", "chat4.png"), open_deg=106, rot_z=rad(-7), screen_strength=1.0)
props.mug((0.40, 0.10, Z)).rotation_euler.z = rad(200)
props.notebook((0.37, -0.17, Z), rot_z=rad(12))
props.pencil((0.33, -0.175, Z + 0.014 + 0.0033), rot_z=rad(100))
props.sticky_pad((-0.36, -0.02, Z), "#7EDEC8", rot_z=rad(-14))
props.sticky_pad((-0.29, -0.11, Z), "#FAF7EE", rot_z=rad(9), sheets=0.004)
props.sticky_pad((-0.58, -0.04, Z), "#CDB2FF", rot_z=rad(22), sheets=0.006)
props.plant((-0.50, 0.22, Z))
props.sticky_pad((0.61, -0.03, Z), "#D4F35C", rot_z=rad(-8), sheets=0.005)
pencil2 = props.pencil((0, 0, 0), color="#D4F35C")
pencil2.name = "PRP_pencil_roll"
pencil2.rotation_mode = "ZYX"                    # spin (Z, the pencil axis) is applied before laying it down (Y)

# animated laptop screen
state_for = {}
def st(shot, lf, state):
    state_for[max(1, TL[shot].scene_start + lf)] = state
st("S1", -PAD, "chat0")
for i, lf in enumerate((4, 18, 32, 46)):
    st("S2", lf, f"chat{i + 1}")
st("S2", -PAD, "chat0")
st("S3", -PAD, "chat4")
st("S7", -PAD, "panel0"); st("S7", 20, "panel1")
st("S9", -PAD, "panel2")
st("S12", -PAD, "panel2"); st("S12", 12, "panel3")
st("S14", -PAD, "count1")
for lf, c in ((10, 7), (20, 23), (30, 48), (40, 76), (50, 100)):
    st("S14", lf, f"count{c}")
SEQ = os.path.join(HERE, "screens", "seq")
if not a.keep_seq:
    screens.build_sequence(SEQ, state_for, os.path.join(HERE, "screens", "states"), TL.scene_end + PAD)
scr = bpy.data.objects["PRP_laptop_screen"]
scr.data.materials.clear()
scr.data.materials.append(screens.sequence_material("MAT_laptop_screen_seq", SEQ, TL.scene_end + PAD, strength=1.0))
bpy.context.view_layer.update()
C = scr.matrix_world.translation.copy()          # screen centre

# ---------------------------------------------------------------- cast
PX, PY0, PY1 = 0.60, -0.30, -0.12              # rolling pencil: x, start y, end y
H0 = Vector((-0.10, -0.15, Z))                    # hero mark for S3/S4
H1 = Vector((-0.10, -0.29, Z))                    # hero mark after walking forward (grid origin)
hero = character.winner(tuple(H0))
FACES = ["#CDB2FF", "#7EDEC8", "#D4F35C", "#705CFF", "#F2B83A", "#FF7A59", "#FAF7EE"]
EYE_ON = {"#705CFF": "#FAF7EE"}


def copy(name, face, **kw):
    return character.winner((0, 0, -2), name=name, face_color=face, eye_color=EYE_ON.get(face, "#142426"),
                            bevel_segments=4, **kw)


# grid of iterations: cell (i, j) -> H1 + (0.07 i, 0.085 j)
EXCL = [(-0.12, 0.26, -0.08, 0.24), (0.33, 0.50, 0.03, 0.18), (0.27, 0.48, -0.30, -0.04), (-0.60, -0.40, 0.13, 0.32),
        (-0.42, -0.22, -0.17, 0.05), (-0.65, -0.51, -0.11, 0.03), (0.55, 0.67, -0.09, 0.03)]
rnd = random.Random(7)
GRID = []
for j in range(0, 8):
    for i in range(-8, 12):
        if i == 0 and j == 0:
            continue
        x, y = H1.x + 0.07 * i, H1.y + 0.085 * j
        if not (-0.715 < x < 0.715) or any(x0 - 0.025 < x < x1 + 0.025 and y0 - 0.012 < y < y1 + 0.012 for x0, x1, y0, y1 in EXCL):
            continue
        GRID.append(dict(i=i, j=j, pos=Vector((x, y, Z)), rz=rad(rnd.uniform(-9, 9)), ph=rnd.random()))
ROW = [g for g in GRID if g["j"] == 0 and 1 <= g["i"] <= 5]
for k, g in enumerate(GRID):
    in_row = g in ROW
    face = FACES[ROW.index(g) % len(FACES)] if in_row else rnd.choice(FACES)
    g["rig"] = copy(f"it{k:03d}", face)
print(f"## GRID {len(GRID)} iterations (+1 original)")

world_a = copy("world_a", "#7EDEC8")              # plant
world_b = copy("world_b", "#F2B83A")              # mug
world_c = copy("world_c", "#CDB2FF")              # notebook
LOOKS = [copy("look_clay", "#FAF7EE", body_mat=M.principled("MAT_look_clay", "#C9683F", 0.9, rough_var=0.08, var_scale=60)),
         copy("look_chrome", "#FAF7EE", body_mat=M.principled("MAT_look_chrome", "#DCE2E6", 0.07, metallic=1.0)),
         copy("look_wood", "#FAF7EE", body_mat=M.pbr_texture("MAT_look_wood", "american_walnut_veneer", size_m=0.25, tint="#9C5C3A", value=1.5, rough_mul=0.6, coat=0.3)),
         copy("look_lila", "#142426", body_mat=M.principled("MAT_look_lila", "#B79BFF", 0.25, coat=1.0, coat_rough=0.03))]
LOOKS[3].children[0]  # touch
LINE = [Vector((-0.62 + 0.08 * k, -0.27, Z)) for k in range(4)]
HIDE = (Vector((0, 0, -2)), (0, 0, 0), (0.001, 0.001, 0.001))

# ---------------------------------------------------------------- light, camera
lights.world_hdri("lebombo", strength=0.5, rotation_z=rad(120))
lights.window_key((-0.1, -0.15, Z), azimuth_deg=245, elevation_deg=21, strength=9.0, angle_deg=1.0, color=(1.0, 0.82, 0.62), gobo=None)
lights.area("LGT_fill_bounce", (0.6, -1.3, Z + 0.6), (-0.1, -0.15, Z + 0.05), energy=5, size=1.4, color=(1.0, 0.94, 0.86))
cam = cameras.camera("CAM_film", (0, -1, 1), (0, 0, Z), 50, 2.8, (0, 0, Z))
focus = bpy.data.objects[cam["focus_empty"]]
scene = render.setup(a.preset, exposure=0.45, look="AgX - Punchy", motion_blur=True, device=a.device)
scene.camera = cam
anim.begin(1, TL.scene_end + PAD, FPS)
mouth = bpy.data.objects["HERO_winner_mouth"]
m0 = mouth.location.copy()
eyes = [bpy.data.objects["HERO_winner_eye_L"], bpy.data.objects["HERO_winner_eye_R"]]


def squash_scale(sq):
    k = 1 / max(sq, 0.2) ** 0.5
    return (k, k, sq)


def settle(u, amp=0.22):
    """Squash factor after a landing; u = 0..1 over the settle."""
    u = max(0.0, u)
    return 1.0 - amp * math.exp(-5 * u) * math.cos(u * 2.4 * 2 * math.pi)


def arc(p0, p1, e, height):
    p = Vector(p0).lerp(Vector(p1), e)
    p.z += height * math.sin(math.pi * e)
    return p


# ---------------------------------------------------------------- per-shot behaviour
def hero_state(sh, lf, n):
    """-> (loc, (rx, ry, rz), squash, talk_weight)"""
    t = lf / max(1, n - 1)
    base_rz = rad(-14)
    if sh in ("S1", "S2"):
        return None
    if sh == "S3":                               # leaves the screen, lands on the desk
        fly = 0.68
        if t < fly:
            e = E.smooth(t / fly)
            p = arc(C, H0, e, 0.05)
            s = E.lerp(0.25, 1.0, e)
            return p, (rad(-30) * (1 - e), 0, base_rz + rad(200) * (1 - e)), None, (s, s, s * 1.08)
        return H0, (0, 0, base_rz), settle((t - fly) / (1 - fly) * 0.8), None
    if sh == "S4":
        look = rad(10) * math.sin(t * 2 * math.pi)
        return H0, (0, rad(3) * math.sin(t * 9), base_rz + look), settle(0.8 + t), None
    if sh == "S5":                               # three hops toward camera
        u = E.drift(min(1.0, max(0.0, t)), 0.8)
        p = H0.lerp(H1, u)
        hop = abs(math.sin(3 * math.pi * u))
        p = p + Vector((0, 0, 0.02 * hop))
        return p, (rad(8) * (hop - 0.5), 0, base_rz * (1 - u)), 1.0 + 0.10 * (hop - 0.4), None
    if sh == "S6":                               # alone: looks left, then right
        look = rad(38) * math.sin(t * 2 * math.pi * 0.9)
        return H1, (0, 0, look), 1.0 - 0.03 * abs(math.sin(t * 6)), None
    if sh in ("S7", "S9", "S10", "S11", "S12", "S13"):
        return H1, (0, 0, rad(20)), 1.0, None
    if sh == "S8":                               # watches the copies land beside it
        return H1, (0, 0, rad(34) * E.smooth(t * 2.5)), 1.0 + 0.04 * math.sin(t * 14) * (t > 0.2), None
    if sh in ("S14", "S15"):
        bob = 0.03 * max(0.0, math.sin(2 * math.pi * (t * 1.6))) if sh == "S15" else 0.0
        return H1 + Vector((0, 0, bob)), (0, 0, 0), 1.0 + 0.5 * bob / 0.03 * 0.08, None
    return None


def cam_state(sh, lf, n):
    """-> pos, look, lens, fstop, focus_point, roll_deg"""
    t = lf / max(1, n - 1)
    d = E.drift(min(1.2, max(-0.2, t)) if 0 <= t <= 1 else t, 0.6) if 0 <= t <= 1 else t   # extrapolate linearly in the pad
    L = lambda p, q: Vector(p).lerp(Vector(q), d)
    if sh == "S1":
        return L((1.15, -3.0, 1.38), (0.42, -1.15, 1.0)), L((-0.05, 0.1, Z + 0.3), (0.03, 0.08, Z + 0.1)), 28, 4.0, C, 0
    if sh == "S2":
        return L((-0.22, -0.40, Z + 0.20), (-0.07, -0.22, Z + 0.155)), L(C + Vector((-0.02, 0, 0.01)), C + Vector((0.02, 0, 0.0))), 40, 2.0, C, 5
    if sh == "S3":
        hp = hero_state("S3", min(max(lf, 0), n - 1), n)[0]
        return L((-0.50, -0.52, Z + 0.035), (-0.40, -0.56, Z + 0.05)), Vector(hp).lerp(Vector((-0.02, 0, Z + 0.07)), 0.45), 32, 2.4, hp, -3
    if sh == "S4":
        ang = rad(E.lerp(-30, 12, d)); r = E.lerp(0.60, 0.46, d)
        return Vector((H0.x + r * math.sin(ang), H0.y - r * math.cos(ang), Z + E.lerp(0.035, 0.068, d))), H0 + Vector((0.02, 0, 0.06)), 50, 2.0, H0 + Vector((0, -0.012, 0.06)), 0
    if sh == "S5":
        hp = hero_state("S5", min(max(lf, 0), n - 1), n)[0]
        return L((-0.06, -0.60, Z + 0.045), (-0.13, -0.86, Z + 0.06)), Vector((hp.x, hp.y, Z + 0.055)), 50, 2.0, Vector((hp.x, hp.y - 0.012, Z + 0.06)), 0
    if sh == "S6":
        return L((0.22, -0.74, Z + 0.10), (0.40, -0.92, Z + 0.58)), L(H1 + Vector((0, 0, 0.05)), H1 + Vector((0.02, 0.10, 0.0))), 35, 2.8, H1 + Vector((0, 0, 0.05)), 0
    if sh == "S7":
        return L((-0.04, -0.40, Z + 0.18), (0.04, -0.21, Z + 0.145)), L(C + Vector((0.01, 0, 0.02)), C + Vector((0.0, 0, 0.0))), 50, 2.2, C, -4
    if sh == "S8":
        x = E.lerp(-0.16, 0.30, d)
        return Vector((x, -0.80, Z + 0.05)), Vector((x + 0.03, -0.29, Z + 0.055)), 50, 2.8, Vector((x + 0.03, -0.30, Z + 0.055)), 0
    if sh == "S9":
        return L((-0.70, -0.16, Z + 0.12), (-0.56, -0.24, Z + 0.07)), Vector((-0.40, 0.06, Z + 0.07)), 50, 2.0, Vector((-0.40, 0.045, Z + 0.06)), 4
    if sh == "S10":
        return L((0.34, -0.26, Z + 0.035), (0.37, -0.18, Z + 0.10)), L((0.42, 0.14, Z + 0.07), (0.42, 0.16, Z + 0.12)), 50, 2.2, Vector((0.43, 0.185, Z + 0.10)), 0
    if sh == "S11":
        return L((0.16, -0.50, Z + 0.13), (0.26, -0.42, Z + 0.075)), Vector((0.36, -0.17, Z + 0.065)), 50, 2.2, Vector((0.36, -0.18, Z + 0.07)), -3
    if sh == "S12":
        x = E.lerp(-0.66, -0.38, d)
        return Vector((x, -0.74, Z + 0.05)), Vector((x + 0.03, -0.27, Z + 0.056)), 50, 2.8, Vector((x + 0.03, -0.285, Z + 0.056)), 0
    if sh == "S13":
        py = E.lerp(PY0, PY1, E.smooth(t))
        return Vector((E.lerp(0.80, 0.74, d), py - 0.20, Z + E.lerp(0.035, 0.06, d))), Vector((PX - 0.01, py + 0.02, Z + 0.004)), 60, 4.0, Vector((PX + 0.04, py, Z + 0.004)), 3
    if sh == "S14":
        return L((-0.12, -0.84, Z + 0.09), (0.02, -1.36, Z + 0.98)), L(H1 + Vector((0.02, 0, 0.05)), (0.0, -0.03, Z + 0.02)), 30, 4.0, L(H1, (0, -0.1, Z)), 0
    if sh == "S15":
        x = E.lerp(-0.56, 0.34, d)
        return Vector((x, -0.80, Z + E.lerp(0.18, 0.26, d))), Vector((x * 0.55, -0.06, Z + 0.035)), 35, 3.5, Vector((x * 0.6, -0.22, Z + 0.05)), 0


def pop(lf, start, dur=9):
    """0 -> 1 with overshoot, for a copy appearing at frame `start`."""
    u = (lf - start) / dur
    if u <= 0:
        return 0.0
    return min(1.25, E.overshoot(min(u, 1.0), freq=1.1, decay=4.0)) if u < 1 else 1.0


def key_rig(rig, sf, st_):
    if st_ is None:
        anim.key(rig, sf, loc=HIDE[0], rot=HIDE[1], scale=HIDE[2])
    else:
        anim.key(rig, sf, loc=st_[0], rot=st_[1], scale=st_[2])


def copies_state(sh, lf, n):
    """dict rig -> (loc, rot, scale) for every visible copy in this shot."""
    t = lf / max(1, n - 1)
    out = {}
    row_done = TL.shots.index(TL[sh]) > TL.shots.index(TL["S8"])
    if sh == "S8":
        for k, g in enumerate(ROW):
            start = 5 + 9.6 * k
            u = (lf - start) / 12
            if u <= 0:
                continue
            if u < 1:
                e = E.smooth(u)
                s = E.lerp(0.25, 1.0, e)
                out[g["rig"]] = (arc(C, g["pos"], e, 0.07), (0, 0, g["rz"] + rad(360) * (1 - e)), (s, s, s))
            else:
                out[g["rig"]] = (g["pos"], (0, 0, g["rz"]), squash_scale(settle((lf - start - 12) / 14)))
    elif row_done and sh in ("S9", "S10", "S11", "S12", "S13"):
        for g in ROW:
            out[g["rig"]] = (g["pos"], (0, 0, g["rz"]), (1, 1, 1))
    if sh == "S9":
        out[world_a] = (Vector((-0.40, 0.06, Z + 0.012 * abs(math.sin(t * 2 * math.pi)))), (0, rad(10) * math.sin(t * 2 * math.pi), rad(-28)), (1, 1, 1))
    if sh == "S10":
        out[world_b] = (Vector((0.43, 0.19, Z + 0.075 * abs(math.sin(t * math.pi * 1.5)))), (0, 0, rad(-6)), squash_scale(1.0 + 0.08 * math.sin(t * math.pi * 3)))
    if sh == "S11":
        out[world_c] = (Vector((0.36, -0.17, Z + 0.0142)), (rad(-34) * math.sin(min(1.0, t * 1.15) * math.pi), 0, rad(-14)), (1, 1, 1))
    if sh in ("S12", "S13"):
        for k, rig in enumerate(LOOKS):
            if sh == "S12":
                start = 4 + 9.6 * k
                spin = rad(360) * E.smooth((lf - start) / 16)
                out[rig] = (LINE[k] + Vector((0, 0, 0.015 * math.sin(math.pi * E.clamp01((lf - start) / 16)))), (0, 0, rad(-8) + spin), (1, 1, 1))
            else:
                out[rig] = (LINE[k], (0, 0, rad(-8)), (1, 1, 1))
    if sh in ("S14", "S15"):
        for g in GRID:
            dist = (g["pos"] - H1).length
            if sh == "S14":
                start = 0 if g in ROW else 6 + dist * 52 + g["ph"] * 4
                s = 1.0 if g in ROW else pop(lf, start)
                if s <= 0:
                    continue
                out[g["rig"]] = (g["pos"], (0, 0, g["rz"]), (s, s, s))
            else:
                w = max(0.0, math.sin(2 * math.pi * (t * 1.6 - dist * 1.3)))
                out[g["rig"]] = (g["pos"] + Vector((0, 0, 0.028 * w)), (0, 0, g["rz"]), squash_scale(1.0 + 0.07 * w))
    return out


ALL_COPIES = [g["rig"] for g in GRID] + [world_a, world_b, world_c] + LOOKS
BLINK = {("S4", 22), ("S4", 23), ("S6", 30), ("S6", 31), ("S8", 40), ("S8", 41), ("S15", 20), ("S15", 21)}
cd = cam.data
for shot in TL.shots:
    sh, n = shot.name, shot.n
    frames = shot.scene_frames(pad=True)
    active = set()
    for lf, sf in frames:
        active |= set(copies_state(sh, min(max(lf, 0), n - 1), n).keys())
    prev = None
    for lf, sf in frames:
        # hero
        hs = hero_state(sh, lf, n)
        if hs is None:
            anim.key(hero, sf, loc=HIDE[0], rot=HIDE[1], scale=HIDE[2])
        else:
            loc, rot, sq, sc = hs
            vt = vo_time(sh, lf)
            vi = int(vt * FPS) if vt is not None else -1
            talking = sh in ("S4", "S5", "S6", "S14", "S15") and 0 <= vi < len(MD["open"])
            op = MD["open"][vi] if talking else 0.0
            shp = MD["shape"][vi] if talking else 0.0
            scale = sc if sc is not None else squash_scale((sq or 1.0) + 0.03 * op)
            anim.key(hero, sf, loc=loc, rot=(rot[0] + rad(-3) * op, rot[1], rot[2]), scale=scale)
            mz = 1.0 + 2.2 * op
            anim.key(mouth, sf, loc=(m0.x, m0.y, m0.z - 0.0035 * (mz - 1) / 2), scale=(1.0 + 0.25 * shp * (op > 0.05) - 0.18 * op, 1.0, mz))
            for e in eyes:
                anim.key(e, sf, scale=(1.0, 1.0, 0.12 if (sh, lf) in BLINK else 1.0 + 0.05 * op))
        # copies: per-frame keys only for rigs that appear in this shot, two hidden keys otherwise
        cs = copies_state(sh, lf, n)
        for rig in ALL_COPIES:
            if rig in active:
                key_rig(rig, sf, cs.get(rig))
            elif lf in (-PAD, n + PAD - 1):
                key_rig(rig, sf, None)
        # rolling pencil
        if sh == "S13":
            t = lf / (n - 1)
            py = E.lerp(PY0, PY1, E.smooth(t))
            anim.key(pencil2, sf, loc=(PX, py, Z + 0.0036), rot=(0, math.pi / 2, (py - PY0) / 0.0036))
        elif lf in (-PAD, n + PAD - 1):
            after = TL.shots.index(shot) > TL.shots.index(TL["S13"])
            anim.key(pencil2, sf, loc=(PX, PY1 if after else PY0, -2.0 if after else Z + 0.0036), rot=(0, math.pi / 2, 0))
        # camera
        pos, look, lens, fstop, fpt, roll = cam_state(sh, lf, n)
        prev = anim.aim(cam, pos, look, sf, roll=rad(roll), prev=prev)
        cd.lens = lens
        cd.keyframe_insert("lens", frame=sf)
        cd.dof.aperture_fstop = fstop
        cd.dof.keyframe_insert("aperture_fstop", frame=sf)
        anim.key(focus, sf, loc=fpt)
print(f"## KEYED in {time.time() - t0:.1f}s, film frames {TL.film_frames}")

# ---------------------------------------------------------------- render
todo = TL.render_list()
if a.shots:
    keep = set(a.shots.split(","))
    todo = [(ff, sf) for s in TL.shots if s.name in keep for ff, sf in [(s.film_start + lf, s2) for lf, s2 in s.scene_frames()]]
if a.probe:
    pick = []
    for s in TL.shots:
        if a.shots and s.name not in a.shots.split(","):
            continue
        for k in range(a.probe):
            lf = round((s.n - 1) * (k + 0.5) / a.probe) if a.probe > 1 else s.n // 2
            pick.append((s.film_start + lf, s.scene_start + lf))
    todo = pick
if a.mod:
    todo = [x for i, x in enumerate(todo) if i % a.mod[1] == a.mod[0]]
os.makedirs(a.out, exist_ok=True)
print(f"## RENDER {len(todo)} frames preset={a.preset} device={a.device}", flush=True)
for ff, sf in todo:
    out = os.path.join(a.out, f"{ff:04d}.png")
    if os.path.exists(out) and os.path.getsize(out) > 1000:
        continue
    tf = time.time()
    scene.frame_set(sf)
    scene.render.filepath = out + ".tmp.png"
    bpy.ops.render.render(write_still=True)
    os.replace(out + ".tmp.png", out)
    print(f"## FRAME {ff} {time.time() - tf:.1f}s", flush=True)
print("## FILM_DONE", flush=True)
