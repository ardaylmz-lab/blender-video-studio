"""Scripted checks. They prove geometry facts, never the picture: a visual pass still needs eyes on renders."""
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


def _meshes(root):
    out = [root] if root.type == "MESH" else []
    for c in root.children_recursive:
        if c.type == "MESH":
            out.append(c)
    return out


def world_bbox(root):
    """(min, max) world-space bounds of a rig, with modifiers applied."""
    dg = bpy.context.evaluated_depsgraph_get()
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in _meshes(root):
        ev = o.evaluated_get(dg)
        for corner in ev.bound_box:
            p = ev.matrix_world @ Vector(corner)
            lo = Vector(map(min, lo, p)); hi = Vector(map(max, hi, p))
    return lo, hi


def ground_gap(root, ground_z):
    """Signed gap between the rig's lowest point and the ground: >0 floats, <0 interpenetrates."""
    return world_bbox(root)[0].z - ground_z


def in_frame(root, cam=None, margin=0.02):
    """True if the whole rig is inside the camera frame with a margin; also returns the screen-space box."""
    scene = bpy.context.scene
    cam = cam or scene.camera
    lo, hi = world_bbox(root)
    xs, ys = [], []
    for x in (lo.x, hi.x):
        for y in (lo.y, hi.y):
            for z in (lo.z, hi.z):
                v = world_to_camera_view(scene, cam, Vector((x, y, z)))
                if v.z <= 0:
                    return False, None
                xs.append(v.x); ys.append(v.y)
    box = (min(xs), min(ys), max(xs), max(ys))
    ok = box[0] >= margin and box[1] >= margin and box[2] <= 1 - margin and box[3] <= 1 - margin
    return ok, box


def missing_images():
    return [i.name for i in bpy.data.images if i.source == "FILE" and not i.has_data and i.size[0] == 0]


def camera_travel(cam, f0, f1):
    """Total path length of the camera between two frames (metres). Motion rule: must be > 0 for every shot."""
    scene = bpy.context.scene
    total, prev = 0.0, None
    for f in range(f0, f1 + 1):
        scene.frame_set(f)
        p = cam.matrix_world.translation.copy()
        if prev is not None:
            total += (p - prev).length
        prev = p
    return total
