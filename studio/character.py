"""'Winner': a tiny 9:16 ad card with a face. Simple volumes the pipeline renders flawlessly; emotion comes from posing."""
from . import core
from .materials import principled


def winner(loc, body_color="#17323A", name="winner", face_color="#FAF7EE", eye_color="#142426", eye_glow=0.0,
           foot_color="#C4EA36", face_glow=0.35, blush_color="#CDB2FF", body_mat=None, bevel_segments=7):
    """Root origin sits on the ground between the feet. Faces -Y. Total height ~0.104 m."""
    W, D, H, FOOT = 0.056, 0.030, 0.094, 0.008
    root = core.empty(f"RIG_{name}", loc)
    body = body_mat or principled(f"MAT_{name}_body", body_color, 0.42, rough_var=0.07, var_scale=90)
    b = core.box(f"HERO_{name}_body", (W, D, H), (0, 0, FOOT + H / 2), body, bevel=0.009, segments=bevel_segments, parent=root)
    face = principled(f"MAT_{name}_face", face_color, 0.22, coat=1.0, coat_rough=0.05, emission=face_color, emission_strength=face_glow)
    core.box(f"HERO_{name}_face", (W - 0.016, 0.0012, H - 0.018), (0, -D / 2 - 0.0002, FOOT + H / 2), face,
             bevel=0.0005, segments=2, parent=root)
    eye = principled(f"MAT_{name}_eye", eye_color, 0.4, emission=eye_color, emission_strength=eye_glow)
    eyes = []
    for sx in (-1, 1):
        eyes.append(core.box(f"HERO_{name}_eye_{'L' if sx < 0 else 'R'}", (0.0092, 0.0008, 0.0175),
                             (sx * 0.0108, -D / 2 - 0.0011, FOOT + H * 0.57), eye, bevel=0.0028, segments=5, parent=root))
        # glint: child of the eye so blinks squash it too
        core.box(f"HERO_{name}_glint_{'L' if sx < 0 else 'R'}", (0.0026, 0.0004, 0.0034), (-0.0016, -0.0005, 0.0042),
                 principled(f"MAT_{name}_glint", face_color, 0.3, emission=face_color, emission_strength=1.5),
                 bevel=0.0009, segments=3, parent=eyes[-1])
        core.cylinder(f"HERO_{name}_blush_{'L' if sx < 0 else 'R'}", 0.0042, 0.0004, (sx * 0.0138, -D / 2 - 0.0009, FOOT + H * 0.44),
                      principled(f"MAT_{name}_blush", blush_color, 0.6), segments=32, parent=root).rotation_euler.x = 1.5708
    mouth = core.box(f"HERO_{name}_mouth", (0.012, 0.0008, 0.0035), (0, -D / 2 - 0.0011, FOOT + H * 0.40), eye,
                     bevel=0.0014, segments=4, parent=root)
    foot = principled(f"MAT_{name}_foot", foot_color, 0.42, rough_var=0.07, var_scale=90)
    feet = []
    for sx in (-1, 1):
        feet.append(core.box(f"HERO_{name}_foot_{'L' if sx < 0 else 'R'}", (0.016, 0.022, FOOT + 0.004),
                             (sx * 0.013, 0, (FOOT + 0.004) / 2), foot, bevel=0.0025, segments=3, parent=root))
    root["parts"] = [o.name for o in [b, mouth] + eyes + feet]
    return root
