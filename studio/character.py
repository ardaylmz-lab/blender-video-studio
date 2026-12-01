"""'Winner': a tiny 9:16 ad card with a face. Simple volumes the pipeline renders flawlessly; emotion comes from posing."""
from . import core
from .materials import principled


def winner(loc, body_color="#17323A", name="winner", face_color="#FAF7EE", eye_color="#142426", eye_glow=0.0,
           foot_color="#C4EA36", face_glow=0.35):
    """Root origin sits on the ground between the feet. Faces -Y. Total height ~0.104 m."""
    W, D, H, FOOT = 0.056, 0.030, 0.094, 0.008
    root = core.empty(f"RIG_{name}", loc)
    body = principled(f"MAT_{name}_body", body_color, 0.42, rough_var=0.07, var_scale=90)
    b = core.box(f"HERO_{name}_body", (W, D, H), (0, 0, FOOT + H / 2), body, bevel=0.009, segments=7, parent=root)
    face = principled(f"MAT_{name}_face", face_color, 0.22, coat=1.0, coat_rough=0.05, emission=face_color, emission_strength=face_glow)
    core.box(f"HERO_{name}_face", (W - 0.016, 0.0012, H - 0.018), (0, -D / 2 - 0.0002, FOOT + H / 2), face,
             bevel=0.0005, segments=2, parent=root)
    eye = principled(f"MAT_{name}_eye", eye_color, 0.4, emission=eye_color, emission_strength=eye_glow)
    eyes = []
    for sx in (-1, 1):
        eyes.append(core.box(f"HERO_{name}_eye_{'L' if sx < 0 else 'R'}", (0.0085, 0.0008, 0.0165),
                             (sx * 0.0105, -D / 2 - 0.0011, FOOT + H * 0.57), eye, bevel=0.0003, segments=1, parent=root))
    mouth = core.box(f"HERO_{name}_mouth", (0.012, 0.0008, 0.0035), (0, -D / 2 - 0.0011, FOOT + H * 0.40), eye,
                     bevel=0.0003, segments=1, parent=root)
    foot = principled(f"MAT_{name}_foot", foot_color, 0.42, rough_var=0.07, var_scale=90)
    feet = []
    for sx in (-1, 1):
        feet.append(core.box(f"HERO_{name}_foot_{'L' if sx < 0 else 'R'}", (0.016, 0.022, FOOT + 0.004),
                             (sx * 0.013, 0, (FOOT + 0.004) / 2), foot, bevel=0.0025, segments=3, parent=root))
    root["parts"] = [o.name for o in [b, mouth] + eyes + feet]
    return root
