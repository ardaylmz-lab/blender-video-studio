"""No Shortcuts — a spec ad for Claude, by Valid. Vertical 9:16.
Blender's house rule is NO VIDEO MODELS. ChatGPT offers to imagine a film, Grok tries to make it edgy, Claude asks to read
the manual, brings a crew of sub-agents, fixes a real bug, takes the director's note, and gives Blender the credit.
blender -b --factory-startup --python-exit-code 1 --python projects/no-shortcuts/film.py -- --preset look --device GPU --out DIR
       [--mod K N] [--probe N] [--shots A,B] [--frames a,b] [--dump F] [--force] [--keep-seq]
Deterministic: no hash(), no unseeded randomness (several render processes must agree frame for frame).
"""
import argparse, json, math, os, random, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import bpy, bmesh
from mathutils import Vector
from studio import core, materials as M, props, mascot, rivals, toon as T, lights, cameras, render, anim, checks, screens, furniture as F, easing as E
from studio.clock import Timeline, PAD

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--preset", default="tiny"); ap.add_argument("--device", default="CPU"); ap.add_argument("--out", required=True)
ap.add_argument("--probe", type=int, default=0); ap.add_argument("--shots", default=None); ap.add_argument("--mod", nargs=2, type=int, default=None)
ap.add_argument("--frames", default=None); ap.add_argument("--dump", default=None); ap.add_argument("--force", action="store_true")
ap.add_argument("--keep-seq", action="store_true")
a = ap.parse_args(argv)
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
BEATS = [("S01", 14, ["L01"], 0, 8), ("S02", 12, ["L02"], 0, 4), ("S03", 0, [], 0, 28), ("S04", 2, ["L03"], 0, 16),
         ("S05", 14, ["L04"], 0, 4), ("S06", 0, [], 0, 34), ("S07", 6, ["L05"], 0, 6), ("S08", 12, ["L06"], 0, 6),
         ("S09", 0, [], 0, 24), ("S10", 2, ["L07"], 0, 4), ("S11", 2, ["L08"], 0, 6), ("S12", 6, ["L09"], 0, 16),
         ("S13", 2, ["L10"], 0, 26), ("S14", 2, ["L11", "L12", "L13", "L14"], 1, 4),
         ("S15a", 0, [], 0, 22), ("S15b", 0, [], 0, 22), ("S15c", 0, [], 0, 22), ("S15d", 0, [], 0, 22),
         ("S16", 6, ["L15"], 0, 4), ("S17", 2, ["L16"], 0, 8), ("S18", 2, ["L17", "L18"], 4, 6),
         ("S19", 14, ["L19"], 0, 14), ("S20", 10, ["L20"], 0, 8), ("S21", 2, ["L21"], 0, 6),
         ("S22", 4, ["L24"], 4, 4), ("S23", 2, ["L25"], 0, 30), ("S24", 2, ["L26"], 0, 14),
         ("S25", 2, ["L22"], 0, 2), ("S26", 2, ["L23"], 0, 22)]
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
LSTART = {l: F0[s] + lf for l, (s, lf) in LINE_AT.items()}  # film frame where each line starts


def speaking(film):
    for l, st in LSTART.items():
        i = film - st
        if 0 <= i < LEN[l]:
            return WHO[l], MOUTH[l]["open"][i], l
    return None, 0.0, None


SFX = [(F0["S01"] + 8, "slam", 0.6), (F0["S02"], "slide", 0.4), (F0["S03"] + 6, "tap", 0.5), (F0["S03"] + 14, "tap", 0.5),
       (F0["S04"] + LEN["L03"] + 2, "slide", 0.35), (F0["S05"] + 10, "land", 0.55), (F0["S06"] + 2, "whip", 0.6),
       (F0["S08"] + 4, "peek", 0.3), (F0["S13"] + LEN["L10"] + 6, "pop", 0.5), (F0["S13"] + LEN["L10"] + 10, "pop", 0.45),
       (F0["S13"] + LEN["L10"] + 14, "pop", 0.45), (F0["S13"] + LEN["L10"] + 18, "pop", 0.45),
       (F0["S15a"], "typing", 0.35), (F0["S15c"], "typing", 0.35), (F0["S17"] + LEN["L16"] - 6, "fixed", 0.4),
       (F0["S19"] + 4, "slap", 0.5), (F0["S26"] + LEN["L23"] + 4, "whoosh", 0.45)]
if a.dump:
    json.dump({"fps": FPS, "film_frames": TL.film_frames, "res": [1080, 1920],
               "shots": [{"name": s.name, "n": s.n, "film_start": s.film_start} for s in TL.shots],
               "lines": [{"id": k, "who": WHO[k], "film_time": v / FPS} for k, v in sorted(LSTART.items(), key=lambda kv: kv[1])],
               "sfx": [{"film_frame": f, "sfx": n, "gain": g} for f, n, g in SFX]}, open(a.dump, "w"), indent=1)
    print("## DUMP", TL.film_frames, round(TL.film_frames / FPS, 1), "s")
    sys.exit(0)

# ---------------------------------------------------------------- monitor: Claude-style screen, our previous film on it
BM = lambda f: f"bm{max(0, min(700, int(f))):04d}"


def screen_state(sh, cl):
    if sh in ("S15a", "S15b", "S15c", "S15d"):               # montage: the film being built, double speed
        base = {"S15a": 4, "S15b": 120, "S15c": 190, "S15d": 560}[sh]
        return BM(base + cl * 2)
    if sh == "S16":
        return BM(250 + (cl % 40))                           # the shaking, on screen
    if sh == "S17":
        return BM(296 + min(cl, 40))
    if sh == "S20":
        return BM(395 + cl * 1.4)
    if sh == "S18":
        return BM(300 + min(cl, 30))
    return "idle"


state_for = {}
for s in TL.shots:
    for lf, sf in s.scene_frames(pad=True):
        state_for[max(1, sf)] = screen_state(s.name, min(max(lf, 0), s.n - 1))

# ---------------------------------------------------------------- set: the desk at 3 AM, the director asleep on the sofa
core.reset_scene()
F._M.clear()
DZ = 0.74
walnut = M.pbr_texture("MAT_desk_walnut", "american_walnut_veneer", size_m=0.9, tint="#8A5A3C", value=1.1, rough_mul=0.7, coat=0.25)
props.desk(mat=walnut, leg_mat=M.principled("MAT_desk_leg", "#141414", 0.5, metallic=0.6))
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
KB_TOP = DZ + 0.016
core.box("PRP_mouse", (0.06, 0.105, 0.03), (0.29, -0.01, DZ + 0.015), M.principled("MAT_mouse", "#1C1D20", 0.4), bevel=0.013, segments=5)
MUG = Vector((-0.20, -0.13, DZ))
props.mug(tuple(MUG), color="#E9E2D3").rotation_euler.z = rad(200)
props.notebook((0.50, -0.10, DZ), rot_z=rad(-14), cover="#2F4858")
props.pencil((0.40, -0.20, DZ + 0.0036), rot_z=rad(48), color="#D9A441")
props.plant((0.62, 0.20, DZ), pot_color="#B7603C", seed=5, height=0.24)
lm = M.principled("MAT_lamp", "#C9A227", 0.35, metallic=0.9)
core.cylinder("PRP_lamp_base", 0.07, 0.015, (-0.60, 0.14, DZ), lm, bevel=0.003, origin_bottom=True)
core.cylinder("PRP_lamp_stem", 0.008, 0.36, (-0.60, 0.14, DZ + 0.015), lm, origin_bottom=True)
sh_ = core.cylinder("PRP_lamp_shade", 0.085, 0.09, (-0.53, 0.10, DZ + 0.39), lm, radius_top=0.03, segments=40, cap=False)
sh_.rotation_euler = (rad(-28), rad(38), 0)
bulb_m = M.principled("MAT_bulb", "#FFD9A0", 0.3, emission="#FFC98A", emission_strength=14)
core.cylinder("PRP_lamp_bulb", 0.022, 0.03, (-0.52, 0.09, DZ + 0.375), bulb_m)
F.task_chair("chair", (0.78, -0.95, 0), rad(140))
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
lamp = lights.area("LGT_desk_lamp", (-0.50, 0.07, DZ + 0.36), (-0.12, -0.16, DZ), energy=9, size=0.07, color=(1.0, 0.70, 0.42))
glow = lights.area("LGT_screen_glow", (0, SY - 0.01, ZC - 0.03), (0, -1.0, ZC - 0.35), energy=7, size=SW, color=(0.80, 0.86, 1.0), size_y=SHH)
lights.area("LGT_room_fill", (0, -1.4, 2.6), (0, -1.4, 0), energy=26, size=3.0, color=(0.45, 0.58, 1.0))
stage_key = lights.area("LGT_stage_key", (0.30, -0.70, DZ + 0.42), (0.0, -0.20, DZ + 0.04), energy=10, size=0.30, color=(1.0, 0.86, 0.72))
stage_rim = lights.area("LGT_stage_rim", (-0.25, 0.10, DZ + 0.30), (0.0, -0.22, DZ + 0.05), energy=6, size=0.25, color=(0.70, 0.80, 1.0))
w = bpy.data.worlds.new("WORLD_night"); bpy.context.scene.world = w
bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs[0].default_value = (0.012, 0.02, 0.05, 1); bg.inputs[1].default_value = 1.0

# props of the story: the sign, the crew's box, the manual, the director's note
card_tex = os.path.join(HERE, "art", "sign.png")
sign = core.empty("PRP_sign", (0.17, -0.25, DZ))
front = core.plane("PRP_sign_front", 0.085, 0.052, (0, 0, 0.027), M.image_flat("MAT_sign", card_tex, 0.7), parent=sign)
front.rotation_euler.x = rad(74)
core.box("PRP_sign_back", (0.085, 0.002, 0.054), (0, 0.015, 0.026), M.principled("MAT_sign_card", "#F4EFE4", 0.8), parent=sign).rotation_euler.x = rad(-16)
SIGN_AT = sign.location.copy()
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
manual = core.empty("PRP_manual", (-0.235, -0.285, DZ))
book_c = M.image_flat("MAT_manual", os.path.join(HERE, "art", "manual.png"), 0.6)
for sx in (-1, 1):
    pg = core.box(f"PRP_manual_half{sx}", (0.05, 0.068, 0.006), (sx * 0.026, 0, 0.003), M.principled("MAT_pages", "#F3EEE2", 0.8), bevel=0.001, parent=manual)
    pg.rotation_euler.y = rad(-6) * sx
cover = core.plane("PRP_manual_cover", 0.05, 0.068, (0.026, 0, 0.0065), book_c, parent=manual)
cover.rotation_euler.y = rad(-6)
note = core.plane("PRP_note", 0.07, 0.07, (0.24, SY - 0.004, ZC - 0.10), M.image_flat("MAT_note", os.path.join(HERE, "art", "note.png"), 0.7))
note.rotation_euler = (PI / 2, rad(-6), 0)
NOTE_AT = note.location.copy()

# ---------------------------------------------------------------- cast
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
HOME = {"blender": Z(0.06, -0.225), "chatgpt": Z(0.25, -0.20), "grok": Z(-0.07, -0.245), "claude": Z(-0.20, -0.205)}
OFF = {"chatgpt": Z(0.62, -0.16), "grok": Z(-0.07, -0.245) + Vector((0, 0, 0.30)), "claude_hide": Z(-0.215, -0.085)}
CREW_KEYS = [Z(-0.12 + 0.08 * i, -0.01) + Vector((0, 0, 0.016)) for i in range(4)]
CRATE = crate.location.copy()
PH = {"claude": 0, "chatgpt": 3, "blender": 5, "grok": 8, "crew0": 1, "crew1": 2, "crew2": 4, "crew3": 6}


def face(p, t):
    d = Vector(t) - Vector(p)
    return math.atan2(d.x, -d.y)


def mix(a0, a1, k):
    return a0 + ((a1 - a0 + PI) % (2 * PI) - PI) * k


def arc(A_, B_, u, h):
    p = Vector(A_).lerp(Vector(B_), u); p.z += h * 4 * u * (1 - u)
    return p


CAM_FRONT = Vector((0.0, -0.75, DZ + 0.06))                  # where "the audience" is, for cheating faces toward it


def pose(who, sh, cl, n, film):
    """-> loc, yaw, squash v, lean, visible"""
    i = IDX[sh]
    loc, vis, lean = None, True, 0.0
    spk, op, line = speaking(film)
    if who == "blender":
        loc = HOME["blender"].copy()
    elif who == "chatgpt":
        if sh == "S01" or (sh == "S02" and cl < 0):
            vis = False; loc = OFF["chatgpt"].copy()
        elif sh == "S02":
            u = E.ease_out(E.clamp01(cl / 14), 2)
            loc = OFF["chatgpt"].lerp(HOME["chatgpt"], u)
        elif sh == "S04":
            u = E.ease_in(E.clamp01((cl - LEN["L03"]) / 14), 2)
            loc = HOME["chatgpt"].lerp(OFF["chatgpt"], u); vis = u < 0.98
        elif IDX["S04"] < i < IDX["S16"]:
            vis = False; loc = OFF["chatgpt"].copy()
        elif sh in ("S16", "S17") or i >= IDX["S18"]:
            loc = Z(0.30, -0.10) if i < IDX["S22"] else HOME["chatgpt"].copy()   # peeks in from beside the mouse, then joins
        else:
            loc = OFF["chatgpt"].copy(); vis = False
    elif who == "grok":
        if i < IDX["S05"]:
            vis = False; loc = OFF["grok"].copy()
        elif sh == "S05":
            u = E.clamp01(cl / 10)
            loc = OFF["grok"].lerp(HOME["grok"], u * u)
        else:
            loc = HOME["grok"].copy() if i < IDX["S16"] or i >= IDX["S22"] else Z(0.24, -0.09)
    elif who == "claude":
        if i < IDX["S08"]:
            loc = OFF["claude_hide"].copy()
        elif sh == "S08":
            u = E.smooth(E.clamp01((cl - 2) / 12))
            loc = OFF["claude_hide"].lerp(HOME["claude"], u)
            loc.z += 0.008 * math.sin(PI * u)
        else:
            loc = HOME["claude"].copy()
            if IDX["S15a"] <= i <= IDX["S17"]:
                loc = Z(-0.12, -0.13)
    # facing: toward whoever is talking (or the sign / the monitor), cheated half toward the camera
    tgt = None
    if spk and spk != who and spk in HOME:
        tgt = HOME[spk]
    if sh == "S03" and who == "blender":
        tgt = SIGN_AT
    if who != "blender" and sh in ("S09",):
        tgt = HOME["claude"]
    if who == "blender" and sh in ("S09",):
        tgt = HOME["claude"]
    if IDX["S15a"] <= i <= IDX["S17"] or sh == "S20":
        tgt = Vector((0, SY, ZC))
    yaw = 0.0
    if tgt is not None:
        cheat = 0.12 if (IDX["S15a"] <= i <= IDX["S17"] or sh == "S20") else 0.45   # watching the screen: really face it
        yaw = mix(face(loc, tgt), face(loc, CAM_FRONT), cheat)
    else:
        yaw = face(loc, CAM_FRONT) * 0.5
    if sh == "S02" and who == "chatgpt" and cl < 14:
        yaw = rad(70)
    if sh == "S04" and who == "chatgpt" and cl > LEN["L03"]:
        yaw = rad(80)
    # life
    v = 1.0 + 0.012 * math.sin(film * 0.21 + PH[who])
    if spk == who:
        v *= 1.0 + 0.07 * op
        loc = loc + Vector((0, 0, 0.004 * op))
        lean = rad(4) * op
    if who == "grok" and sh == "S05":
        land = cl - 10
        if land >= 0:
            v *= 1.0 - 0.28 * math.exp(-land / 3) * math.cos(land * 0.9)
    if who == "blender" and sh == "S01":
        lean = rad(10) * math.sin(PI * E.clamp01((cl - 2) / 10))   # leans into the slam
    if who == "blender" and sh == "S03":
        lean = rad(9) * abs(math.sin(PI * E.clamp01(cl / 8))) + rad(9) * abs(math.sin(PI * E.clamp01((cl - 8) / 8)))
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


# ---------------------------------------------------------------- cameras (vertical frame; characters are about 9 cm tall)
def cam_state(sh, lf, n):
    t = lf / max(1, n - 1)
    d = E.drift(t, 0.6) if 0 <= t <= 1 else t
    L = lambda p, q: Vector(p).lerp(Vector(q), d)
    h = lambda p, dz=0.045: Vector(p) + Vector((0, 0, dz))
    B, G, K, C = h(HOME["blender"]), h(HOME["chatgpt"]), h(HOME["grok"]), h(HOME["claude"])
    if sh == "S01":    # low, tight on Blender as the sign slams down
        return L(B + Vector((0.07, -0.20, 0.0)), B + Vector((0.06, -0.17, 0.004))), L(B + Vector((0.03, 0, 0)), B + Vector((0.035, 0, 0))), 32, 2.8, B, 0
    if sh == "S02":    # two-shot, ChatGPT slides in from the right
        m = (B + G) / 2
        return L(m + Vector((0.05, -0.34, 0.01)), m + Vector((0.03, -0.30, 0.012))), m, 30, 2.8, G, 0
    if sh == "S03":    # insert: Blender taps the sign
        s = h(SIGN_AT, 0.03)
        return L(s + Vector((-0.06, -0.13, 0.02)), s + Vector((-0.05, -0.11, 0.018))), s + Vector((-0.03, 0, 0)), 40, 2.8, s, 0
    if sh == "S04":    # ChatGPT, deflated, leaves
        return L(G + Vector((-0.06, -0.20, 0.005)), G + Vector((-0.04, -0.17, 0.006))), G, 38, 2.8, G, 0
    if sh == "S05":    # Grok drops in
        return L(K + Vector((0.05, -0.22, 0.03)), K + Vector((0.04, -0.20, 0.02))), K + Vector((0, 0, 0.01)), 30, 2.8, K, 0
    if sh == "S06":    # Grok "makes it edgy": the camera spins once round its own axis, then wobbles
        u = E.clamp01(lf / 16)
        roll = 360 * E.smooth(u) + 6 * math.sin(lf * 1.3) * math.exp(-max(0, lf - 16) / 6) * (lf > 16)
        m = (K + B) / 2
        return L(m + Vector((0.0, -0.40, 0.03)), m + Vector((0.0, -0.34, 0.025))), m, 26, 4.0, m, roll
    if sh == "S07":    # Blender, dizzy
        return L(B + Vector((-0.05, -0.19, 0.01)), B + Vector((-0.04, -0.16, 0.008))), B, 38, 2.8, B, 0
    if sh == "S08":    # Claude peeks out from behind the mug
        return L(C + Vector((0.07, -0.21, 0.012)), C + Vector((0.05, -0.18, 0.01))), C + Vector((0.01, 0, 0)), 36, 2.8, C, 0
    if sh == "S09":    # everyone turns to look at Claude
        m = (C + B + K) / 3
        return L(m + Vector((0.12, -0.44, 0.06)), m + Vector((0.10, -0.40, 0.05))), m, 26, 4.0, C, 0
    if sh == "S10":
        return L(B + Vector((0.04, -0.17, 0.006)), B + Vector((0.035, -0.15, 0.006))), B, 40, 2.8, B, 0
    if sh == "S11":    # Claude and the open manual
        return L(C + Vector((-0.06, -0.18, 0.02)), C + Vector((-0.05, -0.16, 0.018))), C + Vector((0.02, 0, -0.01)), 36, 2.8, C, 0
    if sh == "S12":    # Blender, moved: slow push on the eye
        return L(B + Vector((0.0, -0.17, 0.005)), B + Vector((0.0, -0.12, 0.005))), B + Vector((0.008, 0, 0.002)), 45, 2.8, B, 0
    if sh == "S13":    # the crate opens, the crew jump out
        c = h(CRATE, 0.03)
        return L(c + Vector((0.10, -0.24, 0.06)), c + Vector((0.13, -0.22, 0.05))), L(c + Vector((0.03, 0.02, 0)), c + Vector((0.08, 0.05, 0))), 30, 4.0, c, 0
    if sh == "S14":    # roll call along the keyboard
        k0, k1 = h(CREW_KEYS[0], 0.02), h(CREW_KEYS[3], 0.02)
        p = k0.lerp(k1, E.smooth(t))
        return p + Vector((0.02, -0.17, 0.01)), p, 40, 2.8, p, 0
    if sh in ("S15a", "S15b", "S15c", "S15d"):
        k = "abcd".index(sh[-1])
        if k == 0:     # the crew typing on the keys
            p = h(CREW_KEYS[1], 0.01)      # in front of the keyboard, clear of Claude's body (the old spot was inside it)
            return L(p + Vector((0.07, -0.12, 0.03)), p + Vector((0.05, -0.10, 0.026))), p + Vector((-0.02, 0, 0)), 32, 4.0, p, 0
        if k == 1:     # the screen: the film being built
            sc = Vector((0, SY, ZC))
            return L(sc + Vector((0.10, -0.42, -0.02)), sc + Vector((0.05, -0.36, -0.01))), sc, 40, 5.6, sc, 0
        if k == 2:     # Blender watching, impressed: from the screen side so we see its eye
            return L(B + Vector((0.03, 0.15, 0.02)), B + Vector((0.02, 0.13, 0.02))), B, 36, 2.8, B, 0
        p = h(CREW_KEYS[2], 0.01)   # low across the keyboard toward the glowing screen
        return L(p + Vector((0.16, -0.12, 0.0)), p + Vector((0.12, -0.10, 0.01))), Vector((0, SY, ZC - 0.10)), 30, 4.0, p, 0
    if sh == "S16":    # the review agent at the screen
        p = h(CREW_KEYS[3], 0.012)
        return L(p + Vector((0.08, -0.13, 0.01)), p + Vector((0.06, -0.11, 0.01))), p + Vector((-0.02, 0.06, 0.03)), 36, 2.8, p, 0
    if sh == "S17":
        c = h(Z(-0.12, -0.13))
        return L(c + Vector((0.05, -0.18, 0.012)), c + Vector((0.04, -0.15, 0.01))), c, 38, 2.8, c, 0
    if sh == "S18":    # Grok and ChatGPT whispering beside the mouse
        m = (h(Z(0.24, -0.09)) + h(Z(0.30, -0.10))) / 2
        return L(m + Vector((-0.06, -0.21, 0.01)), m + Vector((-0.04, -0.18, 0.012))), m, 34, 2.8, m, 0
    if sh == "S19":    # the director's note slaps onto the monitor; the lamp warms
        nt = NOTE_AT
        return L(nt + Vector((-0.10, -0.34, -0.03)), nt + Vector((-0.07, -0.28, -0.02))), nt + Vector((-0.04, 0, -0.01)), 36, 4.0, nt, 0
    if sh == "S20":    # over Blender's shoulder: the little film on the monitor
        return L(B + Vector((0.05, 0.06, 0.03)), B + Vector((0.035, 0.08, 0.035))), Vector((0, SY, ZC - 0.03)), 30, 5.6, Vector((0, SY, ZC)), 0
    if sh == "S21":
        return L(C + Vector((0.05, -0.19, 0.01)), C + Vector((0.04, -0.16, 0.01))), C, 38, 2.8, C, 0
    if sh == "S23":    # "...Sure." from the left, ChatGPT soft in the background
        return L(C + Vector((-0.08, -0.17, 0.02)), C + Vector((-0.06, -0.15, 0.018))), C + Vector((0.02, 0, 0)), 36, 2.8, C, 0
    if sh == "S24":    # "No." very close
        return L(C + Vector((0.015, -0.16, 0.006)), C + Vector((0.01, -0.14, 0.006))), C, 42, 2.8, C, 0
    if sh == "S22":    # ChatGPT asks about the subtitles
        return L(G + Vector((-0.05, -0.20, 0.008)), G + Vector((-0.04, -0.17, 0.008))), G, 36, 2.8, G, 0
    if sh == "S25":    # Grok
        return L(K + Vector((0.04, -0.20, 0.012)), K + Vector((0.035, -0.17, 0.012))), K, 36, 2.8, K, 0
    if sh == "S26":    # "This." and the camera starts to pull away and up
        e = E.ease_in(E.clamp01((lf - LEN["L23"]) / 20), 2)
        p0 = C + Vector((0.04, -0.16, 0.01))
        p1 = C + Vector((0.20, -0.75, 0.30))
        return p0.lerp(p1, e), C.lerp(C + Vector((0.12, 0.05, 0.02)), e), 38, E.lerp(2.8, 5.6, e), C, 0


# ---------------------------------------------------------------- keying
scene = render.setup(a.preset, res=(1080, 1920), exposure=1.0, look="AgX - Punchy", motion_blur=True, device=a.device)
cam = cameras.camera("CAM_ns", (0, -1, 1), (0, 0, 0.8), 40, 2.8, (0, 0, 0.8))
focus = bpy.data.objects[cam["focus_empty"]]
scene.camera = cam
anim.begin(1, TL.scene_end + PAD, FPS)
cd = cam.data
for s in TL.shots:
    prev = None
    for lf, sf in s.scene_frames(pad=True):
        cl = min(max(lf, 0), s.n - 1)
        film = s.film_start + cl
        spk, op, line = speaking(film)
        for who, rig in CAST.items():
            loc, yaw, v, lean, vis = pose(who, s.name, cl, s.n, film)
            sc = 1.0 if vis else 0.0
            anim.key(rig, sf, loc=loc, rot=(0, 0, yaw), scale=(sc, sc, sc))
            k = 1 / v ** 0.5
            anim.key(BODY[who], sf, rot=(lean, 0, 0), scale=(k, k, v))
            blink = film % (67 + 7 * (PH[who] % 5)) in (0, 1)
            for e_ in EYES[who]:
                anim.key(e_, sf, scale=(1, 1, 0.12 if blink else 1.0))
            for o_, l0 in zip(LOOK[who], LOOK0[who]):         # gaze: a little toward the speaker side, scanning in the montage
                gx = 0.0015 * math.sin(film * 0.05 + PH[who])
                anim.key(o_, sf, loc=(l0.x + gx, l0.y, l0.z))
        # Blender's pupil spins when dizzy; its eye wells up and a tear rolls when moved
        if BL_PUPIL is not None:
            l0 = LOOK0["blender"][0]
            if s.name == "S07":
                ang = film * 0.6
                anim.key(BL_PUPIL, sf, loc=(l0.x + 0.004 * math.cos(ang), l0.y, l0.z + 0.004 * math.sin(ang)))
        well = 1.0 if s.name in ("S12", "S20") else 0.0
        tu = E.clamp01((cl - 10) / 30) if s.name in ("S12", "S20") else 0.0
        anim.key(tear, sf, loc=TEAR0 + Vector((0, 0, -0.03 * tu * tu)), scale=(well, well, well))
        # Grok's eye darts about
        anim.key(GROK_PUPIL, sf, loc=(GP0.x + 0.0025 * math.sin(film * 0.09), GP0.y, GP0.z + 0.0018 * math.sin(film * 0.13 + 1)))
        # the sign drops and slams in S01
        if s.name == "S01":
            u = E.clamp01(cl / 8)
            anim.key(sign, sf, loc=SIGN_AT + Vector((0, 0, 0.12 * (1 - u * u))), rot=(rad(-25) * (1 - u), 0, 0))
        elif s.name == "S02":
            anim.key(sign, sf, loc=SIGN_AT, rot=(0, 0, 0))
        # the crate flaps open and the crew hop out onto the keyboard (S13), then type (S15)
        oc = E.overshoot(E.clamp01((film - (F0["S13"] + LEN["L10"] + 2)) / 8)) if s.film_start >= F0["S13"] else 0.0
        for h_, sx in flaps:
            anim.key(h_, sf, rot=(0, sx * rad(-130) * oc, 0))
        for i_, c in enumerate(CREW):
            t0_ = F0["S13"] + LEN["L10"] + 6 + 4 * i_
            if film < t0_:
                anim.key(c, sf, loc=CRATE + Vector((0, 0, 0.0)), rot=(0, 0, 0), scale=(0, 0, 0))
            else:
                u = E.clamp01((film - t0_) / 12)
                p = arc(CRATE + Vector((0, 0, 0.02)), CREW_KEYS[i_], u, 0.08)
                hop = 0.0
                if IDX[s.name] >= IDX["S15a"] and IDX[s.name] <= IDX["S15d"]:
                    hop = 0.010 * abs(math.sin(film * 0.55 + i_ * 1.3))
                spk_crew = (spk == "crew") and line in ("L11", "L12", "L13", "L14") and ["L11", "L12", "L13", "L14"].index(line) == i_
                if spk_crew or (line == "L15" and i_ == 3):
                    hop = 0.006 * op
                yaw = face(CREW_KEYS[i_], CAM_FRONT) * 0.6 if IDX[s.name] < IDX["S15a"] or s.name == "S14" else face(CREW_KEYS[i_], Vector((0, SY, ZC))) * 0.8
                anim.key(c, sf, loc=p + Vector((0, 0, hop)), rot=(0, 0, yaw), scale=(0.5, 0.5, 0.5))
        # keys go down under the crew's feet while they type
        for kk, key in enumerate(KEYS[15:30]):
            base_z = 0.014
            press = 0.0
            if IDX["S15a"] <= IDX[s.name] <= IDX["S15d"]:
                press = 0.0025 * (math.sin(film * 1.7 + kk * 0.9) > 0.6)
            key.location.z = base_z - press; key.keyframe_insert("location", index=2, frame=sf)
        # the director's note slaps onto the monitor (S19) and stays
        if IDX[s.name] < IDX["S19"]:
            anim.key(note, sf, loc=NOTE_AT + Vector((0, -0.25, 0.15)), scale=(0, 0, 0))
        elif s.name == "S19":
            u = E.clamp01((cl - 2) / 6)
            anim.key(note, sf, loc=NOTE_AT + Vector((0, -0.25 * (1 - u), 0.15 * (1 - u))), scale=(1, 1, 1))
        else:
            anim.key(note, sf, loc=NOTE_AT, scale=(1, 1, 1))
        # "Warmer": the lamp and the stage key warm up on the word
        warm_at = LSTART["L19"] + int(MOUTH["L19"]["words"][-1][1] * FPS)
        wu = E.smooth((film - warm_at) / 12)
        lamp.data.energy = E.lerp(9, 22, wu); lamp.data.color = (1.0, E.lerp(0.70, 0.58, wu), E.lerp(0.42, 0.28, wu))
        stage_key.data.energy = E.lerp(10, 16, wu); stage_key.data.color = (1.0, E.lerp(0.86, 0.72, wu), E.lerp(0.72, 0.52, wu))
        for L_ in (lamp, stage_key):
            L_.data.keyframe_insert("energy", frame=sf); L_.data.keyframe_insert("color", frame=sf)
        # the director breathes
        anim.key(lump, sf, scale=(0.80, 0.27, 0.21 * (1.0 + 0.035 * math.sin(film * 0.075))))
        pos, look, lens, fstop, fpt, roll = cam_state(s.name, lf, s.n)
        anim.aim(cam, pos, look, sf, roll=rad(roll))
        if prev is not None:                                  # unwrap each axis: a +180/-180 flip would be a full spin in one frame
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
    if s.name == "S06":
        continue                                              # the deliberate spin
    for lf, sf in s.scene_frames(pad=True)[1:]:
        scene.frame_set(sf - 1); r0 = tuple(cam.rotation_euler); scene.frame_set(sf); r1 = tuple(cam.rotation_euler)
        if max(abs(x - y) for x, y in zip(r0, r1)) > rad(20):
            bad.append((s.name, lf))
print("## CAMERA_JUMPS", bad, "MISSING", checks.missing_images())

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
