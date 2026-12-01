"""Baked animation: every animated value is a closed-form function of the frame, keyed on every frame with LINEAR
interpolation (Bezier defaults smear the first frame after a cut under motion blur)."""
import bpy
from mathutils import Vector


def begin(frame_start, frame_end, fps=24):
    s = bpy.context.scene
    s.frame_start, s.frame_end = frame_start, frame_end
    s.render.fps = fps
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"


def key(obj, frame, loc=None, rot=None, scale=None):
    if loc is not None:
        obj.location = loc
        obj.keyframe_insert("location", frame=frame)
    if rot is not None:
        obj.rotation_euler = rot
        obj.keyframe_insert("rotation_euler", frame=frame)
    if scale is not None:
        obj.scale = scale
        obj.keyframe_insert("scale", frame=frame)


def aim(cam, pos, look, frame, roll=0.0, prev=None):
    """Key a camera at pos looking at look. Pass the previous euler to keep rotation continuous."""
    cam.location = pos
    e = (Vector(look) - Vector(pos)).to_track_quat("-Z", "Y").to_euler("XYZ", prev) if prev else \
        (Vector(look) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    e.rotate_axis("Z", roll)
    cam.rotation_euler = e
    cam.keyframe_insert("location", frame=frame)
    cam.keyframe_insert("rotation_euler", frame=frame)
    return e.copy()
