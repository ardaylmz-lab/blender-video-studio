#!/usr/bin/env python3
"""Voice file + ElevenLabs alignment -> per-frame mouth data for lip sync.
Usage: scripts/vo_envelope.py audio.mp3 alignment.json out.json [fps]
Output: {"fps", "open": [0..1 per frame], "shape": [-1 narrow .. +1 wide per frame], "words": [[word, start_s, end_s], ...]}
"""
import json, math, struct, subprocess, sys
audio, align, out = sys.argv[1:4]
fps = int(sys.argv[4]) if len(sys.argv) > 4 else 24
SR = 16000
pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", audio, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                     capture_output=True, check=True).stdout
n = len(pcm) // 2
s = struct.unpack(f"<{n}h", pcm)
spf = SR / fps
frames = int(math.ceil(n / spf))
rms = []
for f in range(frames):
    a, b = int(f * spf), min(n, int((f + 1) * spf))
    rms.append(math.sqrt(sum(v * v for v in s[a:b]) / max(1, b - a)) / 32768)
peak = sorted(rms)[int(len(rms) * 0.95)] or 1.0
op = [min(1.0, (v / peak) ** 0.6) if v / peak > 0.08 else 0.0 for v in rms]
al = json.load(open(align))["alignment"]
ch, st, en = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
shape = [0.0] * frames
voiced = [False] * frames
WIDE, NARROW = set("eiay"), set("ouw")
for c, a, b in zip(ch, st, en):
    for f in range(int(a * fps), min(frames, int(b * fps) + 1)):
        if c.isalpha():
            voiced[f] = True
            shape[f] = 1.0 if c.lower() in WIDE else -1.0 if c.lower() in NARROW else shape[f]
        if c.lower() in "mbp":
            op[f] *= 0.15  # lips close on bilabials
op = [o if v else 0.0 for o, v in zip(op, voiced)]
# attack fast, release slower: mouths snap open and ease shut
sm = []
prev = 0.0
for o in op:
    prev = o if o > prev else prev * 0.55 + o * 0.45
    sm.append(round(prev, 3))
words, cur, ws = [], "", None
for c, a, b in zip(ch, st, en):
    if c.strip():
        if not cur: ws = a
        cur += c; we = b
    elif cur:
        words.append([cur, round(ws, 3), round(we, 3)]); cur = ""
if cur: words.append([cur, round(ws, 3), round(we, 3)])
json.dump({"fps": fps, "open": sm, "shape": shape, "words": words}, open(out, "w"))
print("frames", frames, "words", len(words), "first", words[:9])
