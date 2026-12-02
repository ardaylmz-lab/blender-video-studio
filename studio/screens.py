"""Animated screens: a UI is a real web page rendered to stills; a per-scene-frame image sequence (symlinks to the
few distinct stills) is mapped as an emissive texture, so screen state is a function of the frame like everything else."""
import os
import bpy


def build_sequence(seq_dir, state_for_frame, states_dir, n_frames, ext="png"):
    """Create seq_dir/scr_0001.png ... as relative symlinks to states_dir/<state>.png."""
    os.makedirs(seq_dir, exist_ok=True)
    for f in os.listdir(seq_dir):
        os.remove(os.path.join(seq_dir, f))
    rel = os.path.relpath(states_dir, seq_dir)
    last = None
    for f in range(1, n_frames + 1):
        last = state_for_frame.get(f, last)
        os.symlink(os.path.join(rel, f"{last}.{ext}"), os.path.join(seq_dir, f"scr_{f:04d}.{ext}"))


def sequence_material(name, seq_dir, n_frames, strength=1.0, ext="png"):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    t = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(os.path.join(seq_dir, f"scr_0001.{ext}"))
    img.source = "SEQUENCE"
    t.image = img
    t.extension = "EXTEND"
    t.image_user.frame_start = 1
    t.image_user.frame_offset = 0
    t.image_user.frame_duration = n_frames
    t.image_user.use_auto_refresh = True
    b.inputs["Base Color"].default_value = (0.005, 0.005, 0.005, 1)
    b.inputs["Roughness"].default_value = 0.12
    nt.links.new(t.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = strength
    return m
