"""Cameras: lens, focus and aperture live on camera data; focus always has an explicit target."""
import bpy
from mathutils import Vector
from . import core


def camera(name, loc, look, lens=50.0, fstop=2.8, focus=None, roll_deg=0.0, sensor=36.0, blades=7):
    cd = bpy.data.cameras.new(name)
    cd.lens, cd.sensor_width = lens, sensor
    cd.clip_start, cd.clip_end = 0.01, 100
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = fstop
    cd.dof.aperture_blades = blades
    cam = core.link(bpy.data.objects.new(name, cd))
    cam.location = loc
    cam.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if roll_deg:
        import math
        cam.rotation_euler.rotate_axis("Z", math.radians(roll_deg))
    f = core.empty(name.replace("CAM_", "RIG_focus_"), focus if focus is not None else look)
    cd.dof.focus_object = f
    cam["focus_empty"] = f.name
    return cam
