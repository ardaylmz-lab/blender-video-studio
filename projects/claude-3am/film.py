"""Whatever It Takes — a spec ad for Claude, by Valid. 3 AM, a home desk; four agents climb out of the screen, one stays behind.
blender -b --factory-startup --python-exit-code 1 --python projects/claude-3am/film.py -- --preset look --device GPU --out DIR [--mod K N] [--probe N] [--shots A,B] [--keep-seq] [--dump F]
"""
import argparse, json, math, os, random, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import bpy, bmesh
from mathutils import Vector
from studio import core, materials as M, props, mascot, lights, cameras, render, anim, checks, screens, furniture as F, easing as E
from studio.clock import Timeline, PAD

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--preset", default="tiny"); ap.add_argument("--device", default="CPU"); ap.add_argument("--out", required=True)
ap.add_argument("--probe", type=int, default=0); ap.add_argument("--shots", default=None); ap.add_argument("--mod", nargs=2, type=int, default=None)
ap.add_argument("--keep-seq", action="store_true"); ap.add_argument("--dump", default=None); ap.add_argument("--force", action="store_true")
a = ap.parse_args(argv)
t0 = time.time()
FPS, rad, PI = 24, math.radians, math.pi
SCRIPT = json.load(open(os.path.join(HERE, "script.json")))
WHO = {l["id"]: l["who"] for l in SCRIPT["lines"]}
MOUTH = {l["id"]: json.load(open(os.path.join(HERE, "audio", "lines", l["id"] + "_mouth.json"))) for l in SCRIPT["lines"]}


def wf(line, word, nth=0):
    """Film-frame offset inside a line where its nth word starting with `word` begins."""
    hits = [w for w in MOUTH[line]["words"] if w[0].lower().startswith(word.lower())]
    return int(round(hits[nth][1] * FPS))


def ll(line):
    o = MOUTH[line]["open"]
    return max(k for k, x in enumerate(o) if x > 0.05) + 1


c1, c2, c4, c7, c8 = wf("L1", "Great"), wf("L2", "We're"), wf("L4", "One", 1), wf("L7", "Let"), wf("L8", "No")
# (shot, frames, line, local frame where the line (or its continuation) is at `line_t`, line_t seconds)
SH = [("S0", 44, None, 0, 0), ("S1", 50, None, 0, 0), ("S2", 36, None, 0, 0),
      ("S3a", 4 + c1 - 2, "L1", 4, 0), ("S3b", ll("L1") - c1 + 6, "L1", 0, (c1 - 2) / FPS),
      ("S4a", 6 + c2 - 2, "L2", 6, 0), ("S4b", ll("L2") - c2 + 6, "L2", 0, (c2 - 2) / FPS),
      ("S5", ll("L3") + 8, "L3", 4, 0),
      ("S6a", 6 + c4 - 3, "L4", 6, 0), ("S6b", ll("L4") - c4 + 12, "L4", 0, (c4 - 3) / FPS),
      ("S7", ll("L5") + 14, "L5", 8, 0), ("S8", ll("L6") + 8, "L6", 4, 0),
      ("S9a", 4 + c7 - 3, "L7", 4, 0), ("S9b", max(60, ll("L7") - c7 + 34), "L7", 0, (c7 - 3) / FPS),
      ("S10", 30, None, 0, 0), ("S11a", 4 + c8 - 3, "L8", 4, 0), ("S11b", 56, "L8", 0, (c8 - 3) / FPS),
      ("S12", 44, None, 0, 0), ("S13", 62, None, 0, 0), ("S14", 92, None, 0, 0), ("S15", 56, None, 0, 0)]
TL = Timeline([(s[0], s[1]) for s in SH], FPS)
IDX = {s[0]: i for i, s in enumerate(SH)}
LINE_START = {}
for name, n, line, off, lt in SH:
    if line and line not in LINE_START:
        LINE_START[line] = TL[name].film_start + off - lt * FPS


for _d in MOUTH.values():                                    # 5-frame average: speech drives the body, it must not rattle it
    o = _d["open"]; _d["open"] = [sum(o[max(0, k - 2):k + 3]) / len(o[max(0, k - 2):k + 3]) for k in range(len(o))]


def speaking(film):
    for line, st in LINE_START.items():
        i = int(film - st); d = MOUTH[line]
        if 0 <= i < len(d["open"]):
            return WHO[line], d["open"][i], d["shape"][i]
    return None, 0.0, 0.0


def ui_state(sh, cl, film):
    """Screen state: icons on the chat box (bit 1 prof, 2 lead, 4 cool, 8 captain), spinner, usage %, done, tear phase."""
    i, spin, pct, done, tear = IDX[sh], (film // 7) % 4, 97, 0, 0
    if sh == "S0":
        mask = 15
    elif sh == "S1":
        mask = 15 if cl < 12 else 13
    elif sh == "S2":
        mask = 12 if cl < 6 else 8 if cl < 12 else 0
    elif i < IDX["S11b"]:
        mask = 0
    elif sh == "S11b":
        mask = (1 if cl >= 18 else 0) | (4 if cl >= 24 else 0) | (2 if cl >= 44 else 0)
    else:
        mask = 7
    if sh == "S13":
        pct = 97 - int(23 * E.clamp01((cl - 10) / 30))
    elif sh == "S14":
        if cl < 30:
            pct = 74 + int(cl * 25 / 30)
        else:
            pct, done, tear = 99, 1, 1 + ((cl - 30) // 3) % 7
    elif sh == "S15":
        pct, done, tear = 99, 1, 1 + (cl // 3) % 7
    return f"ui_{mask}_{spin}_{pct}_{done}_{tear}"


state_for = {}
for s in TL.shots:
    for lf, sf in s.scene_frames(pad=True):
        cl = min(max(lf, 0), s.n - 1)
        state_for[max(1, sf)] = ui_state(s.name, cl, s.film_start + cl)
SFX = [("S1", 12, "pop", 0.5), ("S1", 44, "thud", 0.2), ("S2", 0, "pop", 0.4), ("S2", 6, "pop", 0.4), ("S2", 12, "pop", 0.4), ("S2", 26, "thud", 0.3),
       ("S4a", 2, "alarm", 0.3), ("S8", 8, "scamper", 0.4), ("S10", 4, "sniff", 0.4),
       ("S11b", 4, "whoosh", 0.3), ("S11b", 10, "whoosh", 0.3), ("S11b", 28, "whoosh", 0.35), ("S13", 10, "dissolve", 0.5), ("S13", 46, "captap", 0.5),
       ("S14", 30, "chime", 0.45), ("S15", 30, "birds", 0.25)]
if a.dump:
    json.dump({"fps": FPS, "film_frames": TL.film_frames, "states": sorted(set(state_for.values())),
               "shots": [{"name": s.name, "n": s.n, "film_start": s.film_start} for s in TL.shots],
               "lines": [{"id": k, "who": WHO[k], "film_time": v / FPS} for k, v in LINE_START.items()],
               "sfx": [{"film_frame": TL[sh].film_start + lf, "sfx": n, "gain": g} for sh, lf, n, g in SFX]}, open(a.dump, "w"), indent=1)
    print("## DUMP", TL.film_frames, round(TL.film_frames / FPS, 2), [(s[0], s[1]) for s in SH])
    sys.exit(0)

# ---------------------------------------------------------------- set: a home desk at 3 AM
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
scr = core.plane("PRP_screen", SW, SHH, (0, SY, ZC), screens.sequence_material("MAT_ui_seq", SEQ, TL.scene_end + PAD, strength=2.2))
scr.rotation_euler.x = PI / 2


def S(px, py, out=0.0):
    """World point on the screen for a layout pixel (1600 x 900), `out` metres in front of the glass."""
    return Vector((-SW / 2 + px / 1600 * SW, SY - out, ZC + SHH / 2 - py / 900 * SHH))


# keyboard, mouse and the usual desk things
kb = core.empty("PRP_keyboard", (0.0, 0.0, DZ))
core.box("PRP_kb_base", (0.37, 0.125, 0.012), (0, 0, 0.006), M.principled("MAT_kb", "#2A2B2E", 0.45, metallic=0.6), bevel=0.003, parent=kb)
bm = bmesh.new()
for r_ in range(5):
    for c_ in range(15):
        g = bmesh.ops.create_cube(bm, size=1.0)
        for v in g["verts"]:
            v.co.x = v.co.x * 0.0185 + (c_ - 7) * 0.0232; v.co.y = v.co.y * 0.0175 + (2 - r_) * 0.0222; v.co.z = v.co.z * 0.004 + 0.014
core.add_bevel(core._finish("PRP_kb_keys", bm, M.principled("MAT_keys", "#101012", 0.5), True, kb), 0.0012, 2)
core.box("PRP_mouse", (0.06, 0.105, 0.03), (0.29, -0.01, DZ + 0.015), M.principled("MAT_mouse", "#1C1D20", 0.4), bevel=0.013, segments=5)
props.mug((-0.39, 0.03, DZ), color="#E9E2D3").rotation_euler.z = rad(200)
props.notebook((0.50, -0.10, DZ), rot_z=rad(-14), cover="#2F4858")
props.pencil((0.40, -0.20, DZ + 0.0036), rot_z=rad(48), color="#D9A441")
props.plant((0.62, 0.20, DZ), pot_color="#B7603C", seed=5, height=0.24)
props.sticky_pad((-0.30, -0.24, DZ), "#F2D24B", rot_z=rad(12), sheets=0.006)
# desk lamp (the one warm light left on)
lm = M.principled("MAT_lamp", "#C9A227", 0.35, metallic=0.9)
core.cylinder("PRP_lamp_base", 0.07, 0.015, (-0.60, 0.14, DZ), lm, bevel=0.003, origin_bottom=True)
core.cylinder("PRP_lamp_stem", 0.008, 0.36, (-0.60, 0.14, DZ + 0.015), lm, origin_bottom=True)
sh_ = core.cylinder("PRP_lamp_shade", 0.085, 0.09, (-0.53, 0.10, DZ + 0.39), lm, radius_top=0.03, segments=40, cap=False)
sh_.rotation_euler = (rad(-28), rad(38), 0)
core.cylinder("PRP_lamp_bulb", 0.022, 0.03, (-0.52, 0.09, DZ + 0.375), M.principled("MAT_bulb", "#FFD9A0", 0.3, emission="#FFC98A", emission_strength=14))
F.task_chair("chair", (0.78, -0.95, 0), rad(140))
# the sleeper: sofa at the far wall, a pillow, a blanket lump, a tuft of hair
F.sofa("sofa", (-0.35, -3.05, 0), PI, color="#5E6A73")
SLP = Vector((-0.30, -2.96, 0.66))
core.box("PRP_pillow", (0.44, 0.50, 0.13), (-1.05, -2.96, 0.60), M.principled("MAT_pillow", "#E8E1D3", 0.9, sheen=0.4), bevel=0.05, segments=5).rotation_euler.y = rad(-9)
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=1.0)
for v in bm.verts:                                   # a body under a blanket: shoulder, waist, hip, knees
    prof_ = 0.72 + 0.28 * math.exp(-((v.co.x + 0.55) / 0.28) ** 2) + 0.20 * math.exp(-((v.co.x - 0.05) / 0.25) ** 2) - 0.10 * math.exp(-((v.co.x + 0.2) / 0.15) ** 2)
    v.co.z = max(v.co.z, -0.3) * prof_; v.co.y *= 0.85 + 0.15 * prof_
lump = core._finish("PRP_blanket", bm, M.principled("MAT_blanket", "#B9C4CC", 0.95, sheen=0.7), True, None, (-0.22, -2.97, 0.62))
lump.scale = (0.80, 0.27, 0.21)
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=10, radius=1.0)
hair = core._finish("PRP_hair", bm, M.principled("MAT_hair", "#3A2318", 0.6, sheen=0.5), True, None, (-1.0, -2.97, 0.715)); hair.scale = (0.13, 0.115, 0.10)
F.floor_lamp("floor_lamp", (1.25, -3.25, 0), on=True)
lights.area("LGT_night_lamp", (1.2, -3.1, 1.25), (0.2, -3.0, 0.6), energy=10, size=0.4, color=(1.0, 0.66, 0.38))
# light: moon through blinds, the lamp, the screen
moon = lights.window_key((0.0, -0.6, DZ), azimuth_deg=68, elevation_deg=27, strength=1.6, color=(0.50, 0.66, 1.0), angle_deg=0.8, gobo="blinds_plant", gobo_dist=2.4)
lamp = lights.area("LGT_desk_lamp", (-0.50, 0.07, DZ + 0.36), (-0.12, -0.16, DZ), energy=9, size=0.07, color=(1.0, 0.70, 0.42))
glow = lights.area("LGT_screen_glow", (0, SY - 0.01, ZC - 0.03), (0, -1.0, ZC - 0.35), energy=7, size=SW, color=(0.80, 0.86, 1.0), size_y=SHH)
top = lights.area("LGT_room_fill", (0, -1.4, 2.6), (0, -1.4, 0), energy=26, size=3.0, color=(0.45, 0.58, 1.0))
dawn = lights.area("LGT_dawn", (2.6, -1.2, 1.9), (-0.2, -1.8, 0.7), energy=0.0, size=1.6, color=(1.0, 0.52, 0.22))
w = bpy.data.worlds.new("WORLD_night"); bpy.context.scene.world = w
bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs[0].default_value = (0.012, 0.02, 0.05, 1); bg.inputs[1].default_value = 1.0

# ---------------------------------------------------------------- cast
KINDS = {"lead": "plain", "prof": "prof", "cool": "cool", "captain": "captain"}
PH = {"lead": 0, "prof": 3, "cool": 5, "captain": 8}        # fixed per-agent phase; never hash(): it changes per process
A = {k: mascot.agent(k, (0, 0, DZ), v) for k, v in KINDS.items()}
BODY = {k: bpy.data.objects[r["body"]] for k, r in A.items()}
LEGS = {k: [bpy.data.objects[n] for n in r["legs"]] for k, r in A.items()}
LEG0 = {k: [o.location.copy() for o in v] for k, v in LEGS.items()}
EYES = {k: [bpy.data.objects[n] for n in r["eyes"]] for k, r in A.items()}
MOU = {k: (bpy.data.objects[r["mouth"]] if r["mouth"] else None) for k, r in A.items()}
tear_m = M.principled("MAT_tear", "#9CCBF5", 0.15, emission="#9CCBF5", emission_strength=1.2)
TEARS = {}
for k in ("lead", "prof", "cool"):
    TEARS[k] = [core.box(f"HERO_{k}_tear{sx}", (0.0042, 0.0016, 0.0085), (sx * 0.0178, -mascot.D / 2 - 0.0022, 0.04), tear_m, bevel=0.0015, segments=3, parent=BODY[k]) for sx in (-1, 1)]
Z = lambda x, y: Vector((x, y, DZ))
MARK = {"prof": Z(-0.17, -0.17), "lead": Z(-0.05, -0.225), "captain": Z(0.085, -0.20), "cool": Z(0.205, -0.15)}
C = MARK["captain"]
LH, LG = C + Vector((-0.125, 0.0, 0)), C + Vector((-0.118, 0.0, 0))          # lead: beside the captain, then pressed against him
P3, K3 = C + Vector((-0.07, -0.125, 0)), C + Vector((0.125, -0.02, 0))     # prof and cool join the huddle
EXIT = {"prof": S(535, 690), "lead": S(587, 690), "cool": S(639, 690), "captain": S(691, 690)}
G = Vector((0.02, -0.19, DZ + 0.04))
HATR = C + Vector((0.01, 0.0, 0.0))


def face(p, t):
    d = Vector(t) - Vector(p)
    return math.atan2(d.x, -d.y)


def mix(a0, a1, k):
    """Turn from heading a0 toward a1 by fraction k, the short way round."""
    dlt = (a1 - a0 + PI) % (2 * PI) - PI
    return a0 + dlt * k


def tilt(yaw, wx, wy, ang):
    """Lean a body by `ang` toward a world direction, whatever way it faces. -> (lean, roll)"""
    lx = wx * math.cos(yaw) + wy * math.sin(yaw); ly = -wx * math.sin(yaw) + wy * math.cos(yaw)
    return -ly * ang, lx * ang


CHEAT = 0.5          # two characters talking turn this far toward the camera instead of standing in pure profile


def arc(A_, B_, u, h):
    p = Vector(A_).lerp(Vector(B_), u); p.z += h * 4 * u * (1 - u)
    return p


def land(cl, t1, depth=0.24, dur=7):
    q = (cl - t1) / dur
    return 1.0 - depth * (1 - q) ** 2 if 0 <= q <= 1 else 1.0


def out_of_screen(nm, cl, t0_, dur, to):
    """Fly out of the glass and grow to full size. -> (loc, scale) or None before t0."""
    u = (cl - t0_) / dur
    if u < 0:
        return None
    if u >= 1:
        return Vector(to), 1.0
    return arc(EXIT[nm] + Vector((0, -0.02, 0)), to, E.smooth(u) * 0.3 + u * 0.7, 0.05), E.lerp(0.2, 1.0, E.clamp01(u * 1.7))


def into_screen(nm, cl, t0_, dur, frm):
    u = (cl - t0_) / dur
    if u < 0:
        return Vector(frm), 1.0
    if u >= 1:
        return Vector(frm), 0.0
    return arc(frm, EXIT[nm] + Vector((0, -0.02, 0)), u, 0.09), E.lerp(1.0, 0.2, E.clamp01((u - 0.45) / 0.55))


def pose(nm, sh, cl, n, film):
    """-> dict(loc, yaw, lean, roll, v, s, cry, eye, run) for one agent on one frame."""
    i = IDX[sh]
    d = dict(loc=MARK[nm].copy(), yaw=PI, lean=0.0, roll=0.0, v=1.0, s=1.0, cry=False, eye=None, run=0.0)
    who, op, _ = speaking(film)
    sp = MARK.get(who, G) if who else G
    # ---- where
    if sh == "S0":
        d["s"] = 0.0; return d
    if sh == "S1":
        if nm != "lead":
            d["s"] = 0.0; return d
        d["yaw"] = 0.0
        if cl < 12:
            d["s"] = 0.0
        elif cl < 28:                                              # squeezes out of the glass and looks around
            u = E.smooth((cl - 12) / 9)
            d["loc"] = EXIT[nm] + Vector((0, 0.03 - 0.075 * u, -0.01)); d["s"] = E.lerp(0.2, 0.72, u)
            d["yaw"] = rad(26) * math.sin((cl - 20) * 0.55) if cl > 20 else 0.0
        else:
            u = E.clamp01((cl - 28) / 15)
            d["loc"] = arc(EXIT[nm] + Vector((0, -0.045, -0.01)), MARK[nm], u, 0.055); d["s"] = E.lerp(0.72, 1.0, E.clamp01(u * 2))
            d["v"] = land(cl, 43); d["lean"] = rad(14) * (1 - u) if u < 1 else 0
        return d
    if sh == "S2":
        if nm == "lead":
            d["yaw"] = PI * E.smooth(cl / 8); return d
        t0_ = {"prof": 0, "cool": 6, "captain": 12}[nm]
        r = out_of_screen(nm, cl, t0_, 14, MARK[nm])
        if r is None:
            d["s"] = 0.0; return d
        d["loc"], d["s"] = r
        d["yaw"] = PI * E.smooth((cl - t0_ - 15) / 7)
        d["v"] = land(cl, t0_ + 14, 0.36 if nm == "captain" else 0.24, 9 if nm == "captain" else 7)
        if nm == "captain" and cl >= t0_ + 14:
            d["roll"] = rad(9) * math.sin((cl - t0_ - 14) * 0.9) * math.exp(-(cl - t0_ - 14) / 5)
        return d
    if nm == "lead":
        if sh == "S8":
            u = E.smooth((cl - 6) / 18)
            d["loc"] = MARK[nm].lerp(LH, u); d["loc"].z += 0.012 * abs(math.sin(u * PI * 4)) * (0 < u < 1); d["run"] = float(0 < u < 1)
        elif sh == "S9a":
            d["loc"] = LH.copy()
        elif sh == "S9b":
            d["loc"] = LH.lerp(LG, E.ease_out((cl - 10) / 6, 2))
        elif sh in ("S10", "S11a"):
            d["loc"] = LG.lerp(LH, E.smooth((cl - 14) / 12)) if sh == "S11a" else LG.copy()
        elif sh == "S11b":
            bump = 0.03 * math.sin(PI * E.clamp01((cl - 22) / 7))
            d["loc"], d["s"] = into_screen(nm, cl, 28, 16, LH + Vector((-0.004, 0.02, 0)))
            if cl < 28:
                d["loc"] = LH + Vector((-bump * 0.3, bump, 0))
        elif i > IDX["S11b"]:
            d["s"] = 0.0
    elif nm in ("prof", "cool"):
        tgt, t0_ = (P3, 2) if nm == "prof" else (K3, 7)
        if sh == "S10":
            u = E.smooth((cl - t0_) / 13)
            d["loc"] = MARK[nm].lerp(tgt, u); d["loc"].z += 0.01 * abs(math.sin(u * PI * 3)) * (0 < u < 1); d["run"] = float(0 < u < 1)
        elif sh == "S11a":
            d["loc"] = tgt.copy()
        elif sh == "S11b":
            d["loc"], d["s"] = into_screen(nm, cl, 4 if nm == "prof" else 10, 14, tgt)
        elif i > IDX["S11b"]:
            d["s"] = 0.0
        if sh == "S4b" and nm == "prof":
            d["loc"].z += 0.014 * abs(math.sin(cl * 0.42)) * (cl < 44)
    else:                                                          # captain
        if sh == "S7":
            d["loc"] = C + Vector((0, 0.03 * E.smooth((cl - 2) / 9), 0))
        elif sh == "S11b":
            d["loc"] = C + Vector((-0.03 * math.sin(PI * E.clamp01((cl - 21) / 8)), 0, 0))
        elif sh == "S13" and cl >= 44:
            d["s"] = 0.0
        elif i > IDX["S13"]:
            d["s"] = 0.0
    # ---- which way (PI = toward the screen)
    p = d["loc"]
    if i <= IDX["S4a"]:
        d["yaw"] = PI
        if sh == "S3b":
            d["yaw"] = mix(PI, face(p, MARK["lead"]), 0.2 * E.smooth((cl - 8) / 10)) if nm == "cool" else mix(PI, face(p, MARK["cool"]), 0.7)
    elif sh == "S4b":
        d["yaw"] = mix(PI, face(p, G), 0.18 * E.smooth((cl - 34) / 10)) + rad(7) * math.sin(cl * 0.35) * (cl > 40) if nm == "prof" else mix(PI, face(p, MARK["prof"]), 0.75)
    elif sh in ("S5", "S6a"):
        d["yaw"] = mix(PI, face(p, MARK["prof"]), 0.5 if nm == "lead" else 0.8) if nm != "prof" else mix(PI, face(p, MARK["lead"]), 0.4)
        if nm == "prof" and sh == "S6a":
            d["lean"] = rad(7)
    elif sh == "S6b":
        d["yaw"] = mix(PI, face(p, G), 0.45) + rad(10) * math.sin(cl * 0.12 + PH[nm] % 5)
        d["lean"] = rad(9) * E.smooth((cl - 26) / 16)
    elif sh == "S7":
        d["yaw"] = PI if nm == "captain" else mix(PI, face(p, C), 0.7)
    elif sh in ("S8", "S9a", "S9b", "S10", "S11a"):
        if nm == "lead":
            d["yaw"] = mix(face(p, C), PI, CHEAT)
            if sh == "S8":
                d["yaw"] = mix(PI, mix(face(LH, C), PI, CHEAT), E.smooth((cl - 4) / 12)) + rad(13) * math.sin(cl * 0.8) * (26 < cl < 60)
            hug = (E.ease_out((cl - 10) / 6, 2) if sh == "S9b" else 1.0 if sh == "S10" else 1 - E.smooth((cl - 12) / 12) if sh == "S11a" else 0.0)
            d["lean"], d["roll"] = rad(9) * hug + rad(1.4) * math.sin(film * 0.4) * hug, 0.0     # head down, crying; no contact
            d["cry"] = sh in ("S10", "S11a") or (sh == "S9b" and cl > 14)
        elif nm == "captain":
            d["yaw"] = mix(face(p, LH), PI, CHEAT) if sh != "S8" else mix(PI, mix(face(p, LH), PI, CHEAT), E.smooth((cl - 14) / 14))
            hug = (E.ease_out((cl - 12) / 8, 2) if sh == "S9b" else 1.0 if sh == "S10" else 1 - E.smooth(cl / 10) if sh == "S11a" else 0.0)
            d["lean"], d["roll"] = rad(5) * hug, 0.0
            if sh == "S11a":
                d["yaw"] = mix(d["yaw"], PI, 0.5 * E.smooth((cl - 6) / 14))
        else:
            d["yaw"] = mix(PI, face(p, C), 0.7) if sh not in ("S10", "S11a") else face(p, C + Vector((-0.03, 0, 0)))
            d["cry"] = (sh == "S10" and cl > 10) or sh == "S11a" or sh == "S9b"
            if sh in ("S10", "S11a"):
                d["lean"] = rad(10) * E.smooth((cl - 12) / 8) if sh == "S10" else rad(10)
    elif sh == "S11b":
        if nm == "captain":
            d["yaw"] = mix(face(p, LH), PI, E.smooth((cl - 30) / 10)); d["lean"] = rad(12) * math.sin(PI * E.clamp01((cl - 21) / 8))
        elif nm == "lead":
            d["yaw"] = mix(face(p, C), 0.0, E.smooth((cl - 30) / 6)); d["cry"] = True
        else:
            d["yaw"] = PI; d["cry"] = True
    elif sh == "S12":
        d["yaw"] = PI * (1 - E.overshoot(E.clamp01((cl - 4) / 16), amp=0.1)) if cl > 4 else PI
    elif sh == "S13":
        d["yaw"] = 0.0; d["lean"] = rad(10) * math.sin(PI * E.clamp01((cl - 1) / 9))
    # ---- alive: breathing, speech
    d["v"] *= 1.0 + 0.012 * math.sin(film * 0.21 + (PH[nm] % 7))
    if who == nm:
        d["v"] *= 1.0 + 0.05 * op; d["loc"].z += 0.003 * op
    if d["cry"]:
        d["v"] *= 1.0 + 0.014 * math.sin(film * 0.42 + PH[nm])
    return d


# the captain in blocks: same volume as the toy, each block leaves on its own clock
vox_root = core.empty("RIG_vox", tuple(C))
vox_m = M.principled("MAT_vox", "#F0560E", 0.4, emission="#FF7A2E", emission_strength=0.9)
VOX, rnd = [], random.Random(11)
W_, H_, D_, LEG_ = mascot.W, mascot.H, mascot.D, mascot.LEG


def vox(size, loc, zf):
    o = core.box(f"FX_vox{len(VOX)}", size, loc, vox_m, bevel=0.0012, segments=2, parent=vox_root)
    VOX.append((o, Vector(loc), 10 + zf * 27 + rnd.uniform(0, 6), Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(0.7, 1.4))), rnd.uniform(-3, 3)))


for ix in range(8):
    for iy in range(4):
        for iz in range(5):
            vox((W_ / 8, D_ / 4, H_ / 5), ((ix - 3.5) * W_ / 8, (iy - 1.5) * D_ / 4, LEG_ + (iz + 0.5) * H_ / 5), (LEG_ + iz * H_ / 5) / (LEG_ + H_))
for x in (-0.031, -0.0145, 0.0145, 0.031):
    for iy in range(3):
        for iz in range(2):
            vox((0.0115, D_ * 0.74 / 3, LEG_ / 2), (x, (iy - 1) * D_ * 0.74 / 3, (iz + 0.5) * LEG_ / 2), iz * 0.12)
for sx in (-1, 1):
    vox((0.011, 0.024, 0.017), (sx * (W_ / 2 + 0.0045), 0, LEG_ + H_ * 0.40), 0.5)
CAP_MESH = [o for o in bpy.data.objects if o.name.startswith(("HERO_captain_body", "HERO_captain_nub", "HERO_captain_leg"))]
CAP_FEAT = EYES["captain"] + [MOU["captain"], bpy.data.objects["HERO_captain_bar"]]
CAP_HAT = bpy.data.objects["RIG_captain_hat"]
hat = core.empty("PRP_hat_left", tuple(HATR))
core.cylinder("PRP_hat_band", 0.024, 0.008, (0, 0, 0), M.principled("MAT_hat_w", "#F2F0EA", 0.6), segments=40, parent=hat, origin_bottom=True)
core.cylinder("PRP_hat_top", 0.033, 0.008, (0, 0, 0.008), M.principled("MAT_hat_g", "#3A3A3E", 0.8), segments=40, bevel=0.0025, radius_top=0.035, parent=hat, origin_bottom=True)
HAT_TOP = C + Vector((0.006, -0.002, LEG_ + H_))


def cam_state(sh, lf, n):
    t = lf / max(1, n - 1)
    d = E.drift(t, 0.6) if 0 <= t <= 1 else t
    L = lambda p, q: Vector(p).lerp(Vector(q), d)
    fp = lambda nm, h=0.047: MARK[nm] + Vector((0, 0, h))
    z = lambda x, y, h: Vector((x, y, DZ + h))
    if sh == "S0":      # the order, long enough to read: a straight slow push and nothing else
        return S(950, 452, E.lerp(0.205, 0.175, t)), S(950, 452), 55, 8.0, S(950, 452), 0
    if sh == "S1":      # same frame as the end of S0, then pull back as the first agent squeezes out of the glass
        e = E.smooth(E.clamp01((t - 0.04) / 0.96))
        pos = Vector(S(950, 452, 0.175)).lerp(z(-0.02, -0.56, 0.20), e)
        look = Vector(S(950, 452)).lerp(z(-0.06, -0.02, 0.13), e)
        return pos, look, E.lerp(55, 40, e), E.lerp(8.0, 4.0, e), Vector(S(950, 452)).lerp(MARK["lead"] + Vector((0, 0.1, 0.1)), e), 0
    if sh == "S2":      # low and from the side: three more tumble down
        return L(z(-0.52, -0.34, 0.055), z(-0.44, -0.43, 0.075)), L(z(0.02, -0.08, 0.12), z(0.03, -0.17, 0.05)), 32, 2.8, G, 2
    if sh == "S3a":     # over their shoulders: the order on the screen
        return L(z(0.15, -0.66, 0.085), z(0.10, -0.58, 0.075)), L(z(0.03, 0.0, 0.17), z(0.02, 0.0, 0.18)), 35, 5.6, z(0.0, -0.05, 0.1), -2
    if sh == "S3b":
        return L(z(0.37, 0.11, 0.055), z(0.33, 0.09, 0.06)), fp("cool") + Vector((-0.02, 0, 0)), 55, 2.8, fp("cool"), 2
    if sh == "S4a":     # insert: the ring is red
        return L(S(1040, 838, 0.19) + Vector((0.03, 0, 0.01)), S(1062, 842, 0.12)), L(S(1040, 838), S(1066, 842)), 60, 4.0, S(1066, 840), -3
    if sh == "S4b":
        return L(z(-0.37, 0.11, 0.055), z(-0.31, 0.09, 0.064)), fp("prof") + Vector((0.02, 0, 0.004)), 55, 2.8, fp("prof"), -2
    if sh == "S5":
        return L(z(0.03, 0.09, 0.05), z(-0.02, 0.07, 0.056)), fp("lead"), 65, 2.8, fp("lead"), 0
    if sh == "S6a":
        return L(z(-0.245, 0.13, 0.032), z(-0.225, 0.10, 0.036)), fp("prof", 0.042), 75, 2.8, fp("prof"), 2
    if sh == "S6b":     # all four, the dark room and the sleeper behind them
        return L(z(0.03, 0.16, 0.115), z(0.02, 0.09, 0.09)), G + Vector((0, 0, 0.0)), 35, 2.8, G, 0
    if sh == "S7":
        return L(z(0.20, 0.11, 0.05), z(0.165, 0.09, 0.056)), fp("captain") + Vector((0, 0.015, 0)), 65, 2.8, fp("captain") + Vector((0, 0.03, 0)), -2
    if sh == "S8":      # she runs to him
        return L(z(-0.13, 0.10, 0.065), z(-0.01, 0.06, 0.055)), L(fp("lead"), (LH + C) / 2 + Vector((0, 0, 0.042))), 50, 2.8, L(fp("lead"), LH + Vector((0, 0, 0.045))), 0
    if sh == "S9a":     # past her, on him
        return L(z(-0.19, 0.07, 0.07), z(-0.16, 0.05, 0.064)), C + Vector((-0.01, 0, 0.046)), 70, 2.8, C + Vector((0, 0, 0.048)), 2
    if sh == "S9b":     # the hug
        m = (LG + C) / 2 + Vector((0, 0, 0.04))
        return L(z(0.05, 0.13, 0.05), z(0.03, 0.07, 0.048)), m, 45, 2.8, m, 0
    if sh == "S10":     # everyone piles in; orbit
        m = C + Vector((-0.02, -0.03, 0.04)); ang = rad(E.lerp(205, 160, d)); r = E.lerp(0.36, 0.30, d)
        return m + Vector((r * math.sin(ang), -r * math.cos(ang), E.lerp(0.06, 0.03, d))), m, 50, 2.8, m, 0
    if sh == "S11a":    # low, looking up at him
        return L(z(-0.02, 0.05, 0.022), z(0.0, 0.01, 0.026)), C + Vector((-0.02, 0, 0.05)), 40, 2.8, C + Vector((0, 0, 0.05)), -3
    if sh == "S11b":    # wide from the side: back into the glass, one by one
        return L(z(0.56, -0.36, 0.13), z(0.50, -0.28, 0.15)), L(z(0.02, -0.06, 0.12), z(0.0, 0.0, 0.15)), 30, 2.8, C + Vector((0, 0.08, 0.1)), 2
    if sh == "S12":     # he turns to her; focus goes to the sofa
        r_ = E.smooth(E.clamp01((t - 0.35) / 0.4))
        return L(z(0.21, 0.03, 0.10), z(0.19, -0.01, 0.092)), L(C + Vector((-0.06, -0.2, 0.06)), Vector((-0.75, -2.9, 0.72))), 50, 2.0, (C + Vector((0, 0, 0.05))).lerp(SLP, r_), 0
    if sh == "S13":     # he comes apart
        return L(z(0.03, -0.52, 0.05), z(0.07, -0.46, 0.065)), L(C + Vector((0, 0, 0.05)), C + Vector((0, 0, 0.072))), 55, 2.8, C + Vector((0, 0, 0.05)), 0
    if sh == "S14":     # inside the interface: the answer, then close on the three who are left
        e1, e2 = E.smooth(E.clamp01(t / 0.32)), E.smooth(E.clamp01((t - 0.56) / 0.40))
        pos = Vector(S(790, 610, 0.50)).lerp(S(668, 650, 0.215), e1).lerp(S(628, 690, 0.105), e2) + Vector((0.01 * (1 - e1), 0, 0))
        look = Vector(S(790, 610)).lerp(S(668, 650), e1).lerp(S(628, 692), e2)
        return pos, look, 50, 5.6, S(640, 680), E.lerp(2, 0, e1)
    if sh == "S15":     # morning on the cap; she stirs
        r_ = E.smooth(E.clamp01((t - 0.5) / 0.3))
        return L(z(-0.02, 0.10, 0.045), z(0.05, 0.07, 0.04)), L(HATR + Vector((0, -0.1, 0.03)), HATR + Vector((-0.02, -0.3, 0.04))), 40, 2.0, (HATR + Vector((0, 0, 0.01))).lerp(SLP, r_), 0


scene = render.setup(a.preset, exposure=1.2, look="AgX - Punchy", motion_blur=True, device=a.device)
cam = cameras.camera("CAM_3am", (0, -1, 1), (0, 0, 0.8), 50, 2.8, (0, 0, 0.8))
focus = bpy.data.objects[cam["focus_empty"]]
scene.camera = cam
anim.begin(1, TL.scene_end + PAD, FPS)
cd = cam.data
NIGHT, DAY = (0.50, 0.66, 1.0), (1.0, 0.62, 0.36)
for s in TL.shots:
    prev = None
    for lf, sf in s.scene_frames(pad=True):
        cl = min(max(lf, 0), s.n - 1)
        film = s.film_start + cl
        who, op, shp = speaking(film)
        for nm in A:
            d = pose(nm, s.name, cl, s.n, film)
            sc = d["s"]
            anim.key(A[nm], sf, loc=d["loc"], rot=(0, 0, d["yaw"]), scale=(sc, sc, sc))
            k = 1 / d["v"] ** 0.5
            anim.key(BODY[nm], sf, rot=(d["lean"], d["roll"], 0), scale=(k, k, d["v"]))
            for j, (lg, l0) in enumerate(zip(LEGS[nm], LEG0[nm])):
                anim.key(lg, sf, loc=(l0.x, l0.y, l0.z + 0.007 * d["run"] * max(0.0, math.sin(film * 1.6 + j * PI / 2))))
            talk = op if who == nm else 0.0
            blink = film % (71 + 7 * (PH[nm] % 5)) in (0, 1) and talk < 0.05
            ez = 0.12 if blink else (d["eye"] or 1.0 + 0.06 * talk)
            for e in EYES[nm]:
                anim.key(e, sf, scale=(1, 1, ez))
            if MOU[nm]:
                anim.key(MOU[nm], sf, scale=(1.0 + 0.12 * shp * (talk > 0.05), 1, 1.0 + 0.9 * talk))
            if nm in TEARS:
                for j, tr in enumerate(TEARS[nm]):
                    ph = ((film * 0.0019 + j * 0.011 + (PH[nm] % 9) * 0.003) % 0.026)
                    anim.key(tr, sf, loc=(tr.location.x, tr.location.y, LEG_ + H_ * 0.60 - 0.011 - ph), scale=(1, 1, 1) if d["cry"] else (0, 0, 0))
        # the captain comes apart in S13
        in13, after13 = s.name == "S13", IDX[s.name] > IDX["S13"]
        if in13 or after13 or s.name == "S12":
            gone = (in13 and cl >= 10) or after13
            for o in CAP_MESH:
                anim.key(o, sf, scale=(0, 0, 0) if gone else (1, 1, 1))
            fz = 0.0 if after13 else 1.0 - E.smooth((cl - 30) / 9) if in13 else 1.0
            for o in CAP_FEAT:
                anim.key(o, sf, scale=(fz, fz, fz * (o.scale.z if False else 1)))
            fell = (in13 and cl >= 34) or after13
            anim.key(CAP_HAT, sf, scale=(0, 0, 0) if fell else (1, 1, 1))
            if fell:
                u = E.clamp01((cl - 34) / 12) if in13 else 1.0
                b = (cl - 46) if in13 else 99
                hz = HAT_TOP.z + (HATR.z - HAT_TOP.z) * u * u + (0.008 * abs(math.sin(b * 0.7)) * math.exp(-b / 4) if b >= 0 else 0)
                wob = rad(14) * math.sin(b * 0.9) * math.exp(-b / 5) if b >= 0 else rad(-9) * (1 - u)
                anim.key(hat, sf, loc=(HAT_TOP.x + (HATR.x - HAT_TOP.x) * u, HAT_TOP.y + (HATR.y - HAT_TOP.y) * u, hz), rot=(wob, rad(-5) * (1 - u), 0), scale=(1, 1, 1))
            else:
                anim.key(hat, sf, loc=HAT_TOP, rot=(0, 0, 0), scale=(0, 0, 0))
            for o, base, t0_, drift_, spin in VOX:
                age = (cl - t0_) / 22 if in13 else (9 if after13 else -1)
                if in13 and cl < 10 or s.name == "S12":
                    anim.key(o, sf, loc=base, rot=(0, 0, 0), scale=(0, 0, 0))
                elif age <= 0:
                    anim.key(o, sf, loc=base, rot=(0, 0, 0), scale=(1, 1, 1))
                else:
                    e = min(age, 1.0); sc = max(0.0, 1 - e) ** 0.7
                    anim.key(o, sf, loc=(base.x + drift_.x * 0.02 * e, base.y + drift_.y * 0.02 * e, base.z + 0.05 * drift_.z * e ** 1.4), rot=(spin * e, spin * 0.6 * e, spin * e), scale=(sc, sc, sc))
        # the sleeper breathes; stirs at dawn
        st = E.smooth((cl - 30) / 14) if s.name == "S15" else 0.0
        br = 1.0 + 0.035 * math.sin(film * 0.075)
        anim.key(lump, sf, loc=(-0.22 + 0.05 * st, -2.97, 0.62 + 0.035 * st), rot=(0, rad(-4) * st, 0), scale=(0.80 + 0.03 * st, 0.27, 0.21 * br + 0.04 * st))
        anim.key(hair, sf, loc=(-1.0 + 0.03 * st, -2.97, 0.715 + 0.03 * st))
        # night, then morning
        dn = E.smooth(cl / 38) if s.name == "S15" else 0.0
        moon.data.energy = E.lerp(1.6, 9.0, dn); moon.data.color = tuple(E.lerp(x, y, dn) for x, y in zip(NIGHT, DAY))
        moon.data.keyframe_insert("energy", frame=sf); moon.data.keyframe_insert("color", frame=sf)
        dawn.data.energy = 2600 * dn; dawn.data.keyframe_insert("energy", frame=sf)
        top.data.energy = E.lerp(26, 18, dn); top.data.keyframe_insert("energy", frame=sf)
        pos, look, lens, fstop, fpt, roll = cam_state(s.name, lf, s.n)
        anim.aim(cam, pos, look, sf, roll=rad(roll))
        if prev is not None:                              # unwrap each euler axis against the previous frame: a +180/-180 flip is a full spin in one frame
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
print(f"## KEYED {time.time() - t0:.1f}s film_frames={TL.film_frames} ({TL.film_frames / FPS:.1f}s) lines={ {k: round(v / FPS, 2) for k, v in LINE_START.items()} }")
print("## MISSING", checks.missing_images())
bad = []
for s in TL.shots:                                        # scripted checks: no camera spin between two frames of a shot; one cast only
    for lf, sf in s.scene_frames(pad=True)[1:]:
        scene.frame_set(sf - 1); r0 = tuple(cam.rotation_euler); scene.frame_set(sf); r1 = tuple(cam.rotation_euler)
        if max(abs(x - y) for x, y in zip(r0, r1)) > rad(20):
            bad.append((s.name, lf))
print("## CAMERA_JUMPS", bad, "RIGS", len([o for o in bpy.data.objects if o.name.startswith("RIG_") and o.name.count("_") == 1 and "." not in o.name]), "DUPES", len([o for o in bpy.data.objects if o.name.startswith(("RIG_", "HERO_")) and o.name[-4:-3] == "." and "body" in o.name]))

todo = TL.render_list()
keep = set(a.shots.split(",")) if a.shots else None
if a.probe:
    todo = [(s.film_start + lf, s.scene_start + lf) for s in TL.shots if not keep or s.name in keep
            for lf in [round((s.n - 1) * (k + 0.5) / a.probe) for k in range(a.probe)]]
elif keep:
    todo = [(s.film_start + lf, sf) for s in TL.shots if s.name in keep for lf, sf in s.scene_frames()]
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
