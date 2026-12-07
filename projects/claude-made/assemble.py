#!/usr/bin/env python3
"""Assemble "Being Made": 3D frames (+ clay / wire passes) + note overlays + 2D tail + end cards, and the sound mix.
Usage: python3 projects/claude-made/assemble.py <beauty.mp4> <clay.mp4> <wire.mp4> <out.mp4>
The 3D mp4s come from the GPU box (scripts/box/run_being_made_job.sh). Everything else is local.
"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image

P = os.path.dirname(os.path.abspath(__file__))
beauty, clay, wire, out = sys.argv[1:5]
T = json.load(open(os.path.join(P, "timeline.json")))
FPS, W, H = T["fps"], 1920, 1080
N3D = T["film_frames"]
s7 = next(s for s in T["shots"] if s["name"] == "S7")["film_start"]
CL = range(s7 + T["layers"]["clay"][0], s7 + T["layers"]["clay"][1] + 1)
WR = range(s7 + T["layers"]["wire"][0], s7 + T["layers"]["wire"][1] + 1)
POST = sorted(os.listdir(os.path.join(P, "out", "post")))
CARDS = sorted(os.listdir(os.path.join(P, "endcard", "frames")), key=lambda n: int(n.split(".")[0]))
HEAD = 10                                                  # open mid-action: the first piece is already arriving, the note half typed
TOTAL = N3D - HEAD + len(POST) + len(CARDS)
SR = 48000


def frames(path):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3:
            return
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)


def decode(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


# ---------------------------------------------------------------- sound
n = int(TOTAL / FPS * SR)
mix = np.zeros((n, 2), np.float32)
mus = decode(os.path.join(P, "audio", "music_v2.mp3"))[:n]
t = np.arange(len(mus)) / SR
sec = lambda f: (f - HEAD) / FPS
shot = {s["name"]: s["film_start"] for s in T["shots"]}
ramp = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1)
env = 0.55 * ramp(t, 0.0, 0.8)
j0, j1 = sec(shot["S4a"] + 6), sec(shot["S4b"])                       # the shaking: the music stutters with her
gate = ((t >= j0) & (t < j1) & (((t - j0) % 0.32) < 0.10))
env = np.where(gate, env * 0.08, env)
e0, e1 = sec(shot["S5a"]), sec(shot["S6a"])                           # the edge: almost nothing
env = env * (1 - 0.62 * ramp(t, e0, e0 + 0.6) * (1 - ramp(t, e1 - 0.2, e1 + 0.9)))
env = env * (1 + 0.30 * ramp(t, sec(shot["S6c"]), sec(shot["S7"]) + 1.0))   # the team, then the reveal: fuller
env = env * (1 - ramp(t, TOTAL / FPS - 2.2, TOTAL / FPS - 0.1))
mix[:len(mus)] += mus * env[:, None]
cache = {}
for e in json.load(open(os.path.join(P, "audio", "events.json"))):
    s = cache.setdefault(e["sfx"], decode(os.path.join(P, "audio", "sfx", e["sfx"] + ".mp3")))
    i = int(sec(e["film_frame"]) * SR)
    k = min(len(s), n - i)
    if k > 0 and i >= 0:
        mix[i:i + k] += s[:k] * e["gain"]
wav = os.path.join(P, "audio", "mix.wav")
raw_wav = wav + ".raw.wav"
import wave
with wave.open(raw_wav, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(mix, -1, 1) * 32767).astype("<i2").tobytes())
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw_wav, "-af", "loudnorm=I=-15:TP=-1.5:LRA=11", "-ar", str(SR), wav], check=True)
os.remove(raw_wav)
print("audio", round(n / SR, 2), "s")

# ---------------------------------------------------------------- picture
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "15", "-preset", "slow", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
cl, wr = list(frames(clay)), list(frames(wire))
ov_dir = os.path.join(P, "out", "overlay")
k = 0
for f, img in enumerate(frames(beauty)):
    if f >= N3D:
        break
    if f < HEAD:
        continue
    if f in CL and f - CL.start < len(cl):
        img = cl[f - CL.start]
    elif f in WR and f - WR.start < len(wr):
        img = wr[f - WR.start]
    ovp = os.path.join(ov_dir, f"{f:04d}.png")
    if os.path.exists(ovp):
        o = np.asarray(Image.open(ovp).convert("RGBA"), np.float32) / 255
        img = (img.astype(np.float32) * (1 - o[..., 3:]) + o[..., :3] * 255 * o[..., 3:]).astype(np.uint8)
    enc.stdin.write(np.ascontiguousarray(img).tobytes()); k += 1
assert k == N3D - HEAD, f"3D frames: got {k}, need {N3D - HEAD}"
for name in POST:
    enc.stdin.write(np.asarray(Image.open(os.path.join(P, "out", "post", name)).convert("RGB")).tobytes())
for name in CARDS:
    enc.stdin.write(np.asarray(Image.open(os.path.join(P, "endcard", "frames", name)).convert("RGB")).tobytes())
enc.stdin.close(); enc.wait()
print("wrote", out, TOTAL, "frames", round(TOTAL / FPS, 2), "s")
