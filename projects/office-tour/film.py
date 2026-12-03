"""Valid office tour: the little Valid character travels through the tagged zones of the office map.
blender -b --factory-startup --python-exit-code 1 --python projects/office-tour/film.py -- --preset fast --device GPU --out DIR
Frames are written as <film_frame:04d>.png. Resumable. --probe N renders N frames per shot; --dump writes timeline.json.
"""
import argparse, json, math, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import bpy
from mathutils import Vector
from studio import core, character, lights, cameras, render, anim, checks, office_map, easing as E
from studio.clock import Timeline, PAD

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--preset", default="tiny")
ap.add_argument("--device", default="CPU")
ap.add_argument("--out", required=True)
ap.add_argument("--probe", type=int, default=0)
ap.add_argument("--shots", default=None)
ap.add_argument("--samples", type=int, default=None)
ap.add_argument("--dump", default=None)
a = ap.parse_args(argv)
t0 = time.time()
FPS = 24
rad = math.radians
SHOTS = [("ENTRY", 48), ("TABLE", 40), ("FLOOR", 40), ("MEETING", 40), ("WIDE", 44), ("ARMCHAIRS", 40), ("DESKS", 44), ("FINAL", 48)]
TL = Timeline(SHOTS, FPS)
# sound events: (shot, local frame, sfx, gain)
SFX = [("ENTRY", 2, "whoosh", 0.25), ("TABLE", 9, "thud", 0.6), ("FLOOR", 5, "hop", 0.45), ("FLOOR", 15, "hop", 0.45), ("FLOOR", 25, "hop", 0.45),
       ("FLOOR", 35, "hop", 0.45), ("MEETING", 6, "thud", 0.5), ("WIDE", 0, "whoosh", 0.25), ("ARMCHAIRS", 8, "thud", 0.5),
       ("DESKS", 4, "hop", 0.45), ("DESKS", 13, "hop", 0.45), ("DESKS", 22, "hop", 0.45), ("DESKS", 31, "hop", 0.45), ("DESKS", 40, "hop", 0.45),
       ("FINAL", 10, "thud", 0.6), ("FINAL", 30, "pop", 0.4)]
if a.dump:
    json.dump({"fps": FPS, "film_frames": TL.film_frames, "vo": [],
               "shots": [{"name": s.name, "n": s.n, "film_start": s.film_start} for s in TL.shots],
               "sfx": [{"film_frame": TL[sh].film_start + lf, "sfx": n, "gain": g, "shot": sh} for sh, lf, n, g in SFX]}, open(a.dump, "w"), indent=1)
    print("## DUMP", TL.film_frames)
    sys.exit(0)

core.reset_scene()
OFFICE = office_map.build()
lights.world_hdri("lebombo", strength=0.9, rotation_z=rad(200))
lights.window_key((6.0, 3.0, 0.8), azimuth_deg=205, elevation_deg=33, strength=6.0, angle_deg=1.0, color=(1.0, 0.88, 0.74), gobo=None)
lights.area("LGT_fill_room", (6.0, 6.0, 3.2), (6.0, 6.0, 0), energy=420, size=6.5, color=(1.0, 0.96, 0.9))
P = lambda tag: Vector(OFFICE[tag]["pos"])
hero = character.winner((0, 0, -2))
cam = cameras.camera("CAM_tour", (0, 0, 2), (1, 1, 0), 35, 2.8, (0, 0, 0))
focus = bpy.data.objects[cam["focus_empty"]]
scene = render.setup(a.preset, exposure=0.5, look="AgX - Punchy", motion_blur=True, device=a.device)
if a.samples:
    scene.cycles.samples = a.samples
scene.camera = cam
anim.begin(1, TL.scene_end + PAD, FPS)
eyes = [bpy.data.objects["HERO_winner_eye_L"], bpy.data.objects["HERO_winner_eye_R"]]
HIDE = (Vector((0, 0, -2)), (0, 0, 0), (0.001, 0.001, 0.001))

COFFEE, MEET = P("COFFEE_TABLE"), P("MEETING_TABLE")
A1, A2, C1, C2 = P("DESK_A1"), P("DESK_A2"), P("DESK_C1"), P("DESK_C2")
FIN = Vector(((C1.x + C2.x) / 2, C1.y - 0.25, C1.z))


def face(p, target):
    """rot_z that turns the character (front = -Y) toward target."""
    d = Vector(target) - Vector(p)
    return math.atan2(d.x, -d.y)


def sq(v):
    k = 1 / max(v, 0.2) ** 0.5
    return (k, k, v)


def settle(u, amp=0.22):
    u = max(0.0, u)
    return 1.0 - amp * math.exp(-5 * u) * math.cos(u * 2.4 * 2 * math.pi)


def drop(p, lf, land=9, h=0.22):
    """Fall onto p, squash, settle. -> (position, squash)"""
    if lf <= land:
        u = max(0.0, lf) / land
        return p + Vector((0, 0, h * (1 - u * u))), 1.0 + 0.10 * (1 - u)
    return p, settle((lf - land) / 14)


def hops(p0, p1, u, n, h=0.03):
    u = E.clamp01(u)
    s = abs(math.sin(math.pi * n * u))
    return p0.lerp(p1, u) + Vector((0, 0, h * s)), 1.0 + 0.10 * (s - 0.4)


def state(sh, lf, n):
    """-> hero (pos, (rx, ry, rz), scale) or None, cam (pos, look, lens, fstop, focus)"""
    t = lf / max(1, n - 1)
    d = E.drift(t, 0.6) if 0 <= t <= 1 else t
    L = lambda p, q: Vector(p).lerp(Vector(q), d)
    if sh == "ENTRY":       # through the door: booth, sling chair, windows
        return None, (L((12.75, 3.95, 1.55), (12.25, 2.95, 1.25)), L((12.6, 1.0, 1.25), (11.5, 1.2, 0.75)), 22, 5.6, (11.7, 1.0, 0.8))
    if sh == "TABLE":       # lands on the marble coffee table
        c = L((10.42, 2.50, 0.50), (10.60, 2.50, 0.478))
        p, s = drop(COFFEE + Vector((0, 0.05, 0)), lf)
        return (p, (0, 0, face(p, c) + rad(14) * math.sin(t * 2 * math.pi) * (lf > 12)), sq(s)), (c, COFFEE + Vector((0, 0.05, 0.055)), 50, 2.8, p + Vector((0, 0, 0.05)))
    if sh == "FLOOR":       # four hops across the planks, sun stripes and bicycle behind
        p0, p1 = Vector((9.75, 2.25, 0)), Vector((8.35, 2.45, 0))
        p, s = hops(p0, p1, d, 4)
        c = Vector((p0.lerp(p1, d).x - 0.10, 2.86, 0.05))
        return (p, (rad(8) * (s - 1) * 6, 0, face(p0, p1)), sq(s)), (c, Vector((c.x + 0.05, 2.3, 0.06)), 35, 2.8, p + Vector((0, 0, 0.05)))
    if sh == "MEETING":     # on the round table, camera arcs around
        ang = rad(E.lerp(35, -25, d))
        c = Vector((MEET.x + 0.50 * math.sin(ang), MEET.y + 0.50 * math.cos(ang), MEET.z + 0.07))
        p, s = drop(MEET, lf, land=6, h=0.12)
        return (p, (0, 0, face(p, c) + rad(22) * math.sin(t * 2 * math.pi * 0.8) * (lf > 9)), sq(s)), (c, MEET + Vector((0, 0, 0.055)), 40, 2.8, p + Vector((0, 0, 0.05)))
    if sh == "WIDE":        # the room opens up; the character keeps hopping on the table
        p, s = hops(MEET, MEET, t, 3, h=0.05)
        return (p, (0, 0, rad(200) + rad(360) * t), sq(s)), (L((9.4, 1.3, 1.25), (8.3, 2.4, 2.05)), L((4.5, 5.0, 1.0), (3.6, 6.2, 0.9)), 22, 5.6, (5.2, 3.9, 1.0))
    if sh == "ARMCHAIRS":   # on the floor in front of the armchairs, looks up at the prints
        hp = Vector((2.25, 2.5, 0))
        c = L((2.95, 2.0, 0.05), (2.78, 2.12, 0.07))
        p, s = drop(hp, lf, land=8, h=0.16)
        turn = E.smooth((t - 0.45) / 0.3)
        rz = face(hp, c) * (1 - turn) + face(hp, (0.0, 2.95, 0)) * turn
        return (p, (rad(-16) * turn, 0, rz), sq(s)), (c, L((1.5, 2.95, 0.36), (1.2, 2.95, 0.52)), 26, 2.8, p + Vector((0, 0, 0.05)))
    if sh == "DESKS":       # five hops along the team desks, past the monitors
        p0, p1 = Vector((A1.x - 0.55, A1.y - 0.2, A1.z)), Vector((A2.x + 0.5, A2.y - 0.2, A2.z))
        p, s = hops(p0, p1, d, 5)
        g = p0.lerp(p1, d)
        return (p, (0, 0, face(p0, p1)), sq(s)), (Vector((g.x + 0.35, A1.y - 1.28, 1.42)), g + Vector((0.08, 0.05, 0.04)), 70, 2.8, p + Vector((0, 0, 0.05)))
    if sh == "FINAL":       # lands in the middle of the clear desks, looks at us
        c = L((FIN.x - 0.08, FIN.y - 1.25, FIN.z + 0.10), (FIN.x, FIN.y - 0.42, FIN.z + 0.062))
        p, s = drop(FIN, lf, land=10, h=0.2)
        nod = rad(-7) * math.sin(E.clamp01((lf - 28) / 10) * math.pi)
        return (p, (nod, 0, face(p, c)), sq(s)), (c, FIN + Vector((0, 0, 0.055)), 45, 2.4, p + Vector((0, -0.012, 0.055)))


BLINK = {("TABLE", 26), ("TABLE", 27), ("MEETING", 24), ("MEETING", 25), ("FINAL", 24), ("FINAL", 25), ("FINAL", 40), ("FINAL", 41)}
cd = cam.data
for shot in TL.shots:
    prev = None
    for lf, sf in shot.scene_frames(pad=True):
        h, c = state(shot.name, lf, shot.n)
        if h is None:
            anim.key(hero, sf, loc=HIDE[0], rot=HIDE[1], scale=HIDE[2])
        else:
            anim.key(hero, sf, loc=h[0], rot=h[1], scale=h[2])
        for e in eyes:
            anim.key(e, sf, scale=(1.0, 1.0, 0.12 if (shot.name, lf) in BLINK else 1.0))
        prev = anim.aim(cam, c[0], c[1], sf, prev=prev)
        cd.lens = c[2]; cd.keyframe_insert("lens", frame=sf)
        cd.dof.aperture_fstop = c[3]; cd.dof.keyframe_insert("aperture_fstop", frame=sf)
        anim.key(focus, sf, loc=c[4])
print(f"## KEYED {time.time() - t0:.1f}s film_frames={TL.film_frames}")

# scripted checks on the middle frame of each shot: character in frame and standing on its surface
for shot in TL.shots:
    lf = shot.n // 2
    scene.frame_set(shot.scene_start + lf)
    if state(shot.name, lf, shot.n)[0] is not None and shot.name != "WIDE":
        ok, box = checks.in_frame(hero)
        print(f"## CHECK {shot.name} in_frame={ok} box={[round(v, 2) for v in box] if box else None}")

todo = TL.render_list()
keep = set(a.shots.split(",")) if a.shots else None
if a.probe:
    todo = [(s.film_start + lf, s.scene_start + lf) for s in TL.shots if not keep or s.name in keep
            for lf in [round((s.n - 1) * (k + 0.5) / a.probe) for k in range(a.probe)]]
elif keep:
    todo = [(s.film_start + lf, sf) for s in TL.shots if s.name in keep for lf, sf in s.scene_frames()]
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
