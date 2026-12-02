"""Headless tests for studio/. Run: blender -b --factory-startup --python-exit-code 1 --python tests/run_tests.py"""
import math, os, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import bpy
from studio import core, materials as M, props, character, cameras, checks, render, easing as E, anim

fails = []


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + (" " + str(detail) if detail else ""))
    if not cond:
        fails.append(name)


core.reset_scene()
bpy.context.view_layer.update()
hero = character.winner((0, 0, 0.74))
bpy.context.view_layer.update()
lo, hi = checks.world_bbox(hero)
check("winner height is about 10 cm", 0.095 < hi.z - lo.z < 0.11, round(hi.z - lo.z, 4))
check("winner stands on the ground", abs(checks.ground_gap(hero, 0.74)) < 0.0015, round(checks.ground_gap(hero, 0.74), 5))
check("winner has eyes, mouth, feet", all(n in bpy.data.objects for n in
      ("HERO_winner_eye_L", "HERO_winner_eye_R", "HERO_winner_mouth", "HERO_winner_foot_L", "HERO_winner_foot_R")))

lap = props.laptop((0.3, 0, 0.74), os.path.join(ROOT, "projects/valid-iterations/screens/chat.png"))
bpy.context.view_layer.update()
llo, lhi = checks.world_bbox(lap)
check("laptop is laptop-sized", 0.29 < lhi.x - llo.x < 0.32 and 0.18 < lhi.z - llo.z < 0.24, (round(lhi.x - llo.x, 3), round(lhi.z - llo.z, 3)))
check("laptop sits on the desk", abs(checks.ground_gap(lap, 0.74)) < 0.002)
check("no missing images", not checks.missing_images(), checks.missing_images())

mug = props.mug((-0.3, 0, 0.74))
bpy.context.view_layer.update()
mlo, mhi = checks.world_bbox(mug)
check("mug is mug-sized", 0.085 < mhi.z - mlo.z < 0.1, round(mhi.z - mlo.z, 4))

cam = cameras.camera("CAM_test", (0, -0.6, 0.78), (0, 0, 0.79), lens=50, focus=(0, 0, 0.79))
bpy.context.scene.camera = cam
render.setup("tiny")
bpy.context.view_layer.update()
ok, box = checks.in_frame(hero)
check("hero inside frame", ok, box)
far = cameras.camera("CAM_away", (0, -0.6, 0.78), (2, 0, 0.79), lens=50)
bpy.context.view_layer.update()
check("in_frame detects a miss", not checks.in_frame(hero, far)[0])

check("easing endpoints", E.smooth(0) == 0 and E.smooth(1) == 1 and abs(E.drift(0.5) - 0.5) < 1e-9 and E.ease_out(1) == 1)
check("drift never rests", all(E.drift(t + 0.01) > E.drift(t) for t in (0.0, 0.5, 0.98)))

anim.begin(1, 10)
prev = None
for f in range(1, 11):
    prev = anim.aim(cam, (0.02 * f, -0.6, 0.78), (0, 0, 0.79), f, prev=prev)
check("camera travel is measured", abs(checks.camera_travel(cam, 1, 10) - 0.18) < 1e-3, round(checks.camera_travel(cam, 1, 10), 4))

# one real render: frame must not be black or blown out
core.box("ENV_ground", (2, 2, 0.02), (0, 0, 0.73), M.principled("MAT_g", "#F4F2ED", 0.4))
from studio import lights
lights.area("LGT_test", (0.4, -0.5, 1.2), (0, 0, 0.78), 20, 0.6)
bpy.context.scene.frame_set(1)
out = os.path.join(tempfile.mkdtemp(), "t.png")
render.still(out)
img = bpy.data.images.load(out)
px = list(img.pixels)
lum = sum(px[i] * 0.2126 + px[i + 1] * 0.7152 + px[i + 2] * 0.0722 for i in range(0, len(px), 4)) / (len(px) / 4)
check("render is exposed (not black, not white)", 0.05 < lum < 0.9, round(lum, 3))

print(f"## TESTS {'FAILED ' + str(fails) if fails else 'ALL PASSED'}")
sys.exit(1 if fails else 0)
