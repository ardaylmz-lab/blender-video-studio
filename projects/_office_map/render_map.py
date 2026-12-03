"""Render the Valid office map: labelled floor plan + one view per zone camera.
blender -b --factory-startup --python-exit-code 1 --python projects/_office_map/render_map.py -- --what plan|views|all [--preset preview] [--only TAG,TAG]
"""
import argparse, json, math, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
import bpy
from mathutils import Vector
from studio import core, lights, cameras, render, office_map

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--what", default="all")
ap.add_argument("--preset", default="preview")
ap.add_argument("--only", default=None)
ap.add_argument("--device", default="CPU")
ap.add_argument("--first", action="store_true", help="only the first camera of each zone")
a = ap.parse_args(argv)
OUT = os.path.join(HERE, "out")
ART = {k: os.path.join(ROOT, "projects", "valid-iterations", "art", f) for k, f in
       (("FRAME_LOUNGE", "poster1.png"), ("FRAME_PAIR_L", "poster2.png"), ("FRAME_PAIR_R", "poster1.png"), ("FRAME_TWA", "poster2.png"))}


def scene_for(ceiling):
    core.reset_scene()
    tags = office_map.build(art=ART, ceiling=ceiling)
    lights.world_hdri("lebombo", strength=0.9 if ceiling else 1.0, rotation_z=math.radians(200))
    lights.window_key((6.0, 3.0, 0.8), azimuth_deg=205, elevation_deg=33, strength=6.0, angle_deg=1.0, color=(1.0, 0.88, 0.74), gobo=None)
    return tags


if a.what in ("plan", "all"):
    tags = scene_for(False)
    office_map.export(os.path.join(ROOT, "studio", "data", "valid_office_map.json"))
    cd = bpy.data.cameras.new("CAM_plan")
    cd.type = "ORTHO"
    W, H = 1800, 1600
    cx, cy, scale = 7.0, 6.35, 15.6          # metres across the image width
    cd.ortho_scale = scale
    cam = core.link(bpy.data.objects.new("CAM_plan", cd))
    cam.location = (cx, cy, 20)
    s = render.setup(a.preset, res=(W, H), exposure=0.2, look="AgX - Punchy", device=a.device)
    s.render.resolution_percentage = 100
    s.cycles.samples = 64
    s.camera = cam
    t = time.time()
    render.still(os.path.join(OUT, "plan_raw.png"))
    json.dump({"W": W, "H": H, "cx": cx, "cy": cy, "scale": scale, "tags": tags}, open(os.path.join(OUT, "plan_meta.json"), "w"))
    print(f"## PLAN {time.time() - t:.0f}s tags={len(tags)}")

if a.what in ("views", "all"):
    tags = scene_for(True)
    office_map.export(os.path.join(ROOT, "studio", "data", "valid_office_map.json"))
    lights.area("LGT_fill_room", (6.0, 6.0, 3.2), (6.0, 6.0, 0), energy=420, size=6.5, color=(1.0, 0.96, 0.9))
    s = render.setup(a.preset, exposure=0.5, look="AgX - Punchy", device=a.device)
    only = a.only.split(",") if a.only else None
    for name, tg in tags.items():
        if "cams" not in tg or tg["kind"] != "zone" or (only and name not in only):
            continue
        for i, c in enumerate(tg["cams"][:1] if a.first and name != "OVERVIEW" else tg["cams"]):
            cam = cameras.camera(f"CAM_{name}_{i}", c["pos"], c["look"], c["lens"], 8.0, c["look"])
            s.camera = cam
            t = time.time()
            render.still(os.path.join(OUT, f"view_{name}_{i}.png"))
            print(f"## VIEW {name}_{i} {time.time() - t:.0f}s", flush=True)
