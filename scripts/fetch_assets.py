#!/usr/bin/env python3
"""Fetch CC0 assets from Poly Haven into assets_cache/ and append to the licence log.
Usage: scripts/fetch_assets.py texture:american_walnut_veneer:2k hdri:lebombo:1k ...
Runs outside Blender (system curl handles the proxy/CA). Blender only ever reads the cached files.
"""
import json, os, subprocess, sys, datetime
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "assets_cache")
LOG = os.path.join(ROOT, "assets_licences.jsonl")
MAPS = {"Diffuse": "diff", "nor_gl": "nor_gl", "Rough": "rough", "arm": "arm"}

def curl(url, out=None):
    cmd = ["curl", "-sSfL", "--retry", "3", "-m", "300", url] + (["-o", out] if out else [])
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode: sys.exit(f"download failed {url}: {r.stderr.decode()}")
    return r.stdout

def logged():
    if not os.path.exists(LOG): return set()
    return {json.loads(l)["key"] for l in open(LOG)}

def main():
    seen = logged()
    for spec in sys.argv[1:]:
        kind, aid, res = spec.split(":")
        files = json.loads(curl(f"https://api.polyhaven.com/files/{aid}"))
        d = os.path.join(CACHE, kind, aid); os.makedirs(d, exist_ok=True)
        if kind == "texture":
            for m, short in MAPS.items():
                if m not in files: continue
                url = files[m][res]["jpg"]["url"]; out = os.path.join(d, f"{short}_{res}.jpg")
                if not os.path.exists(out): curl(url, out)
        elif kind == "hdri":
            url = files["hdri"][res]["hdr"]["url"]; out = os.path.join(d, f"{aid}_{res}.hdr")
            if not os.path.exists(out): curl(url, out)
        else: sys.exit(f"unknown kind {kind}")
        key = f"{kind}:{aid}"
        if key not in seen:
            with open(LOG, "a") as f:
                f.write(json.dumps({"key": key, "source": f"https://polyhaven.com/a/{aid}", "licence": "CC0-1.0",
                                    "fetched": datetime.date.today().isoformat()}) + "\n")
        print("ok", spec, sorted(os.listdir(d)))
main()
