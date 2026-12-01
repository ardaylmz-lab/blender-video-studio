# Notes — decisions, measurements, Arda's feedback

## Status
- 2026-12-01: Phase 0 done except items under "Open". Phase 1 not started (waiting on Arda's answers to HANDOFF section 16).

## Phase 0 — environment (2026-12-01)
Machine: Claude Code cloud container. Ubuntu 24.04 x86_64, Intel Xeon 2.1 GHz 4 vCPU, 15 GB RAM, **no GPU**, 61 GB free disk. Ephemeral.
Tools: Blender **5.2.5 LTS** (installed from download.blender.org, sha256 verified; brief said 5.2.4, 5.2.5 is the newest 5.2.x), ffmpeg 6.1.1, Node 22.23.5, Python 3.13, git 2.43.

Hello scene (`projects/_hello/hello.py`, beveled box + metal sphere, 2 area lights, DOF, AgX), `./scripts/hello.sh`:

| Engine | Resolution | Samples | Render s | Wall s (incl. startup) |
|---|---|---|---|---|
| Cycles CPU, adaptive 0.02 + OIDN | 640x360 | 16 | 3.0 | 3.6 |
| Cycles CPU | 640x360 | 64 | 7.6–8.0 | 9.9 |
| Cycles CPU | 1920x1080 | 128 | 81.9 | 82.5 |
| Cycles CPU | 1080x1920 | 128 | 70.7 | 71.2 |
| EEVEE (Mesa llvmpipe, software) | 640x360 | 64 | 13.8–24.3 | 25.0 |
| EEVEE (software) | 640x360 | 8 | 3.6 | 4.3 |
| Workbench (software) | 640x360 | — | 0.4–0.65 | 1.3 |

Findings (looked at all three images):
- Cycles: clean, correct contact shadows, DOF, metal reflects the scene.
- EEVEE works headless only after installing Mesa EGL (software rasteriser; prints harmless `EGL_BAD_MATCH`). It is slower than Cycles here,
  shadows are noisy, and the metal sphere renders near-black (no ray-traced reflections). **Decision: on this machine previews are low-sample Cycles, not EEVEE.**
  The brief's preview tier (EEVEE) only applies on a machine with a real GPU.
- Workbench is fine for form checks.
- A 1080p final at ~75 s/frame means 24 fps × 10 s ≈ 5 h here for a trivial scene. Finals need a GPU box.

Installed / fetched:
- `vendor/blender-skills` @ e21818b (28 skills now, not 22). Kept as reference clone; its installer was not run (blocked by the session's permission policy). Arda can install it as a plugin himself: `/plugin marketplace add EL4CTEO/blender-skills`.
- HyperFrames CLI 0.10.6 as a pinned devDependency (Apache-2.0). Its skills (`npx skills add heygen-com/hyperframes`) not installed yet. Render not yet tested.
- Pelican trace digest: `docs/pelican-trace-lessons.md` (read before writing `studio/runner.py`; reference only, its code uses deprecated `use_nodes` and `bpy.ops`).

## Reference re-analysis (2026-12-01)
Both files received, frames re-extracted and compared with HANDOFF 2.6: `docs/reference-analysis.md`. 2.6 holds; additions: film cuts sit on a ~150 bpm half-beat grid, screens are shot with shallow DOF (not uniformly sharp), the reel's animation is 16:9 (only the phone recording is 9:16), environments are the real cost.

## Open
- No git remote yet: this container is ephemeral, the repo needs a GitHub home.

## Arda — liked / rejected
(nothing yet)
