"""Creative Emergency Hotline — "The Deck". Valid office map, expert on the clear desks, caller on the laptop screen.
blender -b --factory-startup --python-exit-code 1 --python projects/hotline/film.py -- --preset look --device GPU --out DIR [--mod K N] [--probe N] [--shots A,B] [--keep-seq]
"""
import argparse, json, math, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import bpy
from mathutils import Vector
from studio import core, materials as M, props, character, lights, cameras, render, anim, checks, screens, office_map, sets, easing as E
from studio.clock import Timeline, PAD

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--preset", default="tiny"); ap.add_argument("--device", default="CPU"); ap.add_argument("--out", required=True)
ap.add_argument("--probe", type=int, default=0); ap.add_argument("--shots", default=None); ap.add_argument("--mod", nargs=2, type=int, default=None)
ap.add_argument("--keep-seq", action="store_true"); ap.add_argument("--dump", default=None)
ap.add_argument("--force", action="store_true", help="re-render the selected frames even if they exist")
a = ap.parse_args(argv)
t0 = time.time()
FPS, rad = 24, math.radians
# (shot, frames, line, local frame where the line (or its continuation) is at `line_t`, line_t seconds)
SH = [("I1", 58, None, 0, 0), ("I2", 20, None, 0, 0), ("I3", 46, None, 0, 0), ("X1", 102, "L1", 12, 0), ("C1", 78, "L2", 6, 0), ("C2", 36, "L2", 0, 3.0), ("C3", 73, "L2", 0, 4.5),
      ("X2a", 28, "L3", 6, 0), ("X2b", 88, "L3", 0, 22 / 24), ("C4", 40, "L4", 8, 0), ("X3", 48, "L5", 4, 0), ("C5", 56, "L6", 8, 0),
      ("X4", 96, "L7", 5, 0), ("C6", 38, "L8", 10, 0), ("X5a", 35, "L9", 6, 0), ("X5b", 91, "L9", 0, 29 / 24)]
TL = Timeline([(s[0], s[1]) for s in SH], FPS)
SCRIPT = json.load(open(os.path.join(HERE, "script.json")))
WHO = {l["id"]: l["who"] for l in SCRIPT["lines"]}
MOUTH = {l["id"]: json.load(open(os.path.join(HERE, "audio", "lines", l["id"] + "_mouth.json"))) for l in SCRIPT["lines"]}
LINE_START = {}
for name, n, line, off, lt in SH:
    if line and line not in LINE_START:
        LINE_START[line] = TL[name].film_start + off - lt * FPS      # film frame where the line starts


def speaking(film):
    """-> (who, open 0..1, shape) at this film frame."""
    for line, st in LINE_START.items():
        i = int(film - st)
        d = MOUTH[line]
        if 0 <= i < len(d["open"]):
            return WHO[line], d["open"][i], d["shape"][i]
    return None, 0.0, 0.0


RING_AT, ANSWER_AT = ("I1", 34), ("I3", 36)
SFX = [("I1", 1, "slurp", 0.5), ("I1", 34, "ring_long", 0.55), ("I1", 47, "swish", 0.3), ("I3", 5, "hop", 0.4), ("I3", 19, "thud", 0.16), ("I3", 23, "hop", 0.4),
       ("I3", 36, "click", 0.7), ("I3", 41, "hop", 0.35), ("X1", 10, "thud", 0.14), ("C2", 0, "whoosh", 0.18), ("C6", 12, "thud", 0.3)]
if a.dump:
    json.dump({"fps": FPS, "film_frames": TL.film_frames,
               "shots": [{"name": s.name, "n": s.n, "film_start": s.film_start} for s in TL.shots],
               "lines": [{"id": k, "who": WHO[k], "film_time": v / FPS} for k, v in LINE_START.items()],
               "sfx": [{"film_frame": TL[sh].film_start + lf, "sfx": n, "gain": g} for sh, lf, n, g in SFX]}, open(a.dump, "w"), indent=1)
    print("## DUMP", TL.film_frames, {k: round(v / FPS, 2) for k, v in LINE_START.items()})
    sys.exit(0)

# ---------------------------------------------------------------- set: the office, plus the hotline desk dressing
core.reset_scene()
OFFICE = office_map.build()
lights.world_hdri("lebombo", strength=0.9, rotation_z=rad(200))
lights.window_key((6.0, 3.0, 0.8), azimuth_deg=205, elevation_deg=33, strength=6.0, angle_deg=1.0, color=(1.0, 0.88, 0.74), gobo=None)
lights.area("LGT_fill_room", (6.0, 6.0, 3.2), (6.0, 6.0, 0), energy=420, size=6.5, color=(1.0, 0.96, 0.9))
DZ = OFFICE["DESK_C1"]["surface_z"]
EP = Vector((7.30, 6.25, DZ))                      # expert mark
LP = Vector((7.86, 6.50, DZ))                      # laptop
lap = props.laptop(tuple(LP), os.path.join(HERE, "screens", "states", "idle.png"), open_deg=104, rot_z=rad(-20), screen_strength=1.1)
props.mug((6.98, 6.62, DZ), color="#FAF7EE").rotation_euler.z = rad(140)
# tent sign
sign = core.empty("PRP_sign", (7.02, 6.02, DZ))
sign.rotation_euler.z = rad(16)
card = core.plane("PRP_sign_front", 0.16, 0.08, (0, 0, 0.041), M.image_flat("MAT_sign", os.path.join(HERE, "art", "sign.png"), 0.7), parent=sign)
card.rotation_euler.x = rad(72)
core.box("PRP_sign_back", (0.16, 0.002, 0.084), (0, 0.026, 0.04), M.principled("MAT_sign_card", "#FAF7EE", 0.8), parent=sign).rotation_euler.x = rad(-18)
props.sticky_pad((7.62, 6.02, DZ), "#D4F35C", rot_z=rad(-12), sheets=0.005)
props.pencil((7.5, 5.92, DZ + 0.0036), rot_z=rad(35), color="#142426")

hero = character.winner(tuple(EP))
hs = M.principled("MAT_headset", "#101113", 0.45)
core.box("HERO_hs_band", (0.066, 0.012, 0.004), (0, 0, 0.1045), hs, bevel=0.0015, parent=hero)
for sx in (-1, 1):
    core.box("HERO_hs_strap", (0.004, 0.012, 0.034), (sx * 0.031, 0, 0.089), hs, parent=hero)
    core.box("HERO_hs_cup", (0.009, 0.02, 0.024), (sx * 0.0325, 0, 0.068), hs, bevel=0.003, parent=hero)
boom = core.box("HERO_hs_boom", (0.003, 0.034, 0.003), (-0.031, -0.018, 0.058), hs, parent=hero)
boom.rotation_euler = (rad(-28), 0, rad(-18))
core.cylinder("HERO_hs_mic", 0.0045, 0.008, (-0.024, -0.034, 0.049), M.principled("MAT_mic", "#C4EA36", 0.4), segments=16, bevel=0.002, parent=hero)
# the off-duty chair: a human-size task chair pushed back from the desks, a takeaway cup and a straw on its seat
from studio import furniture as F
CH = Vector((7.42, 5.06, 0.0)); SEAT = 0.517; Y1 = rad(-28)
chair = F.task_chair("chair_hotline", tuple(CH), Y1)
SIT, LEAN = Vector((-0.04, 0.125, SEAT + 0.011)), rad(-42)        # sprawled against the backrest
_m = Vector((0.0, -0.0185, 0.0456)); _m.rotate(__import__("mathutils").Euler((LEAN, 0, 0)))
MOUTH_L = SIT + _m                                                 # the mouth, in chair space, while lounging
# a cup to the character's scale, right under its chin; a bendy straw: upright stem, elbow, short spout into the mouth
CUP = Vector((MOUTH_L.x + 0.030, MOUTH_L.y - 0.030, SEAT))
core.cylinder("PRP_cup", 0.0115, 0.034, tuple(CUP), M.principled("MAT_cup", "#FAF7EE", 0.5), radius_top=0.015, segments=40, parent=chair, origin_bottom=True)
core.cylinder("PRP_cup_sleeve", 0.0132, 0.014, tuple(CUP + Vector((0, 0, 0.010))), M.principled("MAT_cup_sleeve", "#17323A", 0.7), radius_top=0.0147, segments=40, parent=chair, origin_bottom=True)
core.cylinder("PRP_cup_lid", 0.0158, 0.004, tuple(CUP + Vector((0, 0, 0.034))), M.principled("MAT_cup_lid", "#101113", 0.35), segments=40, bevel=0.001, parent=chair, origin_bottom=True)
straw_m = M.principled("MAT_straw", "#C4EA36", 0.35)
SR = 0.0030
ST = Vector((CUP.x, CUP.y, MOUTH_L.z + 0.007))                    # the elbow
core.cylinder("PRP_straw_up", SR, ST.z - SEAT - 0.008, tuple(CUP + Vector((0, 0, 0.008))), straw_m, segments=16, parent=chair, origin_bottom=True)
straw = core.empty("RIG_straw", tuple(ST), parent=chair)
core.cylinder("PRP_straw_elbow", SR * 1.3, 0.007, (0, 0, -0.001), straw_m, segments=16, bevel=0.002, parent=straw)
_d = MOUTH_L - ST
_b = core.cylinder("PRP_straw_bend", SR, _d.length, tuple(_d / 2), straw_m, segments=16, parent=straw)
_b.rotation_euler = Vector((0, 0, 1)).rotation_difference(_d).to_euler()
mouth = bpy.data.objects["HERO_winner_mouth"]
m0 = mouth.location.copy()
eyes = [bpy.data.objects["HERO_winner_eye_L"], bpy.data.objects["HERO_winner_eye_R"]]

# ---------------------------------------------------------------- caller screen: one state per scene frame
STAGE1, STAGE2 = ("X1", "C1", "C2"), ("C3", "X2a", "X2b", "C4", "X3")
F_RING = TL[RING_AT[0]].film_start + RING_AT[1]
F_ANSWER = TL[ANSWER_AT[0]].film_start + ANSWER_AT[1]


def caller_state(sh, lf, film):
    if film < F_RING:
        return "idle"
    if film < F_ANSWER:
        return f"ring{((film - F_RING) // 6) % 4}"
    stage = 1 if sh in STAGE1 or sh.startswith("I") else 2 if sh in STAGE2 else 3
    mood = "d" if (sh == "C6" and lf >= 10) or sh in ("X5a", "X5b") else "p"
    if mood == "d":
        stage = 3
    who, op, _ = speaking(film)
    m = 0 if who != "caller" or op < 0.08 else 1 if op < 0.35 else 2 if op < 0.7 else 3
    blink = 1 if m == 0 and film % 61 in (0, 1) else 0
    return f"c_{stage}_{m}_{blink}_{mood}"


state_for = {}
for s in TL.shots:
    for lf, sf in s.scene_frames(pad=True):
        state_for[max(1, sf)] = caller_state(s.name, min(max(lf, 0), s.n - 1), s.film_start + min(max(lf, 0), s.n - 1))
SEQ = os.path.join(HERE, "screens", "seq")
if not a.keep_seq:
    screens.build_sequence(SEQ, state_for, os.path.join(HERE, "screens", "states"), TL.scene_end + PAD)
scr = bpy.data.objects["PRP_laptop_screen"]
scr.data.materials.clear()
scr.data.materials.append(screens.sequence_material("MAT_caller_seq", SEQ, TL.scene_end + PAD, strength=1.1))
bpy.context.view_layer.update()
MW = scr.matrix_world.copy()
SWH = (0.304 - 0.022, 0.208 - 0.026)
_up = 1 if (MW @ Vector((0, 0.05, 0))).z > (MW @ Vector((0, 0, 0))).z else -1


def S(u, v):
    """World point on the laptop screen; u, v in 0..1 from the bottom-left of the picture."""
    return MW @ Vector(((u - 0.5) * SWH[0], _up * (v - 0.5) * SWH[1], 0))


SC = S(0.5, 0.5)
NRM = (SC - LP).copy(); NRM = Vector((-math.sin(rad(20)), -math.cos(rad(20)), 0.0))        # screen faces this way (horizontal)
EC = EP + Vector((0, 0, 0.06))


def face(p, target):
    d = Vector(target) - Vector(p)
    return math.atan2(d.x, -d.y)


def rz3(v, ang):
    return Vector((v.x * math.cos(ang) - v.y * math.sin(ang), v.x * math.sin(ang) + v.y * math.cos(ang), v.z))


KEY = LP + rz3(Vector((-0.01, -0.012, 0.0125)), rad(-20))          # on the space bar
EDGE = Vector((7.52, 5.80, DZ))                                    # first landing on the desk
J1, J2, J3, JN = 5, 23, 41, 15                                     # I3 local frames where the three hops start; J3 lasts JN and lands in X1


def chair_state(sh, cl):
    """-> chair location, yaw. Sways while the expert lounges, whips round to the desk on the ring, recoils on the push-off."""
    if sh == "I1":
        return CH, Y1 + rad(6) * math.sin(cl * 0.10) + rad(80) * E.ease_in(E.clamp01((cl - 49) / 9), 2)
    if sh == "I2":
        return CH, math.pi
    if sh == "I3":
        k = E.ease_out(E.clamp01((cl - J1) / 16), 2)
        return CH + Vector((0.02 * k, -0.16 * k, 0)), math.pi - rad(55) * (1 - E.ease_out(E.clamp01(cl / 7), 2)) + rad(24) * k
    return CH + Vector((0.02, -0.16, 0)), math.pi + rad(24)


def arc(A, B, u, h):
    p = A.lerp(B, u); p.z += h * 4 * u * (1 - u)
    return p


def hero_pose(sh, cl, n, film):
    """-> loc, lean_x, rot_z, squash v (z scale), eye z scale or None, sipping 0..1"""
    cpos, yaw = chair_state(sh, cl)
    if sh == "I1":
        e = E.clamp01((cl - 46) / 8); up = E.overshoot(e) if e > 0 else 0.0
        p = SIT.lerp(Vector((-0.02, -0.06, SEAT)), E.smooth(e))
        p.z += 0.03 * math.sin(math.pi * E.clamp01((cl - 46) / 7))
        sip = 1.0 if cl < 35 else 0.0
        v = 1.0 - 0.045 * sip * math.sin(cl * 0.45) ** 2 + (0.09 * math.sin(math.pi * E.clamp01((cl - 34) / 5)) if cl >= 34 else 0)
        eye = 0.5 if cl < 34 else 1.38 if cl < 47 else 1.12
        return cpos + rz3(p, yaw), LEAN * (1 - up), yaw, v, eye, 1.0 if cl < 46 else 0.0
    if sh == "I2":
        return cpos + rz3(Vector((0, -0.15, SEAT)), yaw), 0.0, yaw, 1.0, None, 0.0
    A0 = CH + Vector((0, 0.15, SEAT))
    if sh == "I3":
        if cl < J1:
            p0, yw = chair_state("I3", cl)
            return p0 + rz3(Vector((0, -0.15, SEAT)), yw), rad(8) * cl / J1, yw, 1.0 - 0.24 * math.sin(math.pi / 2 * cl / J1), 1.15, 0.0
        if cl < 19:
            u = (cl - J1) / 14
            return arc(A0, EDGE, u, 0.16), rad(10) * (1 - 2 * u), math.pi + (face(EDGE, KEY) - math.pi) * u * 0 , 1.10, 1.15, 0.0
        if cl < J2:
            q = (cl - 19) / 4
            return EDGE.copy(), 0.0, math.pi + (face(EDGE, KEY) - math.pi) * q, 1.0 - 0.26 * math.sin(math.pi * (0.5 + q / 2)) - 0.1 * q, 1.0, 0.0
        if cl < 36:
            u = (cl - J2) / 13
            return arc(EDGE, KEY, u, 0.11), rad(8) * (1 - 2 * u), face(EDGE, KEY) + (math.pi - rad(20) - face(EDGE, KEY)) * E.smooth(u), 1.10, 1.1, 0.0
        if cl < J3:
            q = (cl - 36) / 5
            return KEY.copy(), 0.0, math.pi - rad(20), 1.0 - 0.3 * math.sin(math.pi * (0.5 + q / 2)) - 0.12 * q, 1.0, 0.0
        u = (cl - J3) / JN
    elif sh == "X1" and cl < JN - (46 - J3):
        u = (cl + 46 - J3) / JN
    else:
        return None
    back = math.pi - rad(20) - 2 * math.pi                         # turn the short way round, through west
    return arc(KEY, EP, u, 0.12), rad(6) * (1 - 2 * u), back + (expert("X1", 0, 10, film) - back) * E.smooth(u), 1.08, 1.1, 0.0


BASE = rad(12)                               # resting heading: toward camera, a little toward the laptop
TO_SCREEN = face(EP, SC)


def expert(sh, lf, n, film):
    """-> rot_z, lean_x, extra squash"""
    t = lf / max(1, n - 1)
    look = {"X1": 0.10, "X2a": 0.0, "X2b": 0.45 * E.smooth((t - 0.55) / 0.2), "X3": 0.9, "X4": 0.8 * (1 - E.smooth((t - 0.45) / 0.2)),
            "X5a": 0.5, "X5b": 0.5 * (1 - E.smooth(t / 0.25))}.get(sh, 0.3)
    rz = BASE + (TO_SCREEN - BASE) * look
    return rz


def cam_state(sh, lf, n):
    t = lf / max(1, n - 1)
    d = E.drift(t, 0.6) if 0 <= t <= 1 else t
    L = lambda p, q: Vector(p).lerp(Vector(q), d)
    side = Vector((math.cos(rad(20)), -math.sin(rad(20)), 0))      # along the screen, picture-right
    def orbit(a0, a1, r0, r1, z0, z1):
        ang = rad(E.lerp(a0, a1, d)); r = E.lerp(r0, r1, d)
        return Vector((EP.x + r * math.sin(ang), EP.y - r * math.cos(ang), DZ + E.lerp(z0, z1, d)))
    if sh == "I1":      # macro on the sip, pull back until the chair dwarfs the expert
        e = 0.8 * E.smooth(E.clamp01(t / 0.8)) + 0.2 * t
        hp = CH + rz3(SIT, Y1) + Vector((0, 0, 0.045))
        f = Vector((math.sin(Y1), -math.cos(Y1), 0)); sd = Vector((f.y, -f.x, 0))
        pos = hp + f * E.lerp(0.19, 0.60, e) + sd * E.lerp(0.12, -0.04, e) + Vector((0, 0, E.lerp(0.02, 0.10, e)))
        return pos, hp + Vector((0, 0, E.lerp(0.0, 0.10, e))), E.lerp(42, 32, e), E.lerp(4.0, 2.8, e), hp, E.lerp(-5, 0, e)
    if sh == "I2":      # the ringing screen, fast push
        e = E.ease_out(E.clamp01(t), 2.0) if 0 <= t <= 1 else t
        return SC + NRM * E.lerp(0.46, 0.30, e) + side * E.lerp(0.10, 0.03, e) + Vector((0, 0, 0.01)), SC, 40, 2.8, SC, E.lerp(-5, -1, e)
    if sh == "I3":      # chase the hops from the chair to the keyboard
        hp = hero_pose("I3", min(max(lf, 0), n - 1), n, 0)[0]
        hq = hero_pose("I3", min(max(lf - 5, 0), n - 1), n, 0)[0]
        look = hq.lerp(hp, 0.5) + Vector((0.05, 0.05, 0.03))
        return L((6.72, 4.62, 0.90), (7.24, 5.50, 0.92)), look, 28, 2.8, hp, E.lerp(3, 0, d)
    if sh == "X1":
        return orbit(-30, 8, 0.56, 0.44, 0.04, 0.066), EC + Vector((0.03, 0, 0)), 50, 2.2, EC + Vector((0, -0.012, 0)), 0
    if sh == "C1":      # screen over the expert's shoulder
        return L((7.02, 5.70, DZ + 0.115), (7.10, 5.86, DZ + 0.12)), L(SC + Vector((-0.06, 0, -0.01)), SC + Vector((-0.03, 0, -0.01))), 35, 2.8, SC, 2
    if sh == "C2":      # insert: the deck on the caller's wall
        tgt = S(0.80, 0.78)
        return L(tgt + NRM * 0.22 + side * 0.05, tgt + NRM * 0.17 + side * 0.01) + Vector((0, 0, 0.0)), tgt, 60, 2.8, tgt, -3
    if sh == "C3":      # from the flat CPA chart across to the caller's face
        tgt = L(S(0.20, 0.72), S(0.50, 0.45))
        return L(S(0.2, 0.7) + NRM * 0.26 - side * 0.03, S(0.5, 0.5) + NRM * 0.30), tgt, 55, 2.8, tgt, 3
    if sh == "X2a":     # "Mm."
        return orbit(4, 9, 0.44, 0.40, 0.07, 0.072), EC + Vector((0, 0, 0.004)), 70, 2.8, EC + Vector((0, -0.012, 0)), 0
    if sh == "X2b":
        return L((7.02, 5.62, DZ + 0.055), (7.30, 5.66, DZ + 0.065)), L(EC + Vector((0.06, 0, 0)), EC + Vector((0.10, 0.05, 0.005))), 45, 2.4, EC, 0
    if sh == "C4":
        return L(SC + NRM * 0.36 + side * 0.10, SC + NRM * 0.31 + side * 0.06), S(0.5, 0.48), 50, 2.8, SC, -2
    if sh == "X3":      # over the shoulder, the fire is in view
        return L((7.10, 5.86, DZ + 0.125), (7.17, 5.97, DZ + 0.12)), L(S(0.55, 0.5), S(0.62, 0.48)), 35, 2.2, SC, 0
    if sh == "C5":      # tight, bin fire growing beside the face
        return L(S(0.6, 0.45) + NRM * 0.25 - side * 0.02, S(0.62, 0.45) + NRM * 0.20), S(0.61, 0.45), 60, 2.8, SC, 2
    if sh == "X4":      # the office behind the expert
        return L((7.66, 5.74, DZ + 0.085), (7.44, 5.76, DZ + 0.07)), L(EC + Vector((0, 0, 0.02)), EC + Vector((0, 0, 0.01))), 35, 2.8, EC, 0
    if sh == "C6":      # camera backs away as the caller deflates
        return L(SC + NRM * 0.26, SC + NRM * 0.36 + Vector((0, 0, 0.01))), S(0.5, 0.45), 50, 2.8, SC, 0
    if sh == "X5a":
        return orbit(-4, 6, 0.46, 0.42, 0.06, 0.064), EC + Vector((0.02, 0, 0.004)), 60, 2.6, EC + Vector((0, -0.012, 0)), 0
    if sh == "X5b":
        return orbit(4, 0, 0.56, 0.37, 0.068, 0.066), EC + Vector((0, 0, 0.004)), 60, 2.4, EC + Vector((0, -0.012, 0)), 0


scene = render.setup(a.preset, exposure=0.5, look="AgX - Punchy", motion_blur=True, device=a.device)
cam = cameras.camera("CAM_hotline", (0, 0, 2), (1, 1, 0), 35, 2.8, (0, 0, 0))
focus = bpy.data.objects[cam["focus_empty"]]
scene.camera = cam
anim.begin(1, TL.scene_end + PAD, FPS)
cd = cam.data
for s in TL.shots:
    prev = None
    for lf, sf in s.scene_frames(pad=True):
        cl = min(max(lf, 0), s.n - 1)
        film = s.film_start + cl
        who, op, shp = speaking(film)
        talk = op if who == "expert" else 0.0
        rz = expert(s.name, cl, s.n, film)
        sway = rad(1.5) * math.sin(film * 0.11)
        v = 1.0 + 0.035 * talk + 0.008 * math.sin(film * 0.2)
        k = 1 / v ** 0.5
        nod = rad(-9) * math.sin(E.clamp01((cl - 60) / 12) * math.pi) if s.name == "X5b" else 0.0
        hp = hero_pose(s.name, cl, s.n, film)
        eye_z, sip = None, 0.0
        if hp:
            hloc, lean, hrz, v, eye_z, sip = hp
            k = 1 / v ** 0.5
            anim.key(hero, sf, loc=hloc, rot=(lean, 0.0, hrz), scale=(k, k, v))
        else:
            anim.key(hero, sf, loc=EP, rot=(rad(-3) * talk + nod, sway, rz), scale=(k, k, v))
        cpos, cyaw = chair_state(s.name, cl)
        anim.key(chair, sf, loc=cpos, rot=(0, 0, cyaw))
        anim.key(straw, sf, rot=(0, 0, rad(75) * E.overshoot(E.clamp01((cl - 46) / 10)) if s.name == "I1" and cl > 46 else rad(75) if s.name != "I1" else 0.0))
        mz = 1.0 + 2.2 * talk + 1.9 * sip
        anim.key(mouth, sf, loc=(m0.x, m0.y, m0.z - 0.0035 * (mz - 1) / 2), scale=(1.0 + 0.25 * shp * (talk > 0.05) - 0.18 * talk - 0.45 * sip, 1.0, mz))
        slow = s.name == "X2a" and 8 <= cl <= 13                       # one slow deadpan blink on "Mm."
        blink = slow or (talk < 0.05 and film % 83 in (0, 1) and not hp)
        for e in eyes:
            anim.key(e, sf, scale=(1.0, 1.0, 0.12 if blink else eye_z if eye_z else 1.0 + 0.05 * talk))
        pos, look, lens, fstop, fpt, roll = cam_state(s.name, lf, s.n)
        prev = anim.aim(cam, pos, look, sf, roll=rad(roll), prev=prev)
        cd.lens = lens; cd.keyframe_insert("lens", frame=sf)
        cd.dof.aperture_fstop = fstop; cd.dof.keyframe_insert("aperture_fstop", frame=sf)
        anim.key(focus, sf, loc=fpt)
print(f"## KEYED {time.time() - t0:.1f}s film_frames={TL.film_frames} lines={ {k: round(v / FPS, 2) for k, v in LINE_START.items()} }")
for s in TL.shots:                      # scripted check: the expert is fully in frame in its own shots
    if s.name.startswith("X"):
        scene.frame_set(s.scene_start + s.n // 2)
        ok, box = checks.in_frame(hero)
        print(f"## CHECK {s.name} expert_in_frame={ok} box={[round(v, 2) for v in box] if box else None}")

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
if not a.keep_seq and not a.probe:      # drop frames left over from a longer earlier cut
    for f in os.listdir(a.out):
        if f.endswith(".png") and f[:4].isdigit() and int(f[:4]) >= TL.film_frames:
            os.remove(os.path.join(a.out, f))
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
