#!/usr/bin/env python3
"""Draw zone and desk labels on the rendered plan. Usage: label_plan.py out/"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
out = sys.argv[1]
m = json.load(open(os.path.join(out, "plan_meta.json")))
im = Image.open(os.path.join(out, "plan_raw.png")).convert("RGB")
W, H = im.size
ppm = W / m["scale"]
px = lambda x, y: (W / 2 + (x - m["cx"]) * ppm, H / 2 - (y - m["cy"]) * ppm)
d = ImageDraw.Draw(im, "RGBA")
def font(sz):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
        if os.path.exists(f): return ImageFont.truetype(f, sz)
    return ImageFont.load_default()
STY = {"zone": ((20, 36, 38, 235), (212, 243, 92), 24), "desk": ((112, 92, 255, 235), (255, 255, 255), 17),
       "surface": ((126, 222, 200, 235), (20, 36, 38), 15), "wall": ((250, 247, 238, 235), (20, 36, 38), 14), "prop": ((120, 128, 128, 235), (255, 255, 255), 14)}
order = ["wall", "prop", "surface", "desk", "zone"]
for kind in order:
    for name, t in m["tags"].items():
        if t["kind"] != kind or name == "OVERVIEW": continue
        bg, fg, sz = STY[kind]
        f = font(sz)
        x, y = px(t["pos"][0], t["pos"][1])
        if kind == "zone":   # lift zone names clear of desk / surface labels sitting on the same spot
            for n2, t2 in m["tags"].items():
                if t2["kind"] in ("desk", "surface"):
                    x2, y2 = px(t2["pos"][0], t2["pos"][1])
                    if abs(x2 - x) < 150 and abs(y2 - y) < 30:
                        y -= 46
                        break
        x = min(max(x, 70), W - 70); y = min(max(y, 20), H - 20)
        tw = d.textlength(name, font=f)
        d.rounded_rectangle((x - tw / 2 - 8, y - sz / 2 - 6, x + tw / 2 + 8, y + sz / 2 + 6), 7, fill=bg)
        d.text((x - tw / 2, y - sz / 2 - 2), name, font=f, fill=fg)
# compass + scale bar
f = font(18)
x0, y0 = px(0.3, -0.9); x1, _ = px(2.3, -0.9)
d.line((x0, y0, x1, y0), fill=(20, 36, 38, 255), width=5); d.text((x0, y0 + 8), "2 m", font=f, fill=(20, 36, 38))
d.text((W - 330, 20), "N ^   windows on the south wall", font=f, fill=(20, 36, 38))
im.save(os.path.join(out, "valid_office_plan.png")); print("labelled", im.size)
