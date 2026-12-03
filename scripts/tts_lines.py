#!/usr/bin/env python3
"""script.json -> one voice file per line (ElevenLabs, with timestamps) + per-frame mouth data.
Usage: scripts/tts_lines.py <project_dir> [--only L1,L2] [--model eleven_v4]
Auth comes from the environment's proxy; the header value is a placeholder.
"""
import argparse, base64, json, os, subprocess, sys, urllib.request
ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("--only", default=None); ap.add_argument("--model", default="eleven_v4")
a = ap.parse_args()
P = os.path.abspath(a.project); S = json.load(open(os.path.join(P, "script.json")))
out = os.path.join(P, "audio", "lines"); os.makedirs(out, exist_ok=True)
only = set(a.only.split(",")) if a.only else None
for l in S["lines"]:
    if only and l["id"] not in only:
        continue
    v = S["voices"][l["who"]]
    body = {"text": l["text"], "model_id": a.model, "voice_settings": v.get("settings", {"stability": 0.5, "similarity_boost": 0.8})}
    r = subprocess.run(["curl", "-sS", "-m", "120", "-X", "POST", f"https://api.elevenlabs.io/v1/text-to-speech/{v['voice_id']}/with-timestamps",
                        "-H", "xi-api-key: dummy", "-H", "Content-Type: application/json", "-d", json.dumps(body)], capture_output=True, check=True)
    d = json.loads(r.stdout)
    if "audio_base64" not in d:
        print("FAILED", l["id"], str(d)[:300]); sys.exit(1)
    mp3, js = os.path.join(out, l["id"] + ".mp3"), os.path.join(out, l["id"] + ".json")
    open(mp3, "wb").write(base64.b64decode(d["audio_base64"])); json.dump({"alignment": d["alignment"]}, open(js, "w"))
    subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "vo_envelope.py"), mp3, js, os.path.join(out, l["id"] + "_mouth.json")], check=True, capture_output=True)
    dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp3], capture_output=True, text=True).stdout.strip()
    print(l["id"], l["who"], dur, l["text"])
