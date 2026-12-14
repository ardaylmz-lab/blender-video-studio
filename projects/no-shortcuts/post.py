#!/usr/bin/env python3
"""Finish "No Shortcuts": word-by-word captions (with the rainbow-subtitles gag), the Claude-chat outro, the end card,
and the sound mix (dialogue, sfx, music ducked under dialogue, loudnorm). All times come from timeline.json.
Usage: python3 post.py <film_3d.mp4> <out.mp4> [--skip-html] [--frames N (preview: stop after N output frames)]
"""
import argparse, json, os, re, subprocess
import numpy as np
from PIL import Image

P = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("out")
ap.add_argument("--skip-html", action="store_true"); ap.add_argument("--frames", type=int, default=0)
ap.add_argument("--patch", default=None, help="dir of re-rendered film frames NNNN.png that replace those frames")
ap.add_argument("--aspect", default="v", choices=["v", "h"])
a = ap.parse_args()
HS = "_h" if a.aspect == "h" else ""
T = json.load(open(os.path.join(P, f"timeline{HS}.json")))
FPS, NF = T["fps"], T["film_frames"]
W, H = T["res"]
N_OUT, N_CARD, SHRINK, XF = 110, 140, 16, 6
TOTAL = NF + N_OUT + N_CARD
CARD = (48, 560, 984, 984) if a.aspect == "v" else (440, 250, 1040, 585)   # the hole in outro(_h).html where the film plays
OUT = os.path.join(P, "out")

# ---------------------------------------------------------------- captions
COL = {"claude": "#FF8A4C", "blender": "#5AB0FF", "chatgpt": "#7FE3BE", "grok": "#FFD447", "crew": "#FFB38A"}


def ass_col(h, a=0):
    h = h.lstrip("#")
    return f"&H{a:02X}{h[4:6]}{h[2:4]}{h[0:2]}&".upper()


def ts(t):
    t = max(0.0, t)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def chunks(words, n=3):
    sents, cur = [], []
    for w in words:
        cur.append(w)
        if re.search(r"[.!?…]$", w[0]):
            sents.append(cur); cur = []
    if cur:
        sents.append(cur)
    out = []
    for sn in sents:
        k = -(-len(sn) // n); base, extra, i = len(sn) // k, len(sn) % k, 0
        for j in range(k):
            m = base + (1 if j < extra else 0)
            out.append(sn[i:i + m]); i += m
    return out


def spoken(words):
    """Only the words that are said. Voice directions like [gruff] or (quietly) never reach the screen, even when the
    alignment splits them over several words ("[eye", "glistens]")."""
    out, depth = [], 0
    for w in words:
        t = w[0]
        keep = ""
        for ch in t:
            if ch in "[(":
                depth += 1
            elif ch in "])":
                depth = max(0, depth - 1)
            elif depth == 0:
                keep += ch
        keep = keep.strip()
        if keep and re.search(r"[A-Za-z0-9]", keep):
            out.append([keep, w[1], w[2]])
    return out


SHOT_ENDS = [(sh["film_start"] + sh["n"]) / FPS for sh in T["shots"]]
lines = {l["id"]: l for l in T["lines"]}
events = []                                                  # (start, end, text)
cues = []
for l in T["lines"]:
    words = spoken(json.load(open(os.path.join(P, "audio", "lines", l["id"] + "_mouth.json")))["words"])
    words = [w for w in words if w[0]]
    gs = chunks(words)
    for k, g in enumerate(gs):
        g_end = l["film_time"] + (gs[k + 1][0][1] if k + 1 < len(gs) else g[-1][2] + 0.35)
        cut = min(e_ for e_ in SHOT_ENDS if e_ > l["film_time"] + g[0][1] + 1e-6)
        g_end = min(g_end, cut)                              # a caption never hangs over the cut into the next shot
        cues.append({"who": l["who"], "id": l["id"], "g": g, "t0": l["film_time"], "end": g_end})
cues.sort(key=lambda c: c["t0"] + c["g"][0][1])
for c0, c1 in zip(cues, cues[1:]):
    c0["end"] = min(c0["end"], c1["t0"] + c1["g"][0][1])
for c in cues:                                               # one event per word: the whole chunk, the current word lit and popped
    g, t0 = c["g"], c["t0"]
    for i, w in enumerate(g):
        st = t0 + w[1]
        en = t0 + g[i + 1][1] if i + 1 < len(g) else c["end"]
        if en - st < 0.04:
            continue
        txt = []
        for j, x in enumerate(g):
            word = x[0].upper()
            if j == i:
                txt.append(f"{{\\c{ass_col(COL[c['who']])}\\fscx100\\fscy100\\t(0,80,\\fscx112\\fscy112)\\t(80,160,\\fscx106\\fscy106)}}{word}{{\\c&H00FFFFFF&\\fscx100\\fscy100}}")
            else:
                txt.append(word)
        events.append((st, en, "S", " ".join(txt)))

# The gag: ChatGPT asked to do the subtitles; Claude starts "...Sur—" (L24) and before the word ends ChatGPT's caption is
# already up in a ridiculous rainbow font, misspelled. Claude's "No." (L25) snaps the captions back to normal.
l24, l25 = lines["L24"], lines["L25"]
g0 = l24["film_time"] + 0.04
g1 = l25["film_time"] + spoken(json.load(open(os.path.join(P, "audio", "lines", "L25_mouth.json")))["words"])[0][1]
RAIN = ["#FF3B3B", "#FF9F1C", "#FFE14D", "#4CE06A", "#38B6FF", "#8C5BFF", "#FF5BD1"]
parts, k = [], 0
for word in ("~EPIC~", "\\N", "SUBTITELS!!"):
    if word == "\\N":
        parts.append("\\N"); continue
    for ch in word:
        sz = [int(x * (1.0 if a.aspect == "v" else 0.8)) for x in (120, 96, 134, 104, 126, 92)][k % 6]
        parts.append(f"{{\\c{ass_col(RAIN[k % 7])}\\fs{sz}}}{ch}"); k += 1
    parts.append(" ")
events = [e for e in events if not (g0 <= e[0] < g1)]
events.append((g0, g1, "R", "{\\fad(0,0)\\t(0,120,\\fscx108\\fscy108)\\t(120,260,\\fscx100\\fscy100)}" + "".join(parts)))
for i, e in enumerate(events):                               # a normal caption never shows under the rainbow one
    if e[2] == "S" and e[0] < g0 < e[1]:
        events[i] = (e[0], g0, e[2], e[3])

ass = os.path.join(OUT, f"captions{HS}.ass")
STY = {"v": ("82", "90,90,560", "40,40,540"), "h": ("64", "200,200,96", "60,60,90")}[a.aspect]
os.makedirs(OUT, exist_ok=True)
with open(ass, "w") as f:
    f.write(f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\nScaledBorderAndShadow: yes\nWrapStyle: 0\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
            f"Style: S,Inter Black,{STY[0]},&H00FFFFFF,&H00FFFFFF,&H00101010,&H90000000,0,0,0,0,100,100,0,0,1,6,3,2,{STY[1]},1\n"
            f"Style: R,Unifont,110,&H00FFFFFF,&H00FFFFFF,&H00301050,&H90000000,0,0,0,0,100,100,2,0,1,7,4,2,{STY[2]},1\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    for st, en, sty, tx in sorted(events):
        f.write(f"Dialogue: 0,{ts(st)},{ts(en)},{sty},,0,0,0,,{tx}\n")
print("caption events", len(events), "gag", round(g0, 2), round(g1, 2))

# ---------------------------------------------------------------- 2D outro and card
if not a.skip_html:
    subprocess.run(["node", os.path.join(P, "screens", "render_outro.js"), str(N_OUT), str(N_CARD), a.aspect], check=True)


def sm(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def rgba(path):
    return Image.open(path).convert("RGBA")


# ---------------------------------------------------------------- picture
rd = subprocess.Popen(["ffmpeg", "-v", "error", "-i", a.src, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
n_write = a.frames or TOTAL
silent = os.path.join(OUT, f"post_video{HS}.mp4")
wr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                       "-vf", f"ass={ass}", "-c:v", "libx264", "-crf", "14", "-preset", "slow", "-pix_fmt", "yuv420p", silent], stdin=subprocess.PIPE)
n_patched = 0
film = []                                                    # keep the film's frames small for the card replay
FS = W * H * 3
last = None
cw, ch_ = CARD[2], CARD[3]
for i in range(n_write):
    if i < NF:
        buf = rd.stdout.read(FS)
        im = Image.frombuffer("RGB", (W, H), buf)
        pp = os.path.join(a.patch, f"{i:04d}.png") if a.patch else None
        if pp and os.path.exists(pp):
            im = Image.open(pp).convert("RGB")
            n_patched += 1
        last = im
        if len(film) < N_OUT:                                    # the card replays the film's opening; keep only that much
            thumb = im.resize((cw, int(H * cw / W)), Image.LANCZOS)
            film.append(thumb.crop((0, (thumb.height - ch_) // 2, cw, (thumb.height - ch_) // 2 + ch_)))
        out = im
    elif i < NF + N_OUT:
        k = i - NF
        ui = rgba(os.path.join(OUT, "outro" + HS, f"{k:04d}.png"))
        canvas = Image.new("RGB", (W, H), (26, 25, 24))
        if k < SHRINK:                                           # the last frame shrinks into the chat's video card
            s = sm(k / SHRINK)
            sc = 1 + (cw / W - 1) * s
            cx, cy = W / 2, H / 2 + (CARD[1] + ch_ / 2 - H / 2) * s
            im = last.resize((max(1, int(W * sc)), max(1, int(H * sc))), Image.LANCZOS)
            canvas.paste(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
            ui.putalpha(Image.eval(ui.getchannel("A"), lambda v, s=s: int(v * s)))
        else:                                                    # then it plays this film again, muted, inside the card
            canvas.paste(film[min(k - SHRINK, len(film) - 1)], (CARD[0], CARD[1]))
        canvas.paste(ui, (0, 0), ui)
        out = canvas
        if k == N_OUT - 1:
            last_outro = out
    else:
        k = i - NF - N_OUT
        cd = rgba(os.path.join(OUT, "card" + HS, f"{k:04d}.png"))
        base = Image.new("RGB", (W, H), (0, 0, 0)); base.paste(cd, (0, 0), cd)
        out = Image.blend(last_outro, base, sm((k + 1) / XF)) if k < XF else base
    wr.stdin.write(out.tobytes())
wr.stdin.close(); wr.wait(); rd.kill()
print("patched frames", n_patched)

# ---------------------------------------------------------------- sound
dur = n_write / FPS
ins, flt, vo, fx = [], [], [], []
for l in T["lines"]:
    ins += ["-i", os.path.join(P, "audio", "lines", l["id"] + ".mp3")]
    vo.append((len(ins) // 2 - 1, l["film_time"], 1.0))
sfx = list(T["sfx"]) + [{"film_frame": NF, "sfx": "whoosh", "gain": 0.45}, {"film_frame": NF + N_OUT, "sfx": "pop", "gain": 0.35}]
for s in sfx:
    ins += ["-i", os.path.join(P, "audio", "sfx", s["sfx"] + ".mp3")]
    fx.append((len(ins) // 2 - 1, s["film_frame"] / FPS, s["gain"]))
ins += ["-i", os.path.join(P, "audio", "music_v1.mp3")]
mi = len(ins) // 2 - 1
for tag, lst in (("v", vo), ("x", fx)):
    for j, (idx, t, g) in enumerate(lst):
        flt.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume={g},adelay={int(t * 1000)}:all=1[{tag}{j}]")
flt.append("".join(f"[v{j}]" for j in range(len(vo))) + f"amix=inputs={len(vo)}:normalize=0,apad=whole_dur={dur}[vo]")
flt.append("".join(f"[x{j}]" for j in range(len(fx))) + f"amix=inputs={len(fx)}:normalize=0,apad=whole_dur={dur}[fx]")
flt.append("[vo]asplit=2[vo1][vo2]")
mstart = 1.4
card_t = (NF + N_OUT) / FPS
flt.append(f"[{mi}:a]aresample=48000,aformat=channel_layouts=stereo,afade=t=in:d=0.6,adelay={int(mstart * 1000)}:all=1,"
           f"volume='0.30+0.25*between(t,{NF / FPS - 0.3},{dur})':eval=frame,afade=t=out:st={dur - 3.2}:d=3.0,apad=whole_dur={dur}[mu]")
flt.append("[mu][vo2]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350[mud]")
flt.append(f"[vo1][fx][mud]amix=inputs=3:normalize=0,atrim=0:{dur},loudnorm=I=-14:TP=-1.5:LRA=11[aout]")
mix = os.path.join(OUT, f"post_mix{HS}.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(flt), "-map", "[aout]", "-ar", "48000", mix], check=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", mix, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
                "-shortest", "-movflags", "+faststart", a.out], check=True)
print("wrote", a.out, f"{n_write} frames, {dur:.2f} s")
