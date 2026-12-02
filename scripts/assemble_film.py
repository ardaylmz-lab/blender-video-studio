#!/usr/bin/env python3
"""Assemble the final film: 3D picture + end card, voice segments placed from the timeline, music under it, loudness.
Usage: scripts/assemble_film.py <project_dir> <film_3d.mp4> <out.mp4> [--voice jessica] [--music music_v1.mp3]
"""
import argparse, json, os, subprocess, sys
ap = argparse.ArgumentParser()
ap.add_argument("project"); ap.add_argument("picture"); ap.add_argument("out")
ap.add_argument("--voice", default="jessica"); ap.add_argument("--music", default="music_v1.mp3")
ap.add_argument("--music-gain", type=float, default=0.30)
ap.add_argument("--audio-only", default=None)
ap.add_argument("--no-sfx", action="store_true")
ap.add_argument("--mux-only", default=None, help="existing film mp4: keep its picture, replace the audio")
a = ap.parse_args()
P = os.path.abspath(a.project)
tl = os.path.join(P, "timeline.json")
subprocess.run(["blender", "-b", "--factory-startup", "--python-exit-code", "1", "--python", os.path.join(P, "film.py"), "--",
                "--out", "/dev/null", "--dump", tl, "--voice", a.voice], check=True, capture_output=True)
T = json.load(open(tl))
fps = T["fps"]
end_frames = len([f for f in os.listdir(os.path.join(P, "endcard", "frames")) if f.endswith(".png")])
total = (T["film_frames"] + end_frames) / fps
vo = os.path.join(P, "audio", f"vo_{a.voice}.mp3")
music = os.path.join(P, "audio", a.music)
parts, labels = [], []
for i, seg in enumerate(T["vo"]):
    d = int(seg["film_time"] * 1000)
    parts.append(f"[0:a]atrim={seg['src_start']:.3f}:{seg['src_end']:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.01,"
                 f"afade=t=out:st={seg['src_end'] - seg['src_start'] - 0.05:.3f}:d=0.05,adelay={d}|{d}[v{i}]")
    labels.append(f"[v{i}]")
n = len(labels)
events = [] if a.no_sfx or not os.path.exists(os.path.join(P, "audio", "sfx_events.json")) else json.load(open(os.path.join(P, "audio", "sfx_events.json")))
inputs = ["-i", vo, "-i", music]
sfx_labels = []
for k, e in enumerate(events):          # one input per event: onset trimmed so the sound starts on its frame
    inputs += ["-i", os.path.join(P, "audio", "sfx", e["sfx"] + ".mp3")]
    d = int(e["film_frame"] / fps * 1000)
    parts.append(f"[{k + 2}:a]silenceremove=start_periods=1:start_threshold=-40dB,volume={e['gain']},adelay={d}|{d}[s{k}]")
    sfx_labels.append(f"[s{k}]")
fc = ";".join(parts) + f";{''.join(labels)}amix=inputs={n}:normalize=0,apad,atrim=0:{total:.3f},asplit[vox][key];" \
     f"[1:a]atrim=0:{total:.3f},volume={a.music_gain},afade=t=in:d=0.4,afade=t=out:st={total - 1.6:.3f}:d=1.6[mus];" \
     f"[mus][key]sidechaincompress=threshold=0.03:ratio=6:attack=15:release=350[duck];"
if sfx_labels:
    fc += f"{''.join(sfx_labels)}amix=inputs={len(sfx_labels)}:normalize=0,apad,atrim=0:{total:.3f}[fx];" \
          f"[vox][duck][fx]amix=inputs=3:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
else:
    fc += "[vox][duck]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
mix = a.audio_only or os.path.join(P, "audio", "mix.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y"] + inputs + ["-filter_complex", fc, "-map", "[aout]", "-ar", "48000", mix], check=True)
print("audio", mix, f"{total:.2f}s")
if a.audio_only:
    sys.exit(0)
if a.mux_only:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.mux_only, "-i", mix, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest", a.out], check=True)
    print("wrote", a.out)
    sys.exit(0)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.picture, "-framerate", str(fps), "-start_number", "0",
                "-i", os.path.join(P, "endcard", "frames", "%d.png"), "-i", mix,
                "-filter_complex", f"[0:v]fps={fps},format=yuv420p[a];[1:v]fps={fps},format=yuv420p[b];[a][b]concat=n=2:v=1:a=0[v]",
                "-map", "[v]", "-map", "2:a", "-c:v", "libx264", "-crf", "15", "-preset", "slow", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-t", f"{total:.3f}", a.out], check=True)
print("wrote", a.out)
