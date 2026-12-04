#!/usr/bin/env python3
"""Assemble a dialogue film: picture + end card, each voice line at its film time, sound effects, quiet music, loudness.
Usage: scripts/assemble_dialogue.py <project_dir> <picture.mp4> <out.mp4> [--music music_v1.mp3] [--music-gain 0.2] [--end-sfx chime]
"""
import argparse, json, os, subprocess
ap = argparse.ArgumentParser()
ap.add_argument("project"); ap.add_argument("picture"); ap.add_argument("out")
ap.add_argument("--music", default="music_v1.mp3"); ap.add_argument("--music-gain", type=float, default=0.20)
ap.add_argument("--end-sfx", default="chime"); ap.add_argument("--audio-only", action="store_true")
ap.add_argument("--music-through", action="store_true", help="keep the music under the end card and fade it out, instead of cutting it dead")
a = ap.parse_args()
P = os.path.abspath(a.project)
tl = os.path.join(P, "timeline.json")
subprocess.run(["blender", "-b", "--factory-startup", "--python-exit-code", "1", "--python", os.path.join(P, "film.py"), "--",
                "--out", "/dev/null", "--dump", tl], check=True, capture_output=True)
T = json.load(open(tl))
fps = T["fps"]
end_n = len([f for f in os.listdir(os.path.join(P, "endcard", "frames")) if f.endswith(".png")])
total = (T["film_frames"] + end_n) / fps
inputs, parts, vox, fx = [], [], [], []
def add(path):
    inputs.extend(["-i", path]); return len(inputs) // 2 - 1
for l in T["lines"]:
    k = add(os.path.join(P, "audio", "lines", l["id"] + ".mp3")); d = int(l["film_time"] * 1000)
    parts.append(f"[{k}:a]adelay={d}|{d}[v{k}]"); vox.append(f"[v{k}]")
events = list(T.get("sfx", []))
if a.end_sfx:
    events.append({"film_frame": T["film_frames"] + 1, "sfx": a.end_sfx, "gain": 0.45})
for e in events:
    k = add(os.path.join(P, "audio", "sfx", e["sfx"] + ".mp3")); d = int(e["film_frame"] / fps * 1000)
    parts.append(f"[{k}:a]silenceremove=start_periods=1:start_threshold=-40dB,volume={e['gain']},adelay={d}|{d}[s{k}]"); fx.append(f"[s{k}]")
m = add(os.path.join(P, "audio", a.music))
cut = T["film_frames"] / fps                      # hard cut to the logo: music stops dead with the picture
if a.music_through:
    cut = total
fc = ";".join(parts) + f";{''.join(vox)}amix=inputs={len(vox)}:normalize=0,apad,atrim=0:{total:.3f},asplit[vox][key];" \
     f"[{m}:a]atrim=0:{cut:.3f},volume={a.music_gain},afade=t=in:d=0.5,afade=t=out:st={cut - (1.6 if a.music_through else 0.06):.3f}:d={1.6 if a.music_through else 0.06},apad,atrim=0:{total:.3f}[mus];" \
     f"[mus][key]sidechaincompress=threshold=0.03:ratio=5:attack=15:release=400[duck];" \
     f"{''.join(fx)}amix=inputs={len(fx)}:normalize=0,apad,atrim=0:{total:.3f}[fxb];" \
     f"[vox][duck][fxb]amix=inputs=3:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
mix = os.path.join(P, "audio", "mix.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y"] + inputs + ["-filter_complex", fc, "-map", "[aout]", "-ar", "48000", mix], check=True)
print("audio", mix, f"{total:.2f}s", "lines", [(l["id"], round(l["film_time"], 2)) for l in T["lines"]])
if a.audio_only:
    raise SystemExit
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.picture, "-framerate", str(fps), "-start_number", "0",
                "-i", os.path.join(P, "endcard", "frames", "%d.png"), "-i", mix,
                "-filter_complex", f"[0:v]fps={fps},format=yuv420p[a];[1:v]fps={fps},format=yuv420p[b];[a][b]concat=n=2:v=1:a=0[v]",
                "-map", "[v]", "-map", "2:a", "-c:v", "libx264", "-crf", "15", "-preset", "slow", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-t", f"{total:.3f}", a.out], check=True)
print("wrote", a.out)
