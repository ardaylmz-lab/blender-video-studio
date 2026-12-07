#!/usr/bin/env python3
"""Build the "how it was made" proof video: page frames from proof.html over real video windows from the film and its renders.
Usage: python3 projects/claude-made/proof/build.py <out.mp4>
"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
P = os.path.dirname(D)
spec = json.load(open(os.path.join(D, "spec.json")))
out = sys.argv[1]
FPS, W, H = spec["fps"], 1920, 1080
TOTAL = spec["scenes"][-1]["end"]
work = os.path.join(P, "out", "proof_work"); os.makedirs(work, exist_ok=True)

# 1. page frames (Playwright)
pages = os.path.join(work, "pages"); os.makedirs(pages, exist_ok=True)
js = os.path.join(work, "pages.js")
open(js, "w").write(r"""
const { chromium } = require('playwright'); const fs=require('fs');
const [html, spec, src, outd, n] = process.argv.slice(2);
(async()=>{ const b=await chromium.launch(); const p=await b.newPage({viewport:{width:1920,height:1080}});
 await p.addInitScript(([s,c])=>{window.SPEC=s;window.SRC=c;}, [JSON.parse(fs.readFileSync(spec)), fs.readFileSync(src,'utf8').split('\n')]);
 await p.goto('file://'+html); await p.evaluate(()=>document.fonts.ready); await p.waitForTimeout(300);
 for(let f=0;f<+n;f++){ await p.evaluate(f=>window.draw(f), f); await p.screenshot({path:`${outd}/${String(f).padStart(4,'0')}.png`, omitBackground:true}); }
 await b.close(); })();
""")
if len(os.listdir(pages)) < TOTAL:
    subprocess.run(["node", js, os.path.join(D, "proof.html"), os.path.join(D, "spec.json"), os.path.join(P, "film.py"), pages, str(TOTAL)], check=True)
print("pages", len(os.listdir(pages)))

# 2. the source frames each window needs
need = {}
for sc in spec["scenes"]:
    for h in sc["holes"]:
        for f in range(sc["start"], sc["end"]):
            k = h["from"] + int((f - sc["start"]) * h["rate"]) % h["loop"]
            need.setdefault(h["src"], set()).add(k)
cache = {}
for src, ks in need.items():
    path = spec["sources"][src]
    path = path if os.path.isabs(path) else os.path.normpath(os.path.join(D, path))
    ks = sorted(ks)
    sel = "+".join(f"eq(n,{k})" for k in ks)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"select='{sel}'", "-vsync", "0", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    arr = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
    assert len(arr) == len(ks), (src, len(arr), len(ks))
    for k, a in zip(ks, arr):
        cache[(src, k)] = Image.fromarray(a)
print("source frames", len(cache), flush=True)

# 3. composite and encode
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", os.path.join(work, "silent.mp4")], stdin=subprocess.PIPE)
memo = {}
for f in range(TOTAL):
    sc = next(s for s in spec["scenes"] if s["start"] <= f < s["end"])
    canvas = Image.new("RGB", (W, H), (20, 20, 19))
    for h in sc["holes"]:
        k = h["from"] + int((f - sc["start"]) * h["rate"]) % h["loop"]
        key = (h["src"], k, h["w"], h["h"], h.get("blur", 0), h.get("dim", 0))
        if key not in memo:
            im = cache[(h["src"], k)].resize((h["w"], h["h"]), Image.LANCZOS)
            if h.get("blur"):
                im = im.filter(ImageFilter.GaussianBlur(h["blur"]))
            if h.get("dim"):
                im = Image.blend(im, Image.new("RGB", im.size, (12, 12, 11)), h["dim"])
            if len(memo) > 400:
                memo.clear()
            memo[key] = im
        canvas.paste(memo[key], (h["x"], h["y"]))
    page = Image.open(os.path.join(pages, f"{f:04d}.png")).convert("RGBA")
    canvas = Image.alpha_composite(canvas.convert("RGBA"), page).convert("RGB")
    enc.stdin.write(canvas.tobytes())
    if f % 100 == 0:
        print("frame", f, flush=True)
enc.stdin.close(); enc.wait()

# 4. sound: a calm bed, whooshes on scene changes
music = os.path.join(P, "audio", "proof_music.mp3")
cuts = [s["start"] / FPS for s in spec["scenes"][1:]]
dl = "".join(f"[1:a]volume=0.18,adelay={int(t * 1000)}|{int(t * 1000)}[w{i}];" for i, t in enumerate(cuts))
mixin = "".join(f"[w{i}]" for i in range(len(cuts)))
dur = TOTAL / FPS
fc = dl + f"[0:a]volume=0.55,afade=t=in:d=0.8,afade=t=out:st={dur - 2.0:.2f}:d=2.0,apad,atrim=0:{dur:.3f}[m];" \
     f"{mixin}amix=inputs={len(cuts)}:normalize=0,apad,atrim=0:{dur:.3f}[w];[m][w]amix=inputs=2:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11[a]"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", music, "-i", os.path.join(P, "audio", "sfx", "whoosh.mp3"), "-i", os.path.join(work, "silent.mp4"),
                "-filter_complex", fc, "-map", "2:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-t", f"{dur:.3f}",
                "-movflags", "+faststart", out], check=True)
print("wrote", out, TOTAL, "frames", round(dur, 2), "s")
