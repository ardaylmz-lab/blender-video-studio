#!/usr/bin/env python3
"""Burn dialogue subtitles into a finished film: two or three words at a time, bottom centre, no animation.
Usage: scripts/burn_subtitles.py <project_dir> <in.mp4> <out.mp4> --font <file.ttf> [--size 40] [--margin 64] [--words 3]
Word times come from audio/lines/<id>_mouth.json, line starts from timeline.json (written by film.py --dump).
"""
import argparse, json, os, re, subprocess
ap = argparse.ArgumentParser()
ap.add_argument("project"); ap.add_argument("src"); ap.add_argument("out"); ap.add_argument("--font", required=True)
ap.add_argument("--size", type=int, default=40); ap.add_argument("--margin", type=int, default=64); ap.add_argument("--words", type=int, default=3)
a = ap.parse_args()
P = os.path.abspath(a.project)
T = json.load(open(os.path.join(P, "timeline.json")))
fam = subprocess.run(["fc-scan", "--format", "%{family[0]}", a.font], capture_output=True, text=True).stdout.strip()


def ts(t):
    h, m = int(t // 3600), int(t % 3600 // 60)
    return f"{h}:{m:02d}:{t % 60:05.2f}"


cues = []
for l in T["lines"]:
    words = [w for w in json.load(open(os.path.join(P, "audio", "lines", l["id"] + "_mouth.json")))["words"] if not w[0].startswith("[")]
    sents, cur = [], []
    for w in words:                                      # a cue never straddles two sentences
        cur.append(w)
        if re.search(r"[.!?\u2026]$", w[0]):
            sents.append(cur); cur = []
    if cur:
        sents.append(cur)
    merged = []
    for sn in sents:                                     # split each sentence into even chunks of at most --words: 4 -> 2+2, 7 -> 3+2+2, never a lone last word
        k = -(-len(sn) // a.words); base, extra, i = len(sn) // k, len(sn) % k, 0
        for j in range(k):
            n = base + (1 if j < extra else 0)
            merged.append(sn[i:i + n]); i += n
    for k, g in enumerate(merged):
        st = l["film_time"] + g[0][1]
        en = l["film_time"] + (merged[k + 1][0][1] if k + 1 < len(merged) else g[-1][2] + 0.30)
        cues.append([st, max(en, st + 0.35), " ".join(w[0] for w in g)])
for c0, c1 in zip(cues, cues[1:]):                       # one cue at a time
    c0[1] = min(c0[1], c1[0])
ass = os.path.join(P, "out", "subtitles.ass")
os.makedirs(os.path.dirname(ass), exist_ok=True)
with open(ass, "w") as f:
    f.write("[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
            f"Style: S,{fam},{a.size},&H00F2F7FA,&H00F2F7FA,&H99000000,&H80000000,0,0,0,0,100,100,0,0,1,1.4,1.2,2,60,60,{a.margin},1\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    for st, en, tx in cues:
        f.write(f"Dialogue: 0,{ts(st)},{ts(en)},S,,0,0,0,,{tx}\n")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.src, "-vf", f"ass={ass}:fontsdir={os.path.dirname(os.path.abspath(a.font))}",
                "-c:v", "libx264", "-crf", "15", "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", a.out], check=True)
print("font", fam, "cues", len(cues)); [print(f"{st:6.2f} {en:6.2f}  {tx}") for st, en, tx in cues]
