"""No Shortcuts (cutdown) — a spec ad for Claude, by Valid. Vertical 9:16.
Blender's house rule is NO VIDEO MODELS. ChatGPT sprints ahead with a tower of boxes and drops it, Grok makes it "edgy",
Claude has read the brief, makes a plan, brings a crew of sub-agents, checks every step, fixes a real bug, shares the credit.
blender -b --factory-startup --python-exit-code 1 --python projects/no-shortcuts/film.py -- --preset look --device GPU --out DIR
       [--mod K N] [--probe N] [--shots A,B] [--frames a,b] [--dump F] [--force] [--keep-seq] [--check]
Deterministic: no hash(), no unseeded randomness (several render processes must agree frame for frame).
--check: before rendering, sample the film and fail if a camera or a character is inside anything, or a shot's subject
         leaves the vertical frame.
"""
import argparse, json, math, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import bpy, bmesh
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
from studio import core, materials as M, props, mascot, rivals, toon as T, lights, cameras, render, anim, checks, screens, furniture as F, easing as E
from studio.clock import Timeline, PAD

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--preset", default="tiny"); ap.add_argument("--device", default="CPU"); ap.add_argument("--out", required=True)
ap.add_argument("--probe", type=int, default=0); ap.add_argument("--shots", default=None); ap.add_argument("--mod", nargs=2, type=int, default=None)
ap.add_argument("--frames", default=None); ap.add_argument("--dump", default=None); ap.add_argument("--force", action="store_true")
ap.add_argument("--keep-seq", action="store_true"); ap.add_argument("--check", action="store_true")
ap.add_argument("--aspect", default="v", choices=["v", "h"], help="v: 1080x1920 (9:16), h: 1920x1080 (16:9), each framed for itself")
a = ap.parse_args(argv)
RES = (1080, 1920) if a.aspect == "v" else (1920, 1080)
t0 = time.time()
FPS, rad, PI = 24, math.radians, math.pi
SCRIPT = json.load(open(os.path.join(HERE, "script.json")))
WHO = {l["id"]: l["who"] for l in SCRIPT["lines"]}
MOUTH = {l["id"]: json.load(open(os.path.join(HERE, "audio", "lines", l["id"] + "_mouth.json"))) for l in SCRIPT["lines"]}
for _d in MOUTH.values():                                    # smooth the speech envelope: it drives bodies, it must not rattle them
    o = _d["open"]; _d["open"] = [sum(o[max(0, k - 2):k + 3]) / len(o[max(0, k - 2):k + 3]) for k in range(len(o))]
LEN = {k: len(v["open"]) for k, v in MOUTH.items()}

# ---------------------------------------------------------------- story clock: shots are built around the lines
# (name, head frames, [line ids], gap between lines, tail frames)
BEATS = [("S01", 12, ["L01"], 0, 6),                      # Blender slams the sign
         ("S02", 10, ["L02"], 0, 4),                      # ChatGPT rushes in with a tower of boxes: "Nailed it."
         ("S03", 2, ["L03"], 0, 4),                       # Blender: "I haven't briefed you."
         ("S04", 2, ["L04"], 0, 2),                       # ChatGPT: "...I'll fix it in post."
         ("S05", 0, [], 0, 26),                           # the tower collapses
         ("S06", 4, ["L05"], 0, 18),                      # "...I'll be outside." and he walks off, a box on his head
         ("S07", 12, ["L06"], 0, 4),                      # Grok drops in
         ("S08", 0, [], 0, 30),                           # the camera spin
         ("S09", 4, ["L07"], 0, 6),                       # Blender, dizzy: "That's nausea. Different genre."
         ("S10", 8, ["L08"], 0, 6),                       # Claude, beside the brief: "I read your brief."
         ("S11", 2, ["L09"], 0, 6),                       # Blender: "...By choice?"
         ("S12", 0, [], 0, 28),                           # Claude nods; Blender composes himself
         ("S13", 2, ["L10"], 0, 2),                       # Claude: "First, a plan."
         ("S14", 2, ["L11"], 0, 14),                      # ChatGPT, from the doorway: "I'm forty steps ahead!" Crash.
         ("S15", 4, ["L12"], 0, 6),                       # Blender: "Of what?"
         ("S16", 0, [], 0, 30),                           # the crate opens, the crew hop out
         ("S17", 2, ["L13", "L14", "L15", "L16"], 2, 4),  # roll call
         ("S18a", 0, [], 0, 22), ("S18b", 0, [], 0, 22), ("S18c", 0, [], 0, 22), ("S18d", 0, [], 0, 22),   # montage
         ("S19", 6, ["L17"], 0, 4),                       # Review: "She's shaking."
         ("S20", 2, ["L18"], 0, 6),                       # Claude: "Random seed mismatch. Fixed."
         ("S21", 2, ["L19", "L20"], 3, 6),                # the doorway: "You ran tests?" "Without being asked?"
         ("S22", 2, ["L21"], 0, 4),                       # Blender: "Every frame. Mine."
         ("S23", 2, ["L22"], 0, 4),                       # Claude: "Every line of code. Mine."
         ("S24", 0, [], 0, 26),                           # a small mutual nod
         ("S25", 4, ["L23"], 0, 2),                       # ChatGPT: "Can I at least do the subtitles?"
         ("S26", 2, ["L24"], 0, 28),                      # Claude: "...Sur—" (the rainbow caption is already up)
         ("S27", 2, ["L25"], 0, 22)]                      # Claude: "No."
SH = []
LINE_AT = {}                                                 # line id -> (shot, local start frame)
for name, head, lines, gap, tail in BEATS:
    t = head
    for i, l in enumerate(lines):
        LINE_AT[l] = (name, t)
        t += LEN[l] + (gap if i < len(lines) - 1 else 0)
    SH.append((name, t + tail))
TL = Timeline(SH, FPS)
IDX = {n: i for i, (n, _) in enumerate(SH)}
F0 = {s.name: s.film_start for s in TL.shots}
NS = {s.name: s.n for s in TL.shots}
LSTART = {l: F0[s] + lf for l, (s, lf) in LINE_AT.items()}  # film frame where each line starts
CRASH = F0["S14"] + LINE_AT["L11"][1] + LEN["L11"] + 3       # the off-screen crash after "forty steps ahead"
COLLAPSE = F0["S05"] + 2


def speaking(film):
    for l, st in LSTART.items():
        i = film - st
        if 0 <= i < LEN[l]:
            return WHO[l], MOUTH[l]["open"][i], l
    return None, 0.0, None


SFX = [(F0["S01"] + 9, "slam", 0.6), (F0["S02"], "slide", 0.45), (COLLAPSE + 4, "land", 0.5), (COLLAPSE + 9, "tap", 0.45),
       (COLLAPSE + 13, "land", 0.45), (COLLAPSE + 17, "tap", 0.4), (F0["S06"] + LINE_AT["L05"][1] + LEN["L05"] + 2, "slide", 0.35),
       (F0["S07"] + 10, "land", 0.55), (F0["S08"] + 2, "whip", 0.6), (CRASH, "land", 0.6), (CRASH + 4, "tap", 0.5),
       (F0["S16"] + 4, "pop", 0.5), (F0["S16"] + 9, "pop", 0.45), (F0["S16"] + 14, "pop", 0.45), (F0["S16"] + 19, "pop", 0.45),
       (F0["S18a"], "typing", 0.35), (F0["S18c"], "typing", 0.3), (F0["S20"] + LEN["L18"] - 8, "fixed", 0.4)]
CHECK_AT = [F0["S18a"] + 12, F0["S18b"] + 6, F0["S18c"] + 4, F0["S18c"] + 16]   # each crew member's step gets its tick
SFX += [(f, "pop", 0.3) for f in CHECK_AT]
if a.dump:
    json.dump({"fps": FPS, "film_frames": TL.film_frames, "res": list(RES),
               "shots": [{"name": s.name, "n": s.n, "film_start": s.film_start} for s in TL.shots],
               "lines": [{"id": k, "who": WHO[k], "film_time": v / FPS} for k, v in sorted(LSTART.items(), key=lambda kv: kv[1])],
               "sfx": [{"film_frame": f, "sfx": n, "gain": g} for f, n, g in sorted(SFX)]}, open(a.dump, "w"), indent=1)
    print("## DUMP", TL.film_frames, round(TL.film_frames / FPS, 1), "s")
    sys.exit(0)

# ---------------------------------------------------------------- monitor: Claude-style screen, the film being built on it
BM = lambda f: f"bm{max(0, min(700, int(f))):04d}"


def screen_state(sh, cl):
    if sh in ("S18a", "S18b", "S18c", "S18d"):               # montage: the film being built, double speed
        base = {"S18a": 4, "S18b": 120, "S18c": 190, "S18d": 560}[sh]
        return BM(base + cl * 2)
    if sh == "S19":
        return BM(250 + (cl % 40))                           # the shaking, on screen
    if sh == "S20":
        return BM(296 + min(cl, 40))
    if sh in ("S21", "S22", "S23", "S24"):
        return BM(395 + cl * 1.4)
    return "idle"


state_for = {}
for s in TL.shots:
    for lf, sf in s.scene_frames(pad=True):
        state_for[max(1, sf)] = screen_state(s.name, min(max(lf, 0), s.n - 1))

# ---------------------------------------------------------------- set: the desk at 3 AM, someone asleep on the sofa
core.reset_scene()
F._M.clear()
DZ = 0.74
walnut = M.pbr_texture("MAT_desk_walnut", "american_walnut_veneer", size_m=0.9, tint="#8A5A3C", value=1.1, rough_mul=0.7, coat=0.25)
props.desk(size=(1.8, 1.6), mat=walnut, leg_mat=M.principled("MAT_desk_leg", "#141414", 0.5, metallic=0.6))
wall = M.pbr_texture("MAT_wall", "painted_plaster_wall", size_m=2.0, tint="#7C8B8E", value=0.9)
floor = M.pbr_texture("MAT_floor", "laminate_floor_02", size_m=1.7, value=1.2, rough_mul=0.8, coat=0.1)
props.room(wall_y=0.42, wall_mat=wall, floor_mat=floor, width=6.0)
core.box("ENV_wall_far", (6.0, 0.1, 2.8), (0, -3.63, 1.4), wall)
core.box("ENV_wall_left", (0.1, 4.2, 2.8), (-3.05, -1.6, 1.4), wall)
F.monitor("mon", (0, 0.20, DZ), 0.0, width=0.70)
SW, SHH, SY = 0.64, 0.36, 0.20 - 0.0135 - 0.0014
ZC = DZ + 0.13 + 0.70 * 0.58 / 2
SEQ = os.path.join(HERE, "screens", "seq")
if not a.keep_seq:
    screens.build_sequence(SEQ, state_for, os.path.join(HERE, "screens", "states"), TL.scene_end + PAD)
scr = core.plane("PRP_screen", SW, SHH, (0, SY, ZC), screens.sequence_material("MAT_ui_seq", SEQ, TL.scene_end + PAD, strength=2.0))
scr.rotation_euler.x = PI / 2
kb = core.empty("PRP_keyboard", (0.0, 0.0, DZ))
core.box("PRP_kb_base", (0.37, 0.125, 0.012), (0, 0, 0.006), M.principled("MAT_kb", "#2A2B2E", 0.45, metallic=0.6), bevel=0.003, parent=kb)
KEYS = []
keym = M.principled("MAT_keys", "#101012", 0.5)
for r_ in range(5):
    for c_ in range(15):
        KEYS.append(core.box(f"PRP_key_{r_}_{c_}", (0.0185, 0.0175, 0.004), ((c_ - 7) * 0.0232, (2 - r_) * 0.0222, 0.014), keym, bevel=0.0012, segments=2, parent=kb))
core.box("PRP_mouse", (0.06, 0.105, 0.03), (0.29, -0.01, DZ + 0.015), M.principled("MAT_mouse", "#1C1D20", 0.4), bevel=0.013, segments=5)
MUG = Vector((-0.31, -0.42, DZ))
props.mug(tuple(MUG), color="#E9E2D3").rotation_euler.z = rad(200)
props.notebook((0.58, -0.02, DZ), rot_z=rad(-14), cover="#2F4858")
props.pencil((0.62, -0.46, DZ + 0.0036), rot_z=rad(20), color="#D9A441")
props.plant((0.62, 0.20, DZ), pot_color="#B7603C", seed=5, height=0.24)
lm = M.principled("MAT_lamp", "#C9A227", 0.35, metallic=0.9)
core.cylinder("PRP_lamp_base", 0.07, 0.015, (-0.60, 0.14, DZ), lm, bevel=0.003, origin_bottom=True)
core.cylinder("PRP_lamp_stem", 0.008, 0.36, (-0.60, 0.14, DZ + 0.015), lm, origin_bottom=True)
sh_ = core.cylinder("PRP_lamp_shade", 0.085, 0.09, (-0.53, 0.10, DZ + 0.39), lm, radius_top=0.03, segments=40, cap=False)
sh_.rotation_euler = (rad(-28), rad(38), 0)
bulb_m = M.principled("MAT_bulb", "#FFD9A0", 0.3, emission="#FFC98A", emission_strength=14)
core.cylinder("PRP_lamp_bulb", 0.022, 0.03, (-0.52, 0.09, DZ + 0.375), bulb_m)
F.task_chair("chair", (1.15, -1.35, 0), rad(140))
F.sofa("sofa", (-0.35, -3.05, 0), PI, color="#5E6A73")
core.box("PRP_pillow", (0.44, 0.50, 0.13), (-1.05, -2.96, 0.60), M.principled("MAT_pillow", "#E8E1D3", 0.9, sheen=0.4), bevel=0.05, segments=5).rotation_euler.y = rad(-9)
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=1.0)
for v in bm.verts:
    prof_ = 0.72 + 0.28 * math.exp(-((v.co.x + 0.55) / 0.28) ** 2) + 0.20 * math.exp(-((v.co.x - 0.05) / 0.25) ** 2) - 0.10 * math.exp(-((v.co.x + 0.2) / 0.15) ** 2)
    v.co.z = max(v.co.z, -0.3) * prof_; v.co.y *= 0.85 + 0.15 * prof_
lump = core._finish("PRP_blanket", bm, M.principled("MAT_blanket", "#B9C4CC", 0.95, sheen=0.7), True, None, (-0.22, -2.97, 0.62))
lump.scale = (0.80, 0.27, 0.21)
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=10, radius=1.0)
hair = core._finish("PRP_hair", bm, M.principled("MAT_hair", "#3A2318", 0.6, sheen=0.5), True, None, (-1.0, -2.97, 0.715)); hair.scale = (0.13, 0.115, 0.10)
F.floor_lamp("floor_lamp", (1.25, -3.25, 0), on=True)
lights.area("LGT_night_lamp", (1.2, -3.1, 1.25), (0.2, -3.0, 0.6), energy=10, size=0.4, color=(1.0, 0.66, 0.38))
moon = lights.window_key((0.0, -0.6, DZ), azimuth_deg=68, elevation_deg=27, strength=1.6, color=(0.50, 0.66, 1.0), angle_deg=0.8, gobo="blinds_plant", gobo_dist=2.4)
lamp = lights.area("LGT_desk_lamp", (-0.50, 0.07, DZ + 0.36), (-0.12, -0.16, DZ), energy=12, size=0.07, color=(1.0, 0.66, 0.38))
glow = lights.area("LGT_screen_glow", (0, SY - 0.01, ZC - 0.03), (0, -1.0, ZC - 0.35), energy=7, size=SW, color=(0.80, 0.86, 1.0), size_y=SHH)
lights.area("LGT_room_fill", (0, -1.4, 2.6), (0, -1.4, 0), energy=26, size=3.0, color=(0.45, 0.58, 1.0))
lights.area("LGT_stage_key", (0.30, -0.75, DZ + 0.45), (0.0, -0.24, DZ + 0.04), energy=12, size=0.30, color=(1.0, 0.82, 0.66))
lights.area("LGT_stage_rim", (-0.25, 0.10, DZ + 0.30), (0.0, -0.22, DZ + 0.05), energy=6, size=0.25, color=(0.70, 0.80, 1.0))
w = bpy.data.worlds.new("WORLD_night"); bpy.context.scene.world = w
bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs[0].default_value = (0.012, 0.02, 0.05, 1); bg.inputs[1].default_value = 1.0

# props of the story: the sign, the brief, the crew's crate, ChatGPT's tower of boxes, the crew's ticks
sign = core.empty("PRP_sign", (0.14, -0.33, DZ))
front = core.plane("PRP_sign_front", 0.085, 0.052, (0, 0, 0.027), M.image_flat("MAT_sign", os.path.join(HERE, "art", "sign.png"), 0.7), parent=sign)
front.rotation_euler.x = rad(74)
core.box("PRP_sign_back", (0.085, 0.002, 0.054), (0, 0.015, 0.026), M.principled("MAT_sign_card", "#F4EFE4", 0.8), parent=sign).rotation_euler.x = rad(-16)
sign.rotation_euler.z = rad(-12)
SIGN_AT = sign.location.copy()
brief = core.empty("PRP_brief", (-0.155, -0.325, DZ))
core.box("PRP_brief_sheet", (0.050, 0.068, 0.0012), (0, 0, 0.0006), M.principled("MAT_paper", "#F3EEE2", 0.8), parent=brief)
bc = core.plane("PRP_brief_print", 0.050, 0.068, (0, 0, 0.0013), M.image_flat("MAT_brief", os.path.join(HERE, "art", "brief.png"), 0.7), parent=brief)
brief.rotation_euler.z = rad(14)
BRIEF_AT = brief.location.copy()
box_m = M.principled("MAT_cardboard", "#B58A5A", 0.85, rough_var=0.1, var_scale=60)
crate = core.empty("PRP_crate", (-0.34, -0.22, DZ))
for nm, size, loc in (("bottom", (0.07, 0.06, 0.004), (0, 0, 0.002)), ("w1", (0.07, 0.004, 0.04), (0, -0.028, 0.02)), ("w2", (0.07, 0.004, 0.04), (0, 0.028, 0.02)),
                      ("w3", (0.004, 0.06, 0.04), (-0.033, 0, 0.02)), ("w4", (0.004, 0.06, 0.04), (0.033, 0, 0.02))):
    core.box(f"PRP_crate_{nm}", size, loc, box_m, bevel=0.0008, parent=crate)
flaps = []
for sx in (-1, 1):
    h = core.empty(f"RIG_crate_flap{sx}", (sx * 0.035, 0, 0.04), parent=crate)
    core.box(f"PRP_crate_flap{sx}", (0.035, 0.058, 0.003), (-sx * 0.0175, 0, 0), box_m, bevel=0.0006, parent=h)
    flaps.append((h, sx))
CRATE = crate.location.copy()
# ChatGPT's tower: six boxes stacked crooked; it collapses; the top one ends up on his head
TB = [(0.042, 0.038, 0.034), (0.036, 0.034, 0.030), (0.040, 0.036, 0.028), (0.032, 0.030, 0.032), (0.034, 0.032, 0.026), (0.028, 0.026, 0.024)]
TB_DX = [0.0, 0.006, -0.004, 0.008, 0.002, 0.009]
TB_RZ = [0, 8, -6, 12, -4, 15]
TB_REST = [((0.36, -0.37), 30, 0), ((0.43, -0.35), -20, 90), ((0.47, -0.42), 55, 0), ((0.33, -0.45), -40, 90), ((0.51, -0.37), 10, 0), ((0.40, -0.47), -25, 0)]
TB_DELAY = [10, 8, 6, 4, 2, 0]
TBOX = [core.box(f"PRP_tbox{i}", s, (0, 0, 0), box_m, bevel=0.0015, segments=2) for i, s in enumerate(TB)]
TAPE = M.principled("MAT_tape", "#C9A46E", 0.5, coat=0.4)
for i, (b_, s) in enumerate(zip(TBOX, TB)):
    core.box(f"PRP_tbox{i}_tape", (s[0] * 1.01, 0.008, 0.0012), (0, 0, s[2] / 2 + 0.0004), TAPE, parent=b_)
TB_Z = [sum(s[2] for s in TB[:i]) + TB[i][2] / 2 for i in range(len(TB))]
# the crew's ticks: a green disc with a white check, popping above each crew member as their step is done
green = M.principled("MAT_tick", "#3FA65A", 0.3, coat=0.6, emission="#3FA65A", emission_strength=0.6)
whitem = M.principled("MAT_tick_mark", "#FFFFFF", 0.3, emission="#FFFFFF", emission_strength=1.0)
TICKS = []
for i in range(4):
    r = core.empty(f"PRP_tick{i}", (0, 0, 0))
    d_ = core.cylinder(f"PRP_tick{i}_disc", 0.011, 0.002, (0, 0, 0), green, segments=32, parent=r); d_.rotation_euler.x = PI / 2
    s1 = core.box(f"PRP_tick{i}_a", (0.0065, 0.0016, 0.0022), (-0.0033, -0.0016, -0.0012), whitem, parent=r); s1.rotation_euler.y = rad(45)
    s2 = core.box(f"PRP_tick{i}_b", (0.0115, 0.0016, 0.0022), (0.0024, -0.0016, 0.0008), whitem, parent=r); s2.rotation_euler.y = rad(-50)
    TICKS.append(r)

# ---------------------------------------------------------------- cast and blocking (every spot is clear of the props: see --check)
Z = lambda x, y: Vector((x, y, DZ))
claude = mascot.agent("claude", (0, 0, DZ), "plain")
gpt = rivals.chatgpt("chatgpt", (0, 0, DZ))
blend = rivals.blender("blender", (0, 0, DZ))
grok = rivals.grok("grok", (0, 0, DZ))
CREW = [mascot.agent(f"crew{i}", (0, 0, DZ), "plain") for i in range(4)]
for c in CREW:
    c.scale = (0.5, 0.5, 0.5)
CAST = {"claude": claude, "chatgpt": gpt, "blender": blend, "grok": grok}
BODY = {k: bpy.data.objects[r["body"]] for k, r in CAST.items()}
for i, c in enumerate(CREW):
    BODY[f"crew{i}"] = bpy.data.objects[c["body"]]
HOME = {"blender": Z(0.05, -0.24), "chatgpt": Z(0.26, -0.27), "grok": Z(0.25, -0.26), "claude": Z(-0.12, -0.25)}
SPOT = {"claude_bug": Z(-0.15, -0.145), "door_gpt": Z(-0.29, 0.08), "door_grok": Z(-0.45, 0.09)}   # peeking round the left of the monitor
OFF = {"chatgpt": Z(0.80, -0.27), "grok": Z(0.25, -0.26) + Vector((0, 0, 0.34))}
CREW_KEYS = [Z(-0.12 + 0.08 * i, (-0.032, 0.022, -0.032, 0.022)[i]) + Vector((0, 0, 0.016)) for i in range(4)]   # zigzag: no one hides another
PH = {"claude": 0, "chatgpt": 3, "blender": 5, "grok": 8, "crew0": 1, "crew1": 2, "crew2": 4, "crew3": 6}
KNOT_TOP = 0.011 + 0.090


def face(p, t):
    d = Vector(t) - Vector(p)
    return math.atan2(d.x, -d.y)


def mix(a0, a1, k):
    return a0 + ((a1 - a0 + PI) % (2 * PI) - PI) * k


def arc(A_, B_, u, h):
    p = Vector(A_).lerp(Vector(B_), u); p.z += h * 4 * u * (1 - u)
    return p


def gpt_loc(sh, cl, i):
    if i < IDX["S02"]:
        return OFF["chatgpt"].copy(), False
    if sh == "S02":
        return OFF["chatgpt"].lerp(HOME["chatgpt"], E.ease_out(E.clamp01(cl / 16), 2)), True
    if i <= IDX["S05"]:
        return HOME["chatgpt"].copy(), True
    if sh == "S06":
        u = E.ease_in(E.clamp01((cl - LINE_AT["L05"][1] - LEN["L05"]) / 16), 2)
        return HOME["chatgpt"].lerp(OFF["chatgpt"], u), u < 0.97
    if i < IDX["S14"]:
        return OFF["chatgpt"].copy(), False
    return SPOT["door_gpt"].copy(), True


def grok_loc(sh, cl, i):
    if i < IDX["S07"]:
        return OFF["grok"].copy(), False
    if sh == "S07":
        u = E.clamp01(cl / 10)
        return OFF["grok"].lerp(HOME["grok"], u * u), True
    if i < IDX["S16"]:
        return HOME["grok"].copy(), True
    return SPOT["door_grok"].copy(), True                        # watches from the doorway beside the monitor


def claude_loc(sh, cl, i):
    if i < IDX["S18a"]:
        return HOME["claude"].copy()
    if sh == "S18a":                                             # walks over to the keyboard to watch the crew
        u = E.smooth(E.clamp01(cl / 18))
        p = HOME["claude"].lerp(SPOT["claude_bug"], u); p.z += 0.006 * abs(math.sin(PI * 3 * u))
        return p
    return SPOT["claude_bug"].copy()


POP0 = F0["S16"] + 4                                          # the first crew member pops out of the crate


def gpt_react(film):
    """ChatGPT at the doorway when the crew pops out -> (dy, dz, lean, eye scale). Startled: a hop and a step back, eyes wide;
    then curiosity wins: he leans in and creeps closer to watch. Everything eased, nothing snaps."""
    k = film - POP0
    if k < 0 or film >= F0["S18a"]:
        return 0.0, 0.0, 0.0, 1.0
    rec = E.smooth(k / 5) * (1 - E.smooth((k - 22) / 30))
    cur = E.smooth((k - 40) / 25) * (1 - E.smooth((film - (F0["S18a"] - 14)) / 12))
    dz = 0.014 * math.sin(PI * E.clamp01(k / 8))
    for i_ in (1, 2, 3):                                         # a smaller flinch at each of the next three
        kk = film - (POP0 + 5 * i_)
        if 0 <= kk < 6:
            dz += 0.004 * math.sin(PI * kk / 6)
    return 0.03 * rec - 0.02 * cur, dz, -rad(12) * rec + rad(9) * cur, 1.0 + 0.30 * rec + 0.12 * cur


def pose(who, sh, cl, n, film):
    """-> loc, yaw, squash v, lean, visible"""
    i = IDX[sh]
    vis, lean = True, 0.0
    spk, op, line = speaking(film)
    if who == "blender":
        loc = HOME["blender"].copy()
    elif who == "chatgpt":
        loc, vis = gpt_loc(sh, cl, i)
    elif who == "grok":
        loc, vis = grok_loc(sh, cl, i)
    else:
        loc = claude_loc(sh, cl, i)
    here = {"blender": HOME["blender"], "chatgpt": gpt_loc(sh, cl, i)[0], "grok": grok_loc(sh, cl, i)[0], "claude": claude_loc(sh, cl, i)}
    tgt = None
    if spk and spk != who and spk in here:
        tgt = here[spk]
    if sh == "S16":
        tgt = CRATE.lerp(Vector((0, -0.01, DZ)), E.smooth((cl - 8) / 20))   # eyes on the crate, then follow the crew to the keys
    if sh == "S17" or spk == "crew":
        tgt = Vector((0, -0.01, DZ))                             # one steady look at the crew: no turning to and fro per line
    if who == "claude" and i < IDX["S10"]:
        tgt = BRIEF_AT                                           # Claude is reading the brief the whole time
    if IDX["S18a"] <= i <= IDX["S20"] and who != "chatgpt":
        tgt = Vector((0, SY, ZC))
    if sh in ("S12", "S24") and who in ("claude", "blender"):
        tgt = here["blender" if who == "claude" else "claude"]
    cheat = 0.12 if (IDX["S18a"] <= i <= IDX["S20"]) else 0.40
    if who == "blender" and IDX["S18a"] <= i <= IDX["S18d"]:
        cheat = 0.92                                             # glances back at the crew, approving
    yaw = mix(face(loc, tgt), 0.0, cheat) if tgt is not None else 0.0
    if who == "claude" and i < IDX["S10"]:
        yaw = face(loc, BRIEF_AT)
    if sh == "S02" and who == "chatgpt" and cl < 16:
        yaw = rad(80)                                            # running in from the right
    if sh == "S06" and who == "chatgpt" and cl > LINE_AT["L05"][1] + LEN["L05"]:
        yaw = rad(-95)                                           # walking off
    # life
    v = 1.0 + 0.012 * math.sin(film * 0.21 + PH[who])
    if spk == who:
        v *= 1.0 + 0.07 * op
        loc = loc + Vector((0, 0, 0.004 * op))
        lean = rad(4) * op
    if who == "grok" and sh == "S07":
        land = cl - 10
        if land >= 0:
            v *= 1.0 - 0.28 * math.exp(-land / 3) * math.cos(land * 0.9)
    if who == "blender" and sh == "S01":
        lean = rad(10) * math.sin(PI * E.clamp01((cl - 2) / 10))   # leans into the slam
    if who == "chatgpt" and IDX["S02"] <= i <= IDX["S04"]:
        lean = rad(6) + rad(3) * math.sin(film * 0.4)          # straining against the tower
    if who == "chatgpt" and COLLAPSE <= film < COLLAPSE + 20:
        k = film - COLLAPSE - 10
        v *= 1.0 - (0.22 * math.exp(-k / 4) * math.cos(k * 0.8) if k >= 0 else 0)   # squashed by the falling boxes
    if who == "chatgpt":                                         # the crew pops out: he jumps back, then creeps in to watch
        dy, dz, dl, _ = gpt_react(film)
        loc = loc + Vector((0.004 * math.sin(film * 0.12) * (dl > 0), dy, dz)); lean += dl
    if who == "chatgpt" and CRASH <= film < CRASH + 14:
        v *= 1.0 - 0.15 * math.exp(-(film - CRASH) / 3)
    if who in ("claude", "blender") and sh in ("S12", "S24"):  # the nod
        nod_at = {"S12": 6, "S24": 6 if who == "claude" else 12}[sh]
        lean = rad(14) * math.sin(PI * E.clamp01((cl - nod_at) / 10))
    return loc, yaw, v, lean, vis


# eye looks and expressions
EYES = {k: [bpy.data.objects[n] for n in r["eyes"]] for k, r in CAST.items()}
LOOK = {k: [bpy.data.objects[e["look"]] for e in EYES[k] if "look" in e] for k in CAST}
LOOK0 = {k: [o.location.copy() for o in v] for k, v in LOOK.items()}
BL_PUPIL = LOOK["blender"][0] if LOOK["blender"] else None
GROK_PUPIL = bpy.data.objects[grok["pupil"]]
GP0 = GROK_PUPIL.location.copy()
tear_m = M.principled("MAT_tear", "#9CCBF5", 0.1, emission="#9CCBF5", emission_strength=1.5)
tear = T.sphere("HERO_blender_tear", 0.0028, (0, 0, 0), tear_m, bpy.data.objects[blend["eyes"][0]], scale=(1, 0.6, 1.4))
TEAR0 = Vector((0.012, -0.012, -0.004))


def tower(film):
    """-> [(loc, rot)] for the six boxes at this film frame."""
    out = []
    i_sh = max(k for k, s in enumerate(TL.shots) if s.film_start <= film)
    s = TL.shots[i_sh]
    g, _ = gpt_loc(s.name, film - s.film_start, i_sh)
    base = g + Vector((0.075, 0.0, 0.0))
    sway = rad(3.5) * math.sin(film * 0.45) * (1.0 if film < COLLAPSE else 0.0)
    for k in range(len(TB)):
        st = base + Vector((TB_DX[k] + math.sin(sway) * TB_Z[k], 0, TB_Z[k] * math.cos(sway)))
        st_rot = (0, sway, rad(TB_RZ[k]))
        if film < COLLAPSE:
            out.append((st, st_rot)); continue
        (x, y), rz, roll = TB_REST[k]
        hh = TB[k][1] if roll else TB[k][2]
        tgt = Vector((x, y, DZ + hh / 2)); trot = (rad(roll), 0, rad(rz))
        p0 = base + Vector((TB_DX[k], 0, TB_Z[k]))
        t = film - COLLAPSE - TB_DELAY[k]
        if k == len(TB) - 1:                                     # the top box bonks ChatGPT on the head, then tumbles off to the desk
            head = g + Vector((0.004, 0, KNOT_TOP + TB[k][2] / 2 + 0.002))
            if t < 10:
                u = E.clamp01(t / 10); p = arc(p0, head, E.ease_in(u, 1.6), 0.03); r_ = (0, 0, rad(TB_RZ[k]))
            else:
                u = E.clamp01((t - 10) / 14); p = arc(head, tgt, u, 0.05)
                r_ = (trot[0], rad(180) * E.smooth(u), rad(TB_RZ[k]) * (1 - u) + trot[2] * u)
                if u >= 1:
                    k_ = t - 24; p = tgt + Vector((0, 0, 0.004 * abs(math.sin(k_ * 0.9)) * math.exp(-k_ / 4))); r_ = (trot[0], rad(180), trot[2])
            out.append((p, r_)); continue
        u = E.clamp01(t / 12)
        p = arc(p0, tgt, E.ease_in(u, 1.6), 0.03)
        if u >= 1:
            k_ = t - 12
            p = tgt + Vector((0, 0, 0.004 * abs(math.sin(k_ * 0.9)) * math.exp(-k_ / 4)))
        out.append((p, tuple(rad(TB_RZ[k]) * (1 - u) * (j == 2) + trot[j] * u for j in range(3))))
    return out


# ---------------------------------------------------------------- cameras: framed for 9:16 from the subject's width
# The frame is fitted to the subject: fill = how much of the frame WIDTH it takes. Never more than ~0.6 so a vertical shot
# keeps air around the character and uses its height (monitor, lamp, desk edge) instead of cropping a wide composition.
TANH = 10.125                                                # half-width of the sensor (mm) on the short side of a 9:16 frame


def fr(subj, w, az, el, fill, lens=35.0, rise=0.10):
    d = (w / fill) / (2 * TANH / lens)
    if a.aspect == "h":       # 16:9: the same distance makes the frame's HEIGHT what the 9:16 frame's width was; a touch closer
        d *= 0.88; rise *= 0.22
    vis_h = d * 2 * 18.0 / lens
    a_, e_ = rad(az), rad(el)
    pos = subj + Vector((math.sin(a_) * math.cos(e_), -math.cos(a_) * math.cos(e_), math.sin(e_))) * d
    look = subj + Vector((0, 0, rise * vis_h))                    # the subject sits a little below the middle
    return pos, look


def C_(p, dz=0.045):
    return Vector(p) + Vector((0, 0, dz))


# per shot: subject point, subject width, (az0, az1), elevation, (fill0, fill1), lens, focus point, roll, [subjects for --check]
def cam_spec(sh, lf, n):
    B, G, K, Cl = C_(HOME["blender"]), C_(HOME["chatgpt"]), C_(HOME["grok"]), C_(HOME["claude"])
    Cb, Dg, Dk = C_(SPOT["claude_bug"]), C_(SPOT["door_gpt"]), C_(SPOT["door_grok"])
    roll = 0
    if sh == "S01":   s = ((B + C_(SIGN_AT, 0.03)) / 2, 0.22, (24, 16), 7, (0.56, 0.62), 35, B, ["blender"])
    elif sh == "S02": s = (G + Vector((0.04, 0, 0.03)), 0.20, (-8, -2), 6, (0.62, 0.66), 35, G, ["chatgpt"])
    elif sh == "S03": s = (B, 0.10, (10, 5), 11, (0.46, 0.52), 40, B, ["blender"])
    elif sh == "S04": s = (G + Vector((0.035, 0, 0.02)), 0.17, (-16, -11), 11, (0.52, 0.56), 40, G, ["chatgpt"])
    elif sh == "S05": s = (Vector((0.38, -0.33, DZ + 0.05)), 0.32, (2, -6), 14, (0.68, 0.74), 35, G, ["chatgpt"])
    elif sh == "S06": s = (G, 0.12, (-18, -28), 11, (0.44, 0.48), 40, G, [])
    elif sh == "S07": s = (K, 0.12, (14, 8), 4, (0.48, 0.53), 35, K, ["grok"])
    elif sh == "S08":
        m = (K + B) / 2
        s = (m, 0.24, (0, 4), 8, (0.66, 0.72), 30, m, [])
        u = E.clamp01(lf / 16)
        roll = 360 * E.smooth(u) + 5 * math.sin(PI * max(0, lf - 16) / 9) * math.exp(-max(0, lf - 16) / 9)
    elif sh == "S09": s = (B, 0.10, (-12, -7), 11, (0.48, 0.54), 40, B, ["blender"])
    elif sh == "S10": s = ((Cl + C_(BRIEF_AT, 0.01)) / 2, 0.12, (-26, -18), 14, (0.48, 0.54), 35, Cl, ["claude"])
    elif sh == "S11": s = (B, 0.10, (20, 13), 11, (0.46, 0.53), 40, B, ["blender"])
    elif sh == "S12": s = ((Cl + B) / 2, 0.30, (8, 2), 7, (0.70, 0.74), 35, (Cl + B) / 2, ["claude", "blender"])
    elif sh == "S13": s = (Cl, 0.09, (-10, -4), 11, (0.48, 0.54), 40, Cl, ["claude"])
    elif sh == "S14": s = (Dg, 0.12, (-22, -15), 11, (0.48, 0.53), 40, Dg, ["chatgpt"])
    elif sh == "S15": s = (B, 0.10, (0, 6), 11, (0.48, 0.55), 40, B, ["blender"])
    elif sh == "S16": s = (Vector((-0.25, -0.12, DZ + 0.05)), 0.30, (30, 36), 18, (0.66, 0.70), 35, C_(CRATE, 0.03), [])
    elif sh == "S17":
        s = (Vector((0, -0.01, DZ + 0.03)), 0.24, (68, 74) if a.aspect == "v" else (82, 88), 28, (0.62, 0.66), 40, C_(CREW_KEYS[2], 0.01), ["crew0", "crew1", "crew2", "crew3"])
    elif sh == "S18a": s = (Vector((0, -0.01, DZ + 0.03)), 0.30, (-20, -13), 14, (0.72, 0.76), 35, C_(CREW_KEYS[1], 0.01), [])
    elif sh == "S18b": s = (Vector((0, SY, ZC - 0.06)), 0.58, (0, 3), 2, (0.80, 0.84), 35, Vector((0, SY, ZC)), [])
    elif sh == "S18c": s = (B, 0.10, (-14, -6), 12, (0.48, 0.52), 35, B, ["blender"])
    elif sh == "S18d": s = ((Dg + Dk) / 2, 0.24, (-24, -17), 5, (0.62, 0.66), 35, (Dg + Dk) / 2, ["chatgpt", "grok"])
    elif sh == "S19": s = (C_(CREW_KEYS[3], 0.02), 0.06, (20, 14), 10, (0.34, 0.38), 40, C_(CREW_KEYS[3], 0.02), ["crew3"])
    elif sh == "S20": s = (Cb, 0.09, (-15, -9), 11, (0.45, 0.50), 40, Cb, ["claude"])
    elif sh == "S21": s = ((Dg + Dk) / 2, 0.24, (-30, -24), 6, (0.64, 0.68), 35, (Dg + Dk) / 2, ["chatgpt", "grok"])
    elif sh == "S22": s = (B, 0.10, (15, 9), 11, (0.48, 0.54), 40, B, ["blender"])
    elif sh == "S23": s = (Cb, 0.09, (-15, -10), 11, (0.48, 0.54), 40, Cb, ["claude"])
    elif sh == "S24": s = ((Cb + B) / 2, 0.34, (-38, -30), 12, (0.68, 0.72), 35, (Cb + B) / 2, ["claude", "blender"])
    elif sh == "S25": s = (Dg, 0.12, (-20, -14), 11, (0.48, 0.53), 40, Dg, ["chatgpt"])
    elif sh == "S26": s = (Cb, 0.09, (10, 5), 11, (0.48, 0.54), 40, Cb, ["claude"])
    elif sh == "S27": s = (Cb, 0.09, (2, -3), 11, (0.52, 0.57), 40, Cb, ["claude"])
    subj, w_, (az0, az1), el, (f0, f1), lens, fpt, who = s
    t = lf / max(1, n - 1)
    d = E.drift(t, 0.6) if 0 <= t <= 1 else t
    pos, look = fr(subj, w_, E.lerp(az0, az1, d), el, E.lerp(f0, f1, d), lens)
    return (pos, look), fpt, lens, 2.8 if lens >= 40 else 4.0, roll, who


# ---------------------------------------------------------------- keying
scene = render.setup(a.preset, res=RES, exposure=1.0, look="AgX - Punchy", motion_blur=True, device=a.device)
cam = cameras.camera("CAM_ns", (0, -1, 1), (0, 0, 0.8), 40, 2.8, (0, 0, 0.8))
if a.aspect == "v":
    cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36.0
else:
    cam.data.sensor_fit = "HORIZONTAL"; cam.data.sensor_width = 36.0
focus = bpy.data.objects[cam["focus_empty"]]
scene.camera = cam
anim.begin(1, TL.scene_end + PAD, FPS)
cd = cam.data
POSE = {who: [None] * TL.film_frames for who in CAST}
for s in TL.shots:
    for lf in range(s.n):
        for who in CAST:
            POSE[who][s.film_start + lf] = list(pose(who, s.name, lf, s.n, s.film_start + lf))
GW = [math.exp(-0.5 * (d / 7.0) ** 2) for d in range(-18, 19)]
for who in CAST:
    ys = [p[1] for p in POSE[who]]
    for f in range(1, len(ys)):                                  # unwrap, then a gaussian: a full about-turn takes most of a second
        while ys[f] - ys[f - 1] > PI:
            ys[f] -= 2 * PI
        while ys[f] - ys[f - 1] < -PI:
            ys[f] += 2 * PI
    for f in range(len(ys)):
        acc = wsum = 0.0
        for d, w_ in zip(range(-18, 19), GW):
            g_ = min(max(f + d, 0), len(ys) - 1)
            acc += ys[g_] * w_; wsum += w_
        POSE[who][f][1] = acc / wsum
SUBJ = {}
for s in TL.shots:
    prev = None
    for lf, sf in s.scene_frames(pad=True):
        cl = min(max(lf, 0), s.n - 1)
        film = s.film_start + cl
        spk, op, line = speaking(film)
        for who, rig in CAST.items():
            loc, yaw, v, lean, vis = POSE[who][film]
            sc = 1.0 if vis else 0.0
            anim.key(rig, sf, loc=loc, rot=(0, 0, yaw), scale=(sc, sc, sc))
            k = 1 / v ** 0.5
            anim.key(BODY[who], sf, rot=(lean, 0, 0), scale=(k, k, v))
            bz = {0: 0.5, 1: 0.12, 2: 0.12, 3: 0.5}.get(film % (67 + 7 * (PH[who] % 5)), 1.0)   # a blink closes and opens, it does not flash
            ew = gpt_react(film)[3] if who == "chatgpt" else 1.0
            for e_ in EYES[who]:
                anim.key(e_, sf, scale=(ew, ew, ew * bz))
            for o_, l0 in zip(LOOK[who], LOOK0[who]):
                gx = 0.0015 * math.sin(film * 0.05 + PH[who])
                gz = -0.003 if (who == "claude" and IDX[s.name] < IDX["S10"]) else 0.0    # reading: eyes down
                anim.key(o_, sf, loc=(l0.x + gx, l0.y, l0.z + gz))
        if BL_PUPIL is not None:                                 # Blender's pupil spins when dizzy
            l0 = LOOK0["blender"][0]
            if s.name == "S09":
                ang = film * 0.6
                anim.key(BL_PUPIL, sf, loc=(l0.x + 0.004 * math.cos(ang), l0.y, l0.z + 0.004 * math.sin(ang)))
        well = 1.0 if s.name in ("S12",) else 0.0                # "...By choice?": his eye wells up, he composes himself
        tu = E.clamp01((cl - 4) / 22) if s.name == "S12" else 0.0
        anim.key(tear, sf, loc=TEAR0 + Vector((0, 0, -0.02 * tu * tu)), scale=(well * (1 - tu), well * (1 - tu), well * (1 - tu)))
        anim.key(GROK_PUPIL, sf, loc=(GP0.x + 0.0025 * math.sin(film * 0.09), GP0.y, GP0.z + 0.0018 * math.sin(film * 0.13 + 1)))
        if s.name == "S01":                                      # the sign drops and slams
            u = E.clamp01(cl / 9)
            anim.key(sign, sf, loc=SIGN_AT + Vector((0, 0, 0.12 * (1 - u * u))), rot=(rad(-25) * (1 - u), 0, rad(-12)))
        elif s.name == "S02":
            anim.key(sign, sf, loc=SIGN_AT, rot=(0, 0, rad(-12)))
        for b_, (p, r_) in zip(TBOX, tower(film)):               # the tower: dragged, wobbling, collapsing
            anim.key(b_, sf, loc=p, rot=r_)
        oc = E.overshoot(E.clamp01((film - (F0["S16"] + 1)) / 8)) if s.film_start >= F0["S16"] else 0.0
        for h_, sx in flaps:
            anim.key(h_, sf, rot=(0, sx * rad(-130) * oc, 0))
        for i_, c in enumerate(CREW):
            t0_ = F0["S16"] + 4 + 5 * i_
            if film < t0_:
                anim.key(c, sf, loc=CRATE, rot=(0, 0, 0), scale=(0, 0, 0))
            else:
                u = E.clamp01((film - t0_) / 12)
                p = arc(CRATE + Vector((0, 0, 0.02)), CREW_KEYS[i_], u, 0.16)
                hop = 0.0
                if IDX["S18a"] <= IDX[s.name] <= IDX["S18d"]:
                    hop = 0.010 * abs(math.sin(film * 0.55 + i_ * 1.3))
                spk_crew = spk == "crew" and line in ("L13", "L14", "L15", "L16") and ["L13", "L14", "L15", "L16"].index(line) == i_
                if spk_crew or (line == "L17" and i_ == 3):
                    hop = 0.006 * op
                yaw = 0.0 if IDX[s.name] <= IDX["S17"] else face(CREW_KEYS[i_], Vector((0, SY, ZC))) * 0.8
                anim.key(c, sf, loc=p + Vector((0, 0, hop)), rot=(0, 0, yaw), scale=(0.5, 0.5, 0.5))
            ta = CHECK_AT[i_]                                    # the tick pops above the crew member and floats there a moment
            tk = film - ta
            sc = E.overshoot(E.clamp01(tk / 6)) * (1 - E.smooth((tk - 30) / 8)) if 0 <= tk < 38 else 0.0
            anim.key(TICKS[i_], sf, loc=CREW_KEYS[i_] + Vector((0, -0.004, 0.045 + 0.004 * E.clamp01(tk / 30))), rot=(0, 0, 0), scale=(sc, sc, sc))
        for kk, key in enumerate(KEYS[15:30]):                   # keys go down under the crew's feet while they type
            press = 0.0025 * (math.sin(film * 1.7 + kk * 0.9) > 0.6) if IDX["S18a"] <= IDX[s.name] <= IDX["S18d"] else 0.0
            key.location.z = 0.014 - press; key.keyframe_insert("location", index=2, frame=sf)
        anim.key(lump, sf, scale=(0.80, 0.27, 0.21 * (1.0 + 0.035 * math.sin(film * 0.075))))
        (pos, look), fpt, lens, fstop, roll, who_ = cam_spec(s.name, lf, s.n)
        SUBJ[s.name] = who_
        anim.aim(cam, pos, look, sf, roll=rad(roll))
        if prev is not None:                                     # unwrap each axis: a +180/-180 flip would be a full spin in one frame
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
print(f"## KEYED {time.time() - t0:.1f}s film_frames={TL.film_frames} ({TL.film_frames / FPS:.1f}s)")
bad = []
for s in TL.shots:
    if s.name == "S08":
        continue                                                 # the deliberate spin
    for lf, sf in s.scene_frames(pad=True)[1:]:
        scene.frame_set(sf - 1); r0 = tuple(cam.rotation_euler); scene.frame_set(sf); r1 = tuple(cam.rotation_euler)
        if max(abs(x - y) for x, y in zip(r0, r1)) > rad(20):
            bad.append((s.name, lf))
print("## CAMERA_JUMPS", bad, "MISSING", checks.missing_images())


# ---------------------------------------------------------------- --check: nothing inside anything, subjects inside the frame
def aabb(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    if not pts:
        return None
    return (Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))),
            Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts))))


def meshes_under(root):
    out, st = [], [root]
    while st:
        o = st.pop()
        if o.type == "MESH":
            out.append(o)
        st.extend(o.children)
    return out


def overlap(A, B, tol):
    return all(A[0][k] < B[1][k] - tol and B[0][k] < A[1][k] - tol for k in range(3))


SUBJ_FROM = {"S02": 16, "S07": 12, "S17": 8}                            # entrances: the subject arrives from outside the frame


def run_checks():
    chars = {**{k: v for k, v in CAST.items()}, **{f"crew{i}": c for i, c in enumerate(CREW)}}
    cmesh = {k: meshes_under(v) for k, v in chars.items()}
    owned = {o.name for l in cmesh.values() for o in l}
    tower_names = {b.name for b in TBOX} | {f"PRP_tbox{i}_tape" for i in range(len(TB))}
    solids = [o for o in bpy.data.objects if o.type == "MESH" and o.name not in owned and not o.name.startswith(("PRP_tick", "PRP_screen", "LGT", "RIG"))]
    fails = []
    for s in TL.shots:
        for lf in range(s.n):
            sf = s.scene_start + lf
            scene.frame_set(sf)
            film = s.film_start + lf
            boxes = {k: aabb([o for o in v if o.matrix_world.to_scale().length > 1e-3]) for k, v in cmesh.items()
                     if chars[k].matrix_world.to_scale().length > 1e-3}
            boxes = {k: b for k, b in boxes.items() if b}
            cp = cam.matrix_world.translation
            for o in solids:                                     # the camera never inside an object
                b = aabb([o])
                if b and all(b[0][k] - 0.004 < cp[k] < b[1][k] + 0.004 for k in range(3)):
                    fails.append((s.name, lf, "camera inside", o.name))
            for k, b in boxes.items():                           # nor inside (or touching the lens of) a character
                if all(b[0][j] - 0.012 < cp[j] < b[1][j] + 0.012 for j in range(3)):
                    fails.append((s.name, lf, "camera inside", k))
            ks = sorted(boxes)
            for x in range(len(ks)):                             # characters never inside each other
                for y in range(x + 1, len(ks)):
                    if overlap(boxes[ks[x]], boxes[ks[y]], 0.002):
                        fails.append((s.name, lf, "overlap", ks[x], ks[y]))
            for k, b in boxes.items():                           # nor inside a prop (the desk top is touched, not entered)
                for o in solids:
                    if o.name.startswith(("ENV_", "desk", "PRP_desk")) or o.dimensions.x > 0.9 or o.dimensions.y > 0.9:
                        continue
                    if k.startswith("crew") and o.name.startswith(("PRP_key", "PRP_kb", "PRP_crate")):
                        continue
                    if k == "chatgpt" and o.name in tower_names and film < COLLAPSE + 40:
                        continue
                    ob = aabb([o])
                    if ob and ob[1].z - ob[0].z > 1e-4 and overlap(b, ob, 0.002):
                        fails.append((s.name, lf, "inside prop", k, o.name))
            for k in SUBJ.get(s.name, []):                       # the subject stays inside the vertical frame
                if k not in boxes or lf < SUBJ_FROM.get(s.name, 0):
                    continue
                b = boxes[k]
                xs, ys = [], []
                for cx in (b[0].x, b[1].x):
                    for cy in (b[0].y, b[1].y):
                        for cz in (b[0].z, b[1].z):
                            v = world_to_camera_view(scene, cam, Vector((cx, cy, cz)))
                            xs.append(v.x); ys.append(v.y)
                if min(xs) < 0.02 or max(xs) > 0.98 or min(ys) < 0.02 or max(ys) > 0.98:
                    fails.append((s.name, lf, "out of frame", k, round(min(xs), 2), round(max(xs), 2), round(min(ys), 2), round(max(ys), 2)))
                if max(xs) - min(xs) > 0.75:
                    fails.append((s.name, lf, "too tight", k, round(max(xs) - min(xs), 2)))
            if lf >= 1:                                          # smoothness: inside a shot nobody turns, jumps or tips in one frame
                for k in CAST:
                    p0_, p1_ = POSE[k][film - 1], POSE[k][film]
                    if not (p0_[4] and p1_[4]):
                        continue
                    if abs(p1_[1] - p0_[1]) > rad(14):                 # a full about-turn in under a second is fine; a flip is not
                        fails.append((s.name, lf, "yaw snap", k, round(math.degrees(p1_[1] - p0_[1]))))
                    if (Vector(p1_[0]) - Vector(p0_[0])).length > 0.08:
                        fails.append((s.name, lf, "position snap", k))
                    if abs(p1_[3] - p0_[3]) > rad(7):
                        fails.append((s.name, lf, "lean snap", k))
            dg = bpy.context.evaluated_depsgraph_get()
            subj = [k for k in SUBJ.get(s.name, []) if k in boxes and lf >= SUBJ_FROM.get(s.name, 0)]
            for k in subj:                                       # nothing stands between the camera and the subject
                b = boxes[k]; c = (b[0] + b[1]) / 2
                pts = [c] + [Vector((c.x + dx * (b[1].x - b[0].x) * 0.3, c.y, c.z + dz * (b[1].z - b[0].z) * 0.3)) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))]
                own = {o.name for o in cmesh[k]}
                blocked = []
                for q in pts:
                    dv = q - cp
                    hit, _, _, _, ob, _ = scene.ray_cast(dg, cp, dv.normalized(), distance=dv.length - 0.004)
                    blocked.append(hit and ob is not None and ob.name not in own and not ob.name.startswith(("PRP_tick", "HERO_blender_tear")))
                if blocked[0] or sum(blocked) >= 3:
                    fails.append((s.name, lf, "occluded", k))
                dsub = (c - cp).length
                for o in [x for x in boxes if x not in subj]:   # no other character as a blurred blob in the foreground
                    ob = boxes[o]
                    near = min((Vector((cx, cy, cz)) - cp).length for cx in (ob[0].x, ob[1].x) for cy in (ob[0].y, ob[1].y) for cz in (ob[0].z, ob[1].z))
                    vs = [world_to_camera_view(scene, cam, Vector((cx, cy, cz))) for cx in (ob[0].x, ob[1].x) for cy in (ob[0].y, ob[1].y) for cz in (ob[0].z, ob[1].z)]
                    inview = max(v.x for v in vs) > 0 and min(v.x for v in vs) < 1 and max(v.y for v in vs) > 0 and min(v.y for v in vs) < 1 and min(v.z for v in vs) > 0
                    if inview and near < 0.7 * dsub:
                        fails.append((s.name, lf, "foreground blob", o, "in front of", k))
    seen = set()
    for f in fails:
        key = f[:1] + f[2:4]
        if key not in seen:
            seen.add(key); print("## CHECK_FAIL", f)
    print("## CHECKS", "OK" if not fails else f"{len(fails)} failures in {len(seen)} groups")
    return not fails


if a.check:
    ok = run_checks()
    if not ok and not a.force:
        sys.exit(1)

todo = TL.render_list()
keep = set(a.shots.split(",")) if a.shots else None
if a.probe:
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
print(f"## RENDER {len(todo)} frames preset={a.preset} device={a.device}", flush=True)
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
