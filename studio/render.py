"""Render presets. On a CPU-only box previews are low-sample Cycles (EEVEE on software GL is slower and wrong)."""
import bpy

PRESETS = {
    "form":    dict(engine="BLENDER_WORKBENCH", scale=0.5, samples=1),
    "tiny":    dict(engine="CYCLES", scale=0.25, samples=24, threshold=0.1),
    "preview": dict(engine="CYCLES", scale=0.5, samples=48, threshold=0.05),
    "fast":    dict(engine="CYCLES", scale=1.0, samples=96, threshold=0.03),
    "look":    dict(engine="CYCLES", scale=1.0, samples=160, threshold=0.02),
    "final":   dict(engine="CYCLES", scale=1.0, samples=512, threshold=0.01),
}


def enable_gpu(kinds=("OPTIX", "CUDA", "METAL")):
    """Enable the first available GPU backend; only devices of that exact type (never the CPU or a second backend).
    Returns the backend name or None."""
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in kinds:
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        devs = [d for d in prefs.devices if d.type == kind]
        if devs:
            for d in prefs.devices:
                d.use = d.type == kind
            print("## GPU", kind, [d.name for d in devs])
            return kind
    return None


def setup(preset="preview", res=(1920, 1080), fps=24, exposure=0.0, motion_blur=False, device="CPU", look=None):
    p = PRESETS[preset]
    s = bpy.context.scene
    r = s.render
    r.engine = p["engine"]
    r.resolution_x, r.resolution_y = res
    r.resolution_percentage = int(p["scale"] * 100)
    r.fps = fps
    r.image_settings.media_type = "IMAGE"
    r.image_settings.file_format = "PNG"
    r.film_transparent = False
    s.view_settings.view_transform = "AgX"
    s.view_settings.exposure = exposure
    if look:
        s.view_settings.look = look  # raises if the name is wrong: never guess silently
    if p["engine"] == "CYCLES":
        c = s.cycles
        if device == "GPU":
            if not enable_gpu():
                raise RuntimeError("GPU requested but no Cycles GPU backend is available")
        c.device = device
        if device == "GPU":
            c.denoising_use_gpu = True   # CPU denoise was the bottleneck with one Blender per GPU
        c.samples = p["samples"]
        c.use_adaptive_sampling = True
        c.adaptive_threshold = p["threshold"]
        c.use_denoising = True
        c.max_bounces = 8
        c.caustics_reflective = False
        c.caustics_refractive = False
        r.use_motion_blur = motion_blur
    return s


def still(path, frame=1):
    s = bpy.context.scene
    s.frame_set(frame)
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)
