"""Being Made — a spec ad for Claude, by Valid. A small orange agent is built, note by note; she wants somewhere to go, then company.
blender -b --factory-startup --python-exit-code 1 --python projects/claude-made/film.py -- --preset look --device GPU --out DIR
       [--mod K N] [--probe N] [--shots A,B] [--pass clay|wire] [--dump F] [--force]
Every animated value is a closed-form function of the film frame. Deterministic: no hash(), no unseeded randomness.
"""
import argparse, json, math, os, random, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import bpy
from mathutils import Vector
from studio import core, materials as M, props, mascot, lights, cameras, render, anim, checks, furniture as F, easing as E
from studio.clock import Timeline, PAD

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--preset", default="tiny"); ap.add_argument("--device", default="CPU"); ap.add_argument("--out", required=True)
ap.add_argument("--probe", type=int, default=0); ap.add_argument("--shots", default=None); ap.add_argument("--mod", nargs=2, type=int, default=None)
ap.add_argument("--pass", dest="rpass", default="beauty", choices=["beauty", "clay", "wire"])
ap.add_argument("--dump", default=None); ap.add_argument("--force", action="store_true"); ap.add_argument("--frames", default=None)
ap.add_argument("--events", default=None, help="write sound events (film frames) as JSON and exit")
a = ap.parse_args(argv)
t0 = time.time()
FPS, rad, PI = 24, math.radians, math.pi

# ---------------------------------------------------------------- story clock
SH = [("S1", 72), ("S2", 60), ("S3a", 60), ("S3b", 60), ("S4a", 52), ("S4b", 44), ("S5a", 52), ("S5b", 72),
      ("S6a", 56), ("S6b", 64), ("S6c", 56), ("S7", 70)]
TL = Timeline(SH, FPS)
IDX = {n: i for i, (n, _) in enumerate(SH)}
F0 = {s.name: s.film_start for s in TL.shots}
POST = {"code": 8, "thread": 124, "claude_card": 72, "spec_card": 96}          # 2D tail, assembled in post
LAYERS = {"clay": (52, 59), "wire": (60, 69)}                                   # S7 local frames replaced by passes in post
# notes on screen (film frames): typed note, Claude's reply streaming, fade out
NOTES = [
    dict(id="N1", note="a small orange agent. alone on a desk. 3 AM.", type=(2, 26), reply=(24, 64), out=(100, 112)),
    dict(id="N2", note="give her somewhere to go. make it warm.", type=(F0["S3a"], F0["S3a"] + 18), reply=(F0["S3a"] + 16, F0["S3a"] + 46),
         out=(F0["S3b"] + 44, F0["S3b"] + 56)),
    dict(id="N3", note="she's shaking.", type=(F0["S4a"] + 12, F0["S4a"] + 20), reply=(F0["S4a"] + 28, F0["S4a"] + 50),
         out=(F0["S4b"] + 32, F0["S4b"] + 44)),
    dict(id="N4", note="she needs a team.", type=(F0["S6a"] + 2, F0["S6a"] + 12), reply=(F0["S6a"] + 10, F0["S6a"] + 44),
         out=(F0["S6b"] + 50, F0["S6b"] + 62)),
]
SFX = [(2, "typing", 0.35), (F0["S3a"], "typing", 0.35), (F0["S4a"] + 12, "typing", 0.3), (F0["S6a"] + 2, "typing", 0.3),
       (F0["S4a"] + 6, "glitch", 0.35), (F0["S4b"], "fixed", 0.4), (F0["S7"] + 50, "whoosh", 0.4)]
if a.dump:
    json.dump({"fps": FPS, "film_frames": TL.film_frames, "post": POST, "layers": LAYERS, "notes": NOTES,
               "shots": [{"name": s.name, "n": s.n, "film_start": s.film_start} for s in TL.shots]}, open(a.dump, "w"), indent=1)
    print("## DUMP", TL.film_frames, F0)
    sys.exit(0)

# ---------------------------------------------------------------- the world: a desk being built in a void
core.reset_scene()
F._M.clear()
DZ = 0.74
LEG = mascot.LEG
walnut = M.pbr_texture("MAT_plank_walnut", "american_walnut_veneer", size_m=0.9, tint="#8A5A3C", value=1.1, rough_mul=0.7, coat=0.25)
PX = [-0.7 + 0.2 * k for k in range(7)]                     # plank centres along x; the desk ends at x = 0.6
planks = [core.box(f"ENV_plank{k}", (0.198, 0.75, 0.026), (x, 0, DZ - 0.013), walnut, bevel=0.003) for k, x in enumerate(PX)]
EDGE = 0.6
wire_m = M.principled("MAT_ghost_wire", "#8C99A6", 0.6, emission="#9FB0C2", emission_strength=1.4)
ghosts = []
for k in range(4):                                           # the unfinished part of the world: the same planks, not built yet
    g = core.box(f"ENV_ghost{k}", (0.198, 0.75, 0.026), (EDGE + 0.1 + 0.2 * k, 0, DZ - 0.013), wire_m)
    ghosts.append(g)
for sx in (-1, 1):
    ghosts.append(core.box(f"ENV_ghost_leg{sx}", (0.04, 0.04, 0.70), (EDGE + 0.62, sx * 0.31, DZ - 0.38), wire_m))
for g in ghosts:
    w = g.modifiers.new("wire", "WIREFRAME"); w.thickness = 0.0016; w.use_replace = True
# monitor at the back, showing the conversation
F.monitor("mon", (-0.30, 0.24, DZ), 0.0, width=0.62)
mon = bpy.data.objects["PRP_mon"]
SW, SHH = 0.60, 0.60 * 0.58 - 0.02
SY = 0.24 - 0.0135 - 0.0016
ZC = 0.13 + 0.62 * 0.58 / 2
thread_img = os.path.join(HERE, "screens", "states", "thread_end.png")
scr_m = M.screen_emissive("MAT_thread", thread_img, 1.3)
for n_ in scr_m.node_tree.nodes:                            # matte glass: no lamp hotspot over the conversation
    if n_.type == "BSDF_PRINCIPLED":
        n_.inputs["Roughness"].default_value = 0.55
scr = core.plane("PRP_mon_ui", SW, SHH, (0, -0.0151, ZC), scr_m, parent=mon)
scr.rotation_euler.x = PI / 2
# keyboard, mug, lamp
kb = core.empty("PRP_keyboard", (-0.22, -0.02, DZ))
core.box("PRP_kb_base", (0.37, 0.125, 0.012), (0, 0, 0.006), M.principled("MAT_kb", "#2A2B2E", 0.45, metallic=0.6), bevel=0.003, parent=kb)
for r_ in range(5):
    core.box(f"PRP_kb_row{r_}", (0.345, 0.0175, 0.004), (0, (2 - r_) * 0.0222, 0.014), M.principled("MAT_keys", "#101012", 0.5), bevel=0.0012, parent=kb)
mug = props.mug((0.36, 0.20, DZ), color="#E9E2D3")
mug.rotation_euler.z = rad(200)
lamp = core.empty("PRP_lamp", (-0.80, 0.20, DZ))
lm = M.principled("MAT_lamp", "#C9A227", 0.35, metallic=0.9)
core.cylinder("PRP_lamp_base", 0.07, 0.015, (0, 0, 0), lm, bevel=0.003, origin_bottom=True, parent=lamp)
core.cylinder("PRP_lamp_stem", 0.008, 0.36, (0, 0, 0.015), lm, origin_bottom=True, parent=lamp)
shade = core.cylinder("PRP_lamp_shade", 0.085, 0.09, (0.07, -0.06, 0.39), lm, radius_top=0.03, segments=40, cap=False, parent=lamp)
shade.rotation_euler = (rad(-28), rad(38), 0)
core.cylinder("PRP_lamp_bulb", 0.022, 0.03, (0.08, -0.07, 0.375), M.principled("MAT_bulb", "#FFD9A0", 0.3, emission="#FFC98A", emission_strength=12), parent=lamp)
DROPS = {"lamp": (lamp, F0["S3a"] + 18), "kb": (kb, F0["S3b"] + 6), "mon": (mon, F0["S3b"] + 18), "mug": (mug, F0["S3b"] + 32)}
REST = {k: o.location.copy() for k, (o, _) in DROPS.items()}

# light: a cool soft top in the void; the lamp brings warmth when it lands; a cool fill from the unfinished side
cool = lights.area("LGT_cool_top", (-0.3, -0.35, DZ + 0.75), (0.0, 0.0, DZ), energy=14, size=0.9, color=(0.62, 0.74, 1.0))
bulb = lights.area("LGT_lamp_bulb", (-0.73, 0.14, DZ + 0.37), (-0.1, -0.1, DZ), energy=0.0, size=0.06, color=(1.0, 0.70, 0.42))
warm = lights.area("LGT_warm_key", (-0.50, -0.05, DZ + 0.45), (0.35, -0.05, DZ), energy=0.0, size=0.35, color=(1.0, 0.70, 0.42))
fill = lights.area("LGT_void_fill", (1.15, -0.35, DZ + 0.30), (0.5, 0.0, DZ + 0.03), energy=5.0, size=0.6, color=(0.62, 0.74, 1.0))
w = bpy.data.worlds.new("WORLD_void"); bpy.context.scene.world = w
bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs[0].default_value = (0.006, 0.008, 0.013, 1); bg.inputs[1].default_value = 1.0

# ---------------------------------------------------------------- the cast, built piece by piece
ORDER = ("leg", "body", "nub", "eye", "lens", "rim", "bar", "bridge", "temple", "mouth", "cap", "board", "brim", "band", "crown", "hat")


def pieces(root):
    """Direct parts of an agent in build order: legs, body, nubs, features, hat last."""
    body = bpy.data.objects[root["body"]]
    parts = [o for o in root.children if o != body] + list(body.children)

    def rank(o):
        n = o.name.lower()
        return next((i for i, k in enumerate(ORDER) if f"_{k}" in n), len(ORDER))
    return sorted(parts, key=lambda o: (rank(o), o.name))


SNAPS = []                                                   # (piece, start film frame, rest loc, rest rot, offset)


def snap(piece, start):
    rnd = random.Random(len(SNAPS) * 7919 + 17)
    off = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(0.6, 1.2))).normalized() * rnd.uniform(0.035, 0.06)
    SNAPS.append((piece, start, piece.location.copy(), piece.rotation_euler.copy(), off))


lead = mascot.agent("lead", (0, 0, DZ), "plain")
for i, piece in enumerate(pieces(lead)):
    snap(piece, start=4 + 6 * i)
SPOT = {"prof": Vector((0.53, -0.15, DZ)), "cool": Vector((0.53, 0.085, DZ)), "captain": Vector((0.49, 0.19, DZ))}
BUILD = {"prof": (F0["S6a"] + 8, 3), "cool": (F0["S6b"] + 2, 2), "captain": (F0["S6b"] + 18, 2.4)}
team = []
for kind in ("prof", "cool", "captain"):
    team.append(mascot.agent(kind, SPOT[kind], kind))
for t_ in team:
    st, gap = BUILD[t_["kind"]]
    for i, piece in enumerate(pieces(t_)):
        snap(piece, start=int(st + gap * i))
CAST = [lead] + team
BODY = {r["kind"]: bpy.data.objects[r["body"]] for r in CAST}
LEGS = {r["kind"]: [bpy.data.objects[n] for n in r["legs"]] for r in CAST}
LEG0 = {k: [o.location.copy() for o in v] for k, v in LEGS.items()}
EYES = {r["kind"]: [bpy.data.objects[n] for n in r["eyes"]] for r in CAST}
PH = {"plain": 0, "prof": 3, "cool": 5, "captain": 8}        # fixed per-agent phase; never hash(): it changes per process


def shot_of(film):
    for s in TL.shots:
        if s.film_start <= film < s.film_start + s.n:
            return s
    return TL.shots[-1]


# ---------------------------------------------------------------- the lead's path
P0 = Vector((-0.68, -0.06, DZ + 0.11))
LAND = Vector((-0.68, -0.06, DZ))
Y = -0.06
SEAT = Vector((0.565, -0.02, DZ - LEG))
STAND = Vector((0.55, -0.03, DZ))
XRUN = {"S3a": (-0.68, -0.22), "S3b": (-0.22, 0.18), "S4a": (0.18, 0.36), "S5a": (0.36, 0.555)}


def lead_x(sh, cl, n):
    if sh not in XRUN:
        return None
    x0, x1 = XRUN[sh]
    t = cl / (n - 1)
    if sh == "S3a":                                          # from standing to a run: accelerate over the first 30 %
        u = (t * t / 0.6 if t < 0.3 else 0.15 + (t - 0.3)) / 0.85
        return E.lerp(x0, x1, u)
    if sh == "S4a":
        return E.lerp(x0, x1, E.ease_out(min(cl / 24, 1.0), 2))
    if sh == "S5a":
        return E.lerp(x0, x1, E.ease_out(min(cl / 40, 1.0), 2))
    return E.lerp(x0, x1, t)


def lead_film_x(film):
    s = shot_of(film)
    x = lead_x(s.name, film - s.film_start, s.n)
    if x is not None:
        return x
    return -0.68 if IDX[s.name] < IDX["S3a"] else 0.555


def first_frame_she_reaches(k):
    if k == 0:
        return F0["S2"] + 2
    return next(f for f in range(F0["S3a"], F0["S5a"] + 52) if lead_film_x(f) >= PX[k] - 0.30)


for k, plank in enumerate(planks):
    plank["arrive"] = first_frame_she_reaches(k)
ARRIVE = [p["arrive"] for p in planks]


def jitter_on(film):
    return F0["S4a"] + 6 <= film < F0["S4b"]


def lead_pose(sh, cl, n, film):
    """-> root loc, yaw, body lean, body roll, squash v, eye z scale, leg lift amount, sit 0..1"""
    loc, yaw, lean, roll, v, eye, run, sit = LAND.copy(), 0.0, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0
    if sh == "S1":
        loc = P0 + Vector((0, 0, 0.006 * math.sin(film * 0.12)))
        yaw = rad(E.lerp(35, -8, E.smooth(cl / (n - 1))))
        eye = 0.12 if cl < 62 else 1.0                       # eyes open once she is whole
    elif sh == "S2":
        u = E.ease_in(min(cl / 10, 1.0), 2)
        loc = P0.lerp(LAND, u)
        v = 1.0 - 0.22 * math.sin(PI * E.clamp01((cl - 10) / 8)) if cl >= 10 else 1.0
        lean = rad(16) * E.smooth((cl - 14) / 8) * (1 - E.smooth((cl - 30) / 8)) - rad(10) * E.smooth((cl - 32) / 8)
        yaw = rad(-8) + rad(10) * E.smooth((cl - 40) / 12)
        eye = 0.12 if cl in (22, 23, 50, 51) else 1.0
    elif sh in XRUN:
        x = lead_x(sh, cl, n)
        loc = Vector((x, Y, DZ))
        yaw = PI / 2
        run = 1.0
        if sh == "S4a" and cl >= 22:
            run = max(0.0, 1 - (cl - 22) / 4)
            yaw = mix(PI / 2, rad(10), E.smooth((cl - 26) / 10))
        if sh == "S5a" and cl >= 38:
            run = max(0.0, 1 - (cl - 38) / 4); lean = rad(14) * E.smooth((cl - 40) / 10)
        loc.z += 0.006 * abs(math.sin(film * 0.8)) * run
    elif sh == "S4b":
        loc = Vector((0.36, Y, DZ))
        yaw = rad(10) - rad(14) * E.smooth((cl - 6) / 10)
        v = 1.0 - 0.06 * math.sin(PI * E.clamp01((cl - 4) / 14))          # a relieved exhale
        eye = 0.12 if cl in (20, 21) else 1.0
    elif sh == "S5b":
        st = E.smooth((cl - 24) / 20)
        loc = Vector((0.555, Y, DZ)).lerp(SEAT, st)
        yaw = PI / 2
        lean = rad(14) * (1 - E.smooth(cl / 16)) - rad(4) * st
        sit = st
        v = 1.0 - 0.03 * math.sin(PI * E.clamp01((cl - 44) / 24))
    elif sh == "S6a":
        loc = SEAT.copy(); sit = 1.0
        yaw = mix(PI / 2, face(SEAT, SPOT["prof"]), E.smooth((cl - 10) / 14))
        eye = 0.12 if cl in (40, 41) else 1.0
    elif sh == "S6b":
        up = E.smooth(cl / 14)
        loc = SEAT.lerp(STAND, up); sit = 1 - up
        yaw = mix(face(SEAT, SPOT["prof"]), face(STAND, SPOT["captain"]), E.smooth((cl - 16) / 20))
        run = 0.6 * math.sin(PI * E.clamp01((cl - 6) / 16))
    elif sh == "S6c":
        loc = STAND.copy()
        yaw = mix(face(STAND, SPOT["captain"]), PI / 2, E.smooth((cl - 14) / 14))
        eye = 0.12 if cl in (44, 45) else 1.0
    else:                                                     # S7
        loc = STAND.copy(); yaw = PI / 2
        lean = -rad(8) * E.smooth(cl / 40)                     # looks up as the camera rises
    v *= 1.0 + 0.012 * math.sin(film * 0.21)
    return loc, yaw, lean, roll, v, eye, run, sit


def team_pose(kind, sh, cl, film):
    """-> yaw, lean, v (None while not built yet)."""
    i = IDX[sh]
    if i < IDX["S6a"]:
        return None
    p = SPOT[kind]
    yaw = face(p, STAND if i >= IDX["S6b"] else SEAT)
    lean = 0.0
    if sh == "S6c":
        k0 = {"prof": 8, "cool": 12, "captain": 16}[kind]
        yaw = mix(yaw, PI / 2, E.smooth((cl - k0) / 12))
    elif sh == "S7":
        yaw = PI / 2; lean = -rad(8) * E.smooth(cl / 40)
    v = 1.0 + 0.012 * math.sin(film * 0.21 + PH[kind])
    return yaw, lean, v


def face(p, t):
    d = Vector(t) - Vector(p)
    return math.atan2(d.x, -d.y)


def mix(a0, a1, k):
    dlt = (a1 - a0 + PI) % (2 * PI) - PI
    return a0 + dlt * k


# ---------------------------------------------------------------- cameras
def cam_state(sh, lf, n):
    t = lf / max(1, n - 1)
    d = E.drift(t, 0.6) if 0 <= t <= 1 else t
    L = lambda p, q: Vector(p).lerp(Vector(q), d)
    z = lambda x, y, h: Vector((x, y, DZ + h))
    hx = lead_film_x(F0[sh] + min(max(lf, 0), n - 1)) if sh in XRUN else None
    if sh == "S1":      # mid-air, orbiting the agent as she is built
        ang = rad(E.lerp(-48, 14, E.smooth(t))); r = E.lerp(0.19, 0.17, t)
        c = P0 + Vector((0, 0, 0.04))
        return c + Vector((r * math.sin(ang), -r * math.cos(ang), 0.015 + 0.02 * (1 - t))), c - Vector((0, 0, 0.012)), 45, 2.8, c, E.lerp(-4, 0, t)
    if sh == "S2":      # low and close as she lands, looks down, looks up
        c = LAND + Vector((0, 0, 0.04))
        return L(LAND + Vector((0.05, -0.24, 0.03)), LAND + Vector((0.02, -0.19, 0.036))), c + Vector((0, 0, 0.01)), 60, 2.8, c, 0
    if sh == "S3a":     # tracking her run, planks arriving ahead of her
        return Vector((hx + 0.13, -0.29, DZ + 0.065)), Vector((hx + 0.06, Y, DZ + 0.035)), 45, 2.8, Vector((hx, Y, DZ + 0.035)), 0
    if sh == "S3b":     # crane up: the desk assembles on the beat
        return L(z(0.22, -0.95, 0.20), z(0.18, -0.90, 0.36)), L(z(-0.10, 0.02, 0.10), z(-0.08, 0.04, 0.12)), 32, 4.0, z(-0.05, 0.0, 0.05), 0
    if sh == "S4a":     # close, travelling with her: she starts to shake
        return Vector((hx + 0.10, -0.33, DZ + 0.05)), Vector((hx + 0.01, Y, DZ + 0.04)), 50, 2.8, Vector((hx, Y, DZ + 0.04)), 0
    if sh == "S4b":     # fixed: push in on her face
        c = Vector((0.36, Y, DZ + 0.047))
        return L(c + Vector((0.05, -0.30, 0.006)), c + Vector((0.03, -0.25, 0.006))), c, 60, 2.8, c, 0
    if sh == "S5a":     # behind her, low: the edge and the unfinished world ahead
        return Vector((hx - 0.20, Y - 0.07, DZ + 0.05)), Vector((0.80, Y + 0.02, DZ + 0.02)), 32, 4.0, Vector((hx + 0.05, Y, DZ + 0.03)), 0
    if sh == "S5b":     # from the unfinished side, looking back at her small at the edge
        c = SEAT + Vector((0, 0, 0.05))
        return L(z(1.08, -0.30, 0.03), z(1.00, -0.24, 0.05)), L(c + Vector((0.02, 0, 0)), c), 50, 2.8, c, 0
    if sh == "S6a":     # close beside her: the first teammate assembles
        m = (SEAT + SPOT["prof"]) / 2 + Vector((0, 0, 0.045))
        return L(z(0.84, -0.40, 0.06), z(0.80, -0.36, 0.065)), m, 40, 2.8, m, 0
    if sh == "S6b":     # orbit the group as two more build
        m = Vector((0.52, 0.02, DZ + 0.04)); ang = rad(E.lerp(-50, 8, d)); r = E.lerp(0.40, 0.36, d)
        return m + Vector((r * math.cos(ang), r * math.sin(ang), 0.05)), m, 40, 2.8, m, 0
    if sh == "S6c":     # the best frame: all four turn to us under the warm lamp
        m = Vector((0.51, 0.02, DZ + 0.042))
        return L(z(1.10, -0.03, 0.04), z(1.02, -0.02, 0.045)), m, 40, 2.8, Vector((0.53, -0.03, DZ + 0.045)), 0
    if sh == "S7":      # pull back and rise: the whole world, floating; then the picture drops through its layers (post)
        e1 = E.smooth(E.clamp01(lf / 52))
        p_wide, l_wide = z(0.95, -1.10, 0.44), z(0.02, 0.04, 0.10)
        pos = z(1.02, -0.02, 0.045).lerp(p_wide, e1) + Vector((0.0, -0.0012, 0.0006)) * max(0, lf - 52)
        look = Vector((0.51, 0.02, DZ + 0.042)).lerp(l_wide, e1)
        return pos, look, E.lerp(40, 32, e1), E.lerp(2.8, 5.6, e1), look, 0


# ---------------------------------------------------------------- keying
scene = render.setup(a.preset, exposure=1.0, look="AgX - Punchy", motion_blur=True, device=a.device)
cam = cameras.camera("CAM_made", (0, -1, 1), (0, 0, 0.8), 50, 2.8, (0, 0, 0.8))
focus = bpy.data.objects[cam["focus_empty"]]
scene.camera = cam
anim.begin(1, TL.scene_end + PAD, FPS)
cd = cam.data


def scene_frame(film):
    s = shot_of(film)
    return s.scene_start + (film - s.film_start)


# parts snap into place: hidden before, an overshooting arrival over 8 frames, at rest after
for piece, st, rl, rr, off in SNAPS:
    anim.key(piece, 1, loc=rl + off, scale=(0, 0, 0))
    for f in range(st - 1, st + 9):
        u = (f - st) / 8
        e = E.overshoot(E.clamp01(u), amp=0.18) if u > 0 else 0.0
        s_ = max(0.0, min(1.0, u * 2.2)) if u > 0 else 0.0
        anim.key(piece, scene_frame(f), loc=rl + off * (1 - e), scale=(s_, s_, s_))
    anim.key(piece, scene_frame(st + 9), loc=rl, scale=(1, 1, 1))
# planks slide up into place as she comes; dropped props land on the beat
for plank, f0 in zip(planks, ARRIVE):
    base = plank.location.copy()
    anim.key(plank, 1, loc=base + Vector((0, 0, -0.30)), rot=(rad(-25), 0, 0), scale=(0, 0, 0))
    for f in range(f0 - 1, f0 + 11):
        u = E.clamp01((f - f0) / 9)
        e = E.overshoot(u, amp=0.12) if u > 0 else 0.0
        anim.key(plank, scene_frame(f), loc=base + Vector((0, 0, -0.30 * (1 - e))), rot=(rad(-25) * (1 - e), 0, 0), scale=(1, 1, 1) if f >= f0 else (0, 0, 0))
for k_, (o, f0) in DROPS.items():
    base = REST[k_]
    anim.key(o, 1, loc=base + Vector((0, 0, 0.6)), scale=(0, 0, 0))
    for f in range(f0 - 1, f0 + 13):
        u = E.clamp01((f - f0) / 8)
        hgt = 0.6 * (1 - u) ** 2 + (0.012 * abs(math.sin((f - f0 - 8) * 0.9)) * math.exp(-(f - f0 - 8) / 2.5) if f > f0 + 8 else 0)
        anim.key(o, scene_frame(f), loc=base + Vector((0, 0, hgt)), scale=(1, 1, 1) if f >= f0 else (0, 0, 0))
LAMP_ON = DROPS["lamp"][1] + 12
if a.events:
    ev = [(st, "clack", 0.30 if p_.name.startswith("HERO_lead") or "lead" in p_.name else 0.22) for p_, st, *_ in SNAPS]
    ev += [(f0, "plank", 0.35) for f0 in ARRIVE] + [(f0 + 8, "thud", 0.30) for _, f0 in DROPS.values()] + [(LAMP_ON, "lampon", 0.45)]
    ev += [(f, n, g) for f, n, g in SFX]
    json.dump(sorted([{"film_frame": int(f), "sfx": n, "gain": g} for f, n, g in ev], key=lambda e: e["film_frame"]), open(a.events, "w"), indent=0)
    print("## EVENTS", len(ev)); sys.exit(0)
for s in TL.shots:
    prev = None
    for lf, sf in s.scene_frames(pad=True):
        cl = min(max(lf, 0), s.n - 1)
        film = s.film_start + cl
        loc, yaw, lean, roll, v, eye, run, sit = lead_pose(s.name, cl, s.n, film)
        jit = jitter_on(film)
        if jit:                                                # the bug, reproduced on purpose: each frame a different pose
            r = random.Random(film * 131 + 7)
            loc = loc + Vector((r.uniform(-0.004, 0.004), r.uniform(-0.004, 0.004), r.uniform(0, 0.005)))
            lean += rad(r.uniform(-7, 7)); roll += rad(r.uniform(-7, 7)); yaw += rad(r.uniform(-9, 9)); eye *= r.uniform(0.5, 1.2)
        anim.key(lead, sf, loc=loc, rot=(0, 0, yaw))
        k = 1 / v ** 0.5
        anim.key(BODY["plain"], sf, rot=(lean, roll, 0), scale=(k, k, v))
        for j, (lg, l0) in enumerate(zip(LEGS["plain"], LEG0["plain"])):
            lift = 0.007 * run * max(0.0, math.sin(film * 1.6 + j * PI / 2))
            if sit > 0:                                       # sitting at the edge: legs swing forward over it
                anim.key(lg, sf, loc=(l0.x, l0.y - 0.034 * sit, l0.z + 0.004 * sit), rot=(rad(-80) * sit, 0, 0))
            else:
                anim.key(lg, sf, loc=(l0.x, l0.y, l0.z + lift), rot=(0, 0, 0))
        for e_ in EYES["plain"]:
            anim.key(e_, sf, scale=(1, 1, eye))
        for t_ in team:
            kind = t_["kind"]
            tp = team_pose(kind, s.name, cl, film)
            if tp is None:
                continue
            ty, tl_, tv = tp
            anim.key(t_, sf, loc=SPOT[kind], rot=(0, 0, ty))
            kk = 1 / tv ** 0.5
            anim.key(BODY[kind], sf, rot=(tl_, 0, 0), scale=(kk, kk, tv))
            blink = film % (71 + 7 * (PH[kind] % 5)) in (0, 1)
            for e_ in EYES[kind]:
                anim.key(e_, sf, scale=(1, 1, 0.12 if blink else 1.0))
        on = E.smooth((film - LAMP_ON) / 14)
        bulb.data.energy = 6.0 * on
        warm.data.energy = 26.0 * on
        cool.data.energy = E.lerp(14, 6, on)
        for L_ in (bulb, warm, cool):
            L_.data.keyframe_insert("energy", frame=sf)
        pos, look, lens, fstop, fpt, rl_ = cam_state(s.name, lf, s.n)
        anim.aim(cam, pos, look, sf, roll=rad(rl_))
        if prev is not None:                                  # unwrap each euler axis: a +180/-180 flip would be a full spin in one frame
            for ax in range(3):
                while cam.rotation_euler[ax] - prev[ax] > PI:
                    cam.rotation_euler[ax] -= 2 * PI
                while cam.rotation_euler[ax] - prev[ax] < -PI:
                    cam.rotation_euler[ax] += 2 * PI
            cam.keyframe_insert("rotation_euler", frame=sf)
        prev = tuple(cam.rotation_euler)
        cd.lens = lens; cd.keyframe_insert("lens", frame=sf)
        cd.dof.aperture_fstop = fstop; cd.dof.keyframe_insert("aperture_fstop", frame=sf)
        anim.key(focus, sf, loc=fpt)
print(f"## KEYED {time.time() - t0:.1f}s film_frames={TL.film_frames} ({TL.film_frames / FPS:.1f}s) planks={ARRIVE}")
bad = []
for s in TL.shots:                                            # scripted checks: no camera spin within a shot; one cast only
    for lf, sf in s.scene_frames(pad=True)[1:]:
        scene.frame_set(sf - 1); r0 = tuple(cam.rotation_euler); scene.frame_set(sf); r1 = tuple(cam.rotation_euler)
        if max(abs(x - y) for x, y in zip(r0, r1)) > rad(20):
            bad.append((s.name, lf))
print("## CAMERA_JUMPS", bad, "RIGS", len([o for o in bpy.data.objects if o.name.startswith("RIG_") and o.name.count("_") == 1]),
      "MISSING", checks.missing_images())

# ---------------------------------------------------------------- layer passes for the reveal
if a.rpass == "clay":
    clay = M.principled("MAT_clay", "#8E8A84", 0.7)
    for o in bpy.data.objects:
        if o.type == "MESH" and not o.name.startswith("ENV_ghost"):
            o.data.materials.clear(); o.data.materials.append(clay)
            for slot in o.material_slots:
                slot.material = clay
    for L_ in (bulb, warm):
        L_.data.color = (1, 1, 1)
elif a.rpass == "wire":
    wm = M.principled("MAT_wire", "#000000", 1.0, emission="#E8D9C4", emission_strength=1.6)
    for o in bpy.data.objects:
        if o.type == "MESH":
            if not o.name.startswith("ENV_ghost"):
                w_ = o.modifiers.new("wire", "WIREFRAME"); w_.thickness = 0.0012; w_.use_replace = True
            o.data.materials.clear(); o.data.materials.append(wm)
    for o in bpy.data.objects:
        if o.type == "LIGHT":
            o.data.energy = 0; o.data.keyframe_insert("energy", frame=1)
            if o.data.animation_data:
                o.data.animation_data_clear()
            o.data.energy = 0
    bg.inputs[0].default_value = (0.0, 0.0, 0.0, 1)

# ---------------------------------------------------------------- render
todo = TL.render_list()
keep = set(a.shots.split(",")) if a.shots else None
if a.rpass != "beauty":
    s = TL["S7"]; lo, hi = LAYERS[a.rpass]
    todo = [(s.film_start + lf, s.scene_start + lf) for lf in range(lo, hi + 1)]
elif a.probe:
    todo = [(s.film_start + lf, s.scene_start + lf) for s in TL.shots if not keep or s.name in keep
            for lf in [round((s.n - 1) * (k + 0.5) / a.probe) for k in range(a.probe)]]
elif keep:
    todo = [(s.film_start + lf, sf) for s in TL.shots if s.name in keep for lf, sf in s.scene_frames()]
if a.frames:
    want = {int(x) for x in a.frames.split(",")}
    todo = [(ff, sf) for ff, sf in TL.render_list() if ff in want]
if a.mod:
    todo = [x for i, x in enumerate(todo) if i % a.mod[1] == a.mod[0]]
os.makedirs(a.out, exist_ok=True)
print(f"## RENDER {len(todo)} frames preset={a.preset} device={a.device} pass={a.rpass}", flush=True)
for ff, sf in todo:
    out = os.path.join(a.out, f"{ff:04d}.png")
    if os.path.exists(out) and os.path.getsize(out) > 1000 and not a.force:
        continue
    tf = time.time()
    scene.frame_set(sf)
    scene.render.filepath = out + ".tmp.png"
    bpy.ops.render.render(write_still=True)
    os.replace(out + ".tmp.png", out)
    print(f"## FRAME {ff} {time.time() - tf:.1f}s", flush=True)
print("## FILM_DONE", flush=True)
