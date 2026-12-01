# Lessons from the pelican-on-a-bicycle agent trace

Source: Hugging Face dataset `techfren/pelican-fable-trace`, mirrored (untracked) in `vendor/pelican-trace/`.
One Claude Code session, Blender 5.2.3 LTS headless + Cycles/OptiX on an RTX 5080, 4,782 lines of bpy, 444 frames.
Nothing from the dataset was executed for this write-up; it was read as data only.

Citation key: `T:1234` = line in `trace/transcript.md`; `think 20:44` = a `thinking` block at that UTC time in
`trace/main_session.jsonl` (the readable transcript omits the 92 thinking blocks, and they hold almost all the
"what I saw in the render" reasoning); file names refer to `source/`.

## 1. Original prompt and session shape

Prompt (T:8), verbatim creative part:

> Make a video of a 3D pelican riding a bicycle, as realistic as you can make it: believable anatomy and feathers, a real
> bicycle with working drivetrain motion, physically plausible riding animation, real-world lighting and camera. Take the
> time it needs. Deliver a finished video file.

The rest of the prompt is infrastructure (T:10-28): edit on a Mac, compute on a remote Windows PC, GPU shared three ways
via a turn file, "keep test renders small", "render to image sequences so an interrupted render resumes".

Timeline (UTC, from transcript timestamps; total 2 h 44 min, ~1.1M output tokens per README):

| Phase | Time | What happened |
|---|---|---|
| Plan | 20:01-20:07 | One long thinking block: species, bike size from leg length, wing pose, feather strategy, file split (think 20:07) |
| Probe + tooling | 20:07-20:12 | `probe.py` API probe, `go.ps1`/`go.sh` runner, `dims.py`, `common.py`, `smoke.py` (T:113-655) |
| Parallel build | 20:12-20:36 | Two forked subagents (bike, environment); main agent writes pelican + anim + scene + render |
| First assembled frame | 20:35-20:37 | no-env scene at 20:35, full scene at 20:36 (T:1318-1475) |
| Look-dev loop | 20:37-21:08 | ~15 rebuild/render/inspect rounds: sun, lenses, wing, feather shader, eye, face, focus (T:1479-2935) |
| Freeze + arm | 21:08-21:19 | `scene_final.blend`, `autostart.ps1` waits for GPU turn, `post.ps1` dry run (T:2935-3250) |
| Wait | 21:19-21:47 | CPU motion preview v2; cut-blur bug found and fixed at 21:43-21:45 (T:3587-3760) |
| Final render | 21:47-22:43 | 444 frames, 56 min; per-shot clips reviewed as each shot completes (T:3802-4150) |
| Encode + verify | 22:43-22:45 | ffmpeg 33 s, ffprobe, contact sheet, one full-res frame pulled (T:4153-4275) |

Subagents (both `subagent_type: "fork"`, launched after the shared library passed a smoke test):
- Bike fork, 21 min (T:4412-5278): wrote `bike.py` (1,025 lines) in one shot, then four fix rounds. Got a written
  contract (object names, rotation axes, `chain_pose(theta)` signature, exact positions from `dims.py`) and returned
  numeric proof: chain closes at 62.000000 pitches, link spacing error <= 0.023 mm, grips/saddle on target (T:5009-5021).
- Environment fork, 23 min (T:5280-6764): wrote `env.py` (1,046 lines) + asset fetch scripts. Overrode two things in its
  brief, with reasons, and reported them first: HDRI changed because the requested one had a 7.2 deg sun (seawall
  shadow covered the path), and sun azimuth changed so railing shadows miss the rider (T:6714-6718).
- Forks were told: do not edit `common.py`/`dims.py`/runner, do not spawn agents, report deviations (T:675, T:694).

## 2. Code architecture

File split (one flat folder, imported by name; line counts in brackets):
- `dims.py` [72]: single source of truth for dimensions and conventions (axes, origin, rotation signs).
- `common.py` [540]: `Geo` numpy mesh accumulator, primitives (`sweep`, `tube`, `revolve`, `box`), `pbr`, `setup_cycles`,
  `enable_gpu`, `camera`, `render_still`, `contact_sheet`, `render_views`, `linearize_actions`.
- `bike.py` [1025], `env.py` [1046], `pel_geom.py` + `pelican.py` [823 + 474]: builders, each `build_*(col) -> dict` of
  handles, each with its own `test_*.py`.
- `anim.py` [262]: `Ride` (closed-form state at time t), `PelicanSolver` (analytic pose), `animate()` bakes keys.
- `scene.py` [161]: `SHOTS`, `cam_spec()`, `build_cameras()`, `final_settings()`, `build()`; saves a `.blend`.
- `render.py` [81]: opens the `.blend`; `stills` mode or resumable `final` mode. `go.ps1` runner, `post.ps1` encode,
  `autostart.ps1` wait-then-render, `shots.ps1` per-shot clips.

Key decisions:
- Build is fully procedural and fast: bike 0.4 s, pelican 0.3 s, env 0.5 s, whole scene 3-5 s (T:1326-1335, T:2237).
  Rebuilding from scratch every iteration replaced any incremental scene editing. Meshes are written with
  `foreach_set` from numpy (`Geo.to_mesh`), never bmesh loops.
- Build and render are separate processes joined by a saved `.blend` (`scene.py` -> `render.py`). The final render
  reads a frozen copy (`scene_final.blend`) so later test builds cannot change it mid-run (think 21:08).
- Time parameterisation: everything is a pure function of time. `Ride.state(t)` returns crank angle, distance, lateral
  offset, heading, lean and steer; wheel angle is `s / R_WHEEL`, lean is `atan(V^2 * kappa / g)` (`anim.py` 81-110).
  `animate()` then inserts a key on every frame for every channel (447 fcurves, 186,942 keys, 1.3 s) because per-frame
  keys were judged the most reliable input for Cycles sub-frame motion blur (think 20:07; T:3717).
- No constraints, no IK solver, no parenting between bones: every bone is parentless and gets a rigid transform
  computed in numpy (`two_bone` in `pel_geom.py`, `PelicanSolver.solve`), converted with
  `rest_inv @ M @ rest` and keyed as location + quaternion with sign-continuity fixes (`anim.py` 250-260).
- Shots are one table plus one function:
  ```python
  SHOTS = [("s1_side", 1, 96), ("s2_drive", 97, 168), ("s3_front", 169, 264), ("s5_head", 265, 336), ("s4_pass", 337, 444)]
  def cam_spec(shot, t, tl, yb=0.0):  # -> pos, target, lens, fstop, focus point
  ```
  One camera object per shot, keyed per frame (position, quaternion from `to_track_quat('-Z','Y')`, focus distance),
  with small seeded shake, bound to timeline markers. All shots are cuts from one continuous ride, so one global time
  drives every camera (think 20:34). `render.py` still sets `sc.camera` explicitly per frame via `shot_of(f)`.
- Launch (`go.ps1`): sync all `.py`, then
  `blender -b --factory-startup --python-exit-code 1 --python-expr "import sys; sys.path.insert(0, r'<dir>')" --python X.py -- args > log 2>&1`,
  print only lines matching `^##|Traceback|Error|File "` (last 60), print the log tail on non-zero exit, upload listed
  previews. Every script logs through `log()` which prefixes `##`.
- Resume (`render.py` final mode): skip a frame if its PNG exists and is over 20 kB; render to `fNNNN.png.tmp.png`,
  then `os.replace` to the final name, so a killed process never leaves a half-written frame that looks done.
  `autostart.ps1` retries the whole render up to 4 times until the frame count reaches 444.

## 3. Verification loop

The agent could only look at stills (it says so in its report, T:3487, T:4385). What it did:

- Per-asset turntable sheets before assembly: `common.render_views(scene, [(name, loc, target, lens), ...], prefix)`
  renders 4 fixed views at 640x360 (bike, env) or 800x600 (pelican), 32-64 samples, Cycles, flat test sky + sun
  (`test_world`, `test_ground`), and tiles them 2x2 with `contact_sheet` (numpy, inside Blender). One image per
  round-trip. Brief to subagents: "at most 640x360 per view, <= 64 samples, a 4-view contact sheet ... under a minute".
- Assembled-scene stills: `render.py stills f=40_130_215_300 w=960 s=64 name=full1` renders one frame per shot through
  the real shot cameras with real final settings (scaled), then a sheet. Escalation over the session: 800 px/40 spp ->
  960/64 -> 1280/96 -> 1920/128-200 for the last checks (T:1372, T:1517, T:2229, T:2863, T:2944).
- Inspection camera relative to the subject: `rc=dx_dy_dz_tx_ty_tz_lens` with `mb=0 nodof`, e.g.
  `rc=1.7_m1.0_1.0_0.1_m0.05_0.68_85 w=1280` to look at a wing or the head with no blur (T:1603-1608, T:1762).
- Motion: a full-length low-res pass on CPU while look-dev continued (640x360, 20 then 16 samples, ~3.5 s/frame),
  then ffmpeg `select='not(mod(n\,3))',tile=4x2` sheets of 8 near-consecutive frames per shot (T:2456, T:3438-3451).
- Numeric checks instead of eyeballing where possible: chain pitch/closure error and part positions (`test_bike.py`);
  feather flutter displacement between frames 1 and 7 from the evaluated depsgraph (`test_flutter.py`, T:2319);
  sea animation as mean abs pixel difference between frames and driver validity after save/reopen (T:6612-6648);
  camera/head positions at sub-frames (`dbg_cut.py`); crank direction derived from the pedal formula when the sheet
  was too small to read (think 21:04).
- During the final: first frame pulled and viewed at 13 s in, then a 720p clip + 8-tile sheet per shot as soon as its
  last frame existed (`shots.ps1`); after encode, `ffprobe -count_frames` (444 frames, 1920x1080, 24 fps), a 6-frame
  sheet cut from the mp4, and one full-res frame to settle a doubt the downscaled tile raised (T:4204-4275).
- Only Cycles was used: no EEVEE/workbench previews, no wireframe or pass (normal/depth/ID) debug views.

Checks that caught real problems:

| Check | Problem found | Ref |
|---|---|---|
| First pelican sheet | Whole neck rendered as bare skin: mask test also passed on the neck because the bill points down | think 20:29, T:961-967 |
| Head sheet | Dark open ring where bill meets head (open tube end visible) | think 20:31, T:1065-1068 |
| Legs sheet | Open tube ends at ankle/knee showing hollow interior; covert feathers buried under the wing membrane | think 20:34, T:1182-1183 |
| Env sheet | 7 deg sun: seawall shadow over the path, rail shadows across the rider | T:5687, T:6714 |
| Two identical inspection renders | Marker-bound cameras were overriding the inspection camera | think 20:44, T:1959 |
| 1280 px close-ups, no blur | Feathers read as paper cut-outs; fray invisible because barbs were ~1 px; wrists floating 3 cm above grips | think 20:45 |
| 1080p frame | Black speckle at thigh (open tube), bulging eyes, neck-feather "bib" ring | think 20:47 |
| Head close-up still | Eye out of focus: DOF +-3 cm vs 4.5 cm lateral weave | think 20:54, T:2416-2434 |
| Motion sheets | Rider too rigid; head cropped in pass-by shot | think 21:06, T:2848-2860 |
| Motion sheet v2, first tile of a shot | First frame after a cut smeared (see section 4) | think 21:43, T:3587-3727 |
| Flutter displacement test | Flutter mean 0.17 mm: effectively invisible, amplitude raised | T:2319, think 20:49 |

## 4. Blender API and tooling pitfalls (symptom -> fix)

Blender 5.x / background-mode specific:
- `ModuleNotFoundError: No module named 'common'` with `blender -b --python smoke.py`: the script folder is not on
  `sys.path`. Fix: `--python-expr "import sys; sys.path.insert(0, ...)"` before `--python` (T:528-565).
- Exceptions exit 0 by default. Fix: `--python-exit-code 1` (in `go.ps1` from the first version).
- `AttributeError: 'module' object has no attribute 'CyclesRenderSettings'` on `bpy.types.CyclesRenderSettings`
  under `--factory-startup` in the probe, and `RenderSettings.engine` enum listed only `['BLENDER_EEVEE']`,
  `compute_device_type` enum items were `[]` (T:151-164). Cycles enums are dynamic. Fix: do not enumerate; assign in
  try/except and fall through:
  ```python
  for dn in (('OPTIX',) if kind == 'OPTIX' else ()) + ('OPENIMAGEDENOISE',):
      try: c.denoiser = dn; break
      except TypeError as e: log("denoiser", dn, e)
  ```
  (first attempt `ids[0]` raised `IndexError: list index out of range`, T:577-590).
- Device selection: `prefs.compute_device_type = 'OPTIX'; prefs.get_devices()` then `d.use = (d.type == kind)`.
  The first version used `d.type != 'CPU'`, which also enabled the CUDA entry and the Intel iGPU (`ONEAPI`) (T:575, T:615-628).
- `'CyclesRenderSettings' object has no attribute 'motion_blur_position'` (T:1334). The agent believed it had moved to
  `scene.render.motion_blur_position` in 5.x (think 20:35) but simply deleted the line; the new location is not
  verified in the trace.
- Geometry Nodes modifier input: `bpy_struct[key] = val: id properties not supported for this type` when doing
  `mod[identifier] = value` (T:994). Fix: no group input; bake the value into the node group, one group per amplitude
  (`flutter_group(amp_scale)` in `pelican.py`).
- Layered actions: fcurves are at `action.layers[].strips[].channelbags[].fcurves`; `linearize_actions()` in
  `common.py` walks that with a fallback to `action.fcurves`. `ACTION_ATTRS` in the probe shows `layers`,
  `is_action_layered`, `fcurve_ensure_for_datablock` (T:167).
- Keys inserted with `keyframe_insert` default to Bezier. With keys only from `fa-1` to `fb+1` per shot, the first and
  last segments ease, so the camera drifted ~8 mm against the subject inside the shutter of the first frame after each
  cut and that frame rendered smeared. Diagnosed by printing world matrices at sub-frames 264.75/265/265.25
  (`dbg_cut.py`, T:3649-3656). Fix: key 3 frames past each end and set every keyframe `interpolation = 'LINEAR'`.
- Timeline-marker camera binding overrides `scene.camera` on frame change. Fix for ad-hoc cameras:
  `sc.timeline_markers.clear()` before assigning (`render.py` line 45).
- Drivers: simple expressions on `frame` (`"frame*0.02083"`) evaluate without autoexec and survive save/reopen
  (`env.frame_driver`; verified `is_valid` and `is_simple_expression`, T:6647).
- Worked as expected headless: Boolean modifier baked via `bpy.data.meshes.new_from_object(ob.evaluated_get(dg))`
  (`bike.boolean_cut`); numpy 2.3.4 bundled, no scipy; `HIPEW initialization failed` on every Cycles start is noise.
- Mix-node sockets share names across data types: select by name and type (`i.name == "A" and i.type == 'RGBA'`).

Shell/remote (Windows PowerShell; less relevant on Linux):
- `f=40,130,215,300` is split into an array (only frame 40 rendered) -> use `_` separators and `m` for minus (T:1352-1372).
- A `param()` runner binds the first loose argument to the next positional parameter, so a test once ran on the busy
  GPU without the lock -> name every parameter (T:4571, T:5264).
- One log file name per script: a second concurrent run printed nothing -> add time + PID to the log name (T:1698).
- A preview started before its output-folder edit had applied wrote into the final `frames/` directory, which would
  have defeated the resume check; caught from the log, killed, folder deleted (think 20:42, T:1870-1880).

OptiX: no kernel-compile delay, VRAM limit or OptiX-only failure appears in the trace (~4.0 GB VRAM in use during the
final, T:3820). The only OptiX-related change was dropping the OptiX denoiser for OIDN in the final (section 6).

## 5. Visual-quality problems and fixes

Lighting
- Requested HDRI had a 7.2 deg sun: long shadows from a 0.32 m wall darkened the whole path. Fix: analyse candidates
  numerically first (`env.analyze_hdri`: sun elevation, sun irradiance, clamp level; `hdri_probe.py` T:5893-5897) and
  pick a 19 deg sun. A clear-sky HDRI at 18 deg was rejected after rendering: near-black navy sky at correct exposure.
- HDRI sun replaced by a lamp: world colour clamped with `MINIMUM` at the 99.5th percentile, removed energy re-added
  as a Sun light with the measured RGB and a 0.9 deg disc -> crisp, low-noise shadows (`env.build_world`).
- Exposure is computed, not guessed: sun-facing 18% grey lands on middle grey
  (`exposure = -log2(e_perp / pi)`), view transform AgX, look `AgX - Medium High Contrast`. A +0.25 stop tweak blew
  out the sky and was reverted; `AgX - Punchy` was tested on one frame and rejected as darker (T:3394, think 21:18).
- First assembled frames were backlit and dull with the sun over the sea (az 40). Sun moved to az -15 (behind and
  beside the camera) for warm front/side light (think 20:37, T:1488).

Materials / feathers
- Feathers are mesh cards (about 700k quads per the agent's note, T:4358) with per-vertex attributes (`fcol`, `fprm`,
  `fprm2`, `flex`, `bn`) driving one shader. Hard-edged cards looked like paper/reptile scales. Fix: solid core, edge
  broken into coarse barb groups with alpha, plus shading normal blended toward the stored body normal so cards
  shade as plumage (`mat_feather`, T:2041-2084). Neck switched to many small strand-like cards (`core=0.12`).
- Fray detail finer than a pixel disappears; use fewer, coarser splits (think 20:45). Alpha cards need transparent
  bounces: `transparent_max_bounces` 24 -> 48 (T:2226).
- Any open tube end shows as black speckle through feather gaps: cap it (knee, ankle, bill base).
- Face skin went smooth orange plastic -> over-mottled -> paler, cell contrast 0.14, bump 0.35 (T:2563, T:2659).
  Eye sunk 3 mm and given a UV-radius pupil/iris shader (`mat_eye`).
- Not fixed, disclosed in the final report: messy half-open wings up close, blocky comb pattern on breast/shoulder
  feathers (T:4387-4388).

Rigging / motion
- Riding pose is the rest pose, so geometry is built already seated; only small deltas are animated. The hardest
  design call was the wings (think 20:20): a folded wing cannot reach a handlebar, so half-open, wrists on grips.
- Crank speed ripple was +-10% (`0.05*sin(2a)`), reduced to `0.012` after checking against real pedalling (think 20:54).
- Rider read as rigid in motion sheets: torso roll/sway/bob amplitudes raised about 1.5x (T:2848-2853). Head is
  stabilised against lean (bird-like), neck blends torso and head transforms with a smoothstep.

Camera
- Side tracking shot: 70 mm at 5.4 m -> 105 mm at 7.2 m to compress and blur the railing (T:1489-1493).
  Drivetrain close-up: 85 mm f/5.6 too tight and soft -> 58 mm f/8. Pass-by cropped the head -> 35 mm, further back.
- Focus and aim must follow the subject's actual simulated position, not the nominal path: `_shift(spec, yb)` adds
  the ride's lateral offset to target and focus point; head shot stopped down f/4 -> f/5.6.
- Still soft in the delivered film: bill tip leaves the focal plane when the head turns toward camera (T:4389).

## 6. Render settings and measured timings

`common.setup_cycles` (asset previews): OptiX device, adaptive threshold 0.02, OptiX denoiser (else OIDN), no motion
blur, CPU fallback pinned to 12 threads.

`scene.final_settings` (final, also used scaled-down by `render.py stills`):
```python
c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_use_gpu = True; c.denoising_prefilter = 'ACCURATE'
c.adaptive_threshold = 0.015; c.max_bounces = 8; c.diffuse_bounces = 3; c.glossy_bounces = 4
c.transmission_bounces = 6; c.transparent_max_bounces = 48; c.sample_clamp_indirect = 8.0
c.caustics_reflective = c.caustics_refractive = False
scene.render.motion_blur_shutter = 0.5   # motion blur on, DOF on, 24 fps
```
Final: 1920x1080, 200 samples max, 16-bit RGB PNG (compression 15), `use_persistent_data = True`, one Blender process.
The stated reason for OIDN over OptiX is "holds fine feather detail better" (code comment); the trace contains no
A/B render of the two denoisers, so treat that as the agent's prior, not a measurement.

| What | Device | Time |
|---|---|---|
| 2 views 640x360, 32 spp, toy scene | GPU | 1.3 s total incl. startup (T:636) |
| 4 views 640x360: bike 40 spp on CPU / env 64 spp on GPU | - | ~6 s / 3-4 s total (T:5027, T:6744) |
| Full scene 960x540, 64 spp, MB+DOF | GPU | 1.5-2.7 s/frame (T:1455, T:1527) |
| Same at 48 spp | CPU 12 threads | 13 s/frame (T:1654) |
| 1280x720, 96 spp | GPU / CPU | 2.2-5.5 s / 39-74 s (T:2240, T:2381, T:2903) |
| 1920x1080, 160 spp, OptiX denoise | GPU | 6.1 s (T:2180) |
| 1920x1080, 200 spp, final settings | CPU | 138-205 s (T:2956) |
| Final, 444 frames | GPU | 6.5-9.8 s/frame, 56 min total, avg ~7.6 s (T:3824, T:3988, T:4279) |
| Motion preview 640x360, 16-20 spp, 360-444 frames | CPU | ~23 min each |

The estimate sent before the final (85-100 min) was almost 2x too high because final settings had only been timed on
CPU (T:3485); the measured-first-frames update corrected it to ~50 min.

## 7. Post

All in ffmpeg (`post.ps1`), nothing in Blender's compositor:
- Master: `-framerate 24 -i frames/f%04d.png`, filter
  `vignette=angle=PI/7:eval=init,noise=alls=5:allf=t+u,fade in 0.35 s,fade out 0.5 s,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p`,
  `libx264 -preset slow -crf 14`, all four bt709 colour tags, `+faststart`. Result 108 MB for 18.5 s (grain + CRF 14).
- 720p preview: lanczos scale, 4 Mbit/s.
- The grade is the render-time view transform (AgX + look + computed exposure); post adds only vignette, grain,
  fades. Vignette went `PI/5.5` -> `PI/7` after viewing one extracted frame (T:3230).
- Audio: a second file with a synthesised bed (pink-noise surf with slow volume LFO, brown-noise wind, low-passed
  white-noise tyre hum, `amix`, AAC 160k). Level checked only with `volumedetect` (mean -36 dB, then gain raised).
  The agent could not listen to it, so the silent file was the primary deliverable (think 21:16, T:4390).
- `post.ps1` was dry-run end to end on the low-res preview frames before the real render finished (T:3160).

## 8. Copy this

1. Runner (`go.ps1`): `-b --factory-startup --python-exit-code 1`, sys.path via `--python-expr`, log to a unique file,
   print only `##` lines + tracebacks, tail on failure, wall time. All scripts print through `common.log`.
2. `probe.py` then `smoke.py` before real work: print enums, action attributes, Principled socket names.
3. `dims.py` as the only home of dimensions/conventions; builders return dicts of handles (`build_bike(col)`).
4. `common.Geo` + `foreach_set`; rebuild the whole scene from code in seconds instead of editing a scene.
5. `common.render_views` + `contact_sheet`: fixed 4-view sheet per asset, one image per look.
6. `render.py stills` flags (`f= w= s= mb=0 nodof name=`) and the `rc=` subject-relative inspection camera.
7. `render.py final`: tmp file + `os.replace` + size-check resume; frozen `scene_final.blend`; `autostart.ps1` retries.
8. `scene.SHOTS` + `cam_spec()` + per-frame camera keys + `shot_of(frame)`; focus keyed from the simulated subject
   position (`_shift`); `common.linearize_actions()` after keying, keys 3 frames beyond every shot boundary.
9. `env.analyze_hdri` + `build_world`: measure the sun, clamp the HDRI, equal-energy Sun lamp, grey-card exposure.
10. Numeric self-tests beside visual ones (`test_bike.py` chain errors, `test_flutter.py`, `dbg_cut.py`).
11. Full-length low-res motion pass + ffmpeg `tile` sheets during look-dev; `shots.ps1` clips during the final.
12. Subagent briefs as contracts (frame, object names, rotation semantics, signatures, test views, resolution caps,
    "do not edit shared files", "report deviations"); fork only after the shared library passes a smoke test.
13. A final report that separates verified from unverified and lists known defects (T:4385-4390).

## 9. Avoid this

1. Enumerating or hardcoding Cycles enums in background mode; `d.use = d.type != 'CPU'` for devices.
2. Default Bezier keys with motion blur across cuts; keys that stop exactly at shot ends.
3. Setting `scene.camera` while timeline markers bind cameras.
4. Shared log/output paths between concurrent runs; previews writing into the final frames folder.
5. Estimating final time from CPU or lower-sample frames (estimate was ~2x off); time real final frames on the target.
6. Choosing an HDRI from a thumbnail (cost the env fork ~10 min before the 7 deg sun was understood).
7. Sub-pixel procedural detail (1 px barbs) and open-ended tubes under alpha-cut cards.
8. Long look-dev on flat test lighting: wing/feather problems only showed under the real HDRI at 1280 px close-ups;
   most of the 30-minute polish loop went there and it still shipped with visible defects.
9. Judging focus from downscaled contact-sheet tiles; pull the frame at full resolution.
10. Shipping audio nobody auditioned as the main deliverable.
11. Copying the source verbatim into this repo: it sets `mat.use_nodes = True` / `w.use_nodes = True` (deprecated in
    5.2 per our CLAUDE.md), uses `bpy.ops.object.mode_set` for the armature, and has no `media_type` handling.

## 10. Not shown in the trace

Any viewing of moving video or human review; EEVEE, viewport renders, compositor nodes, render passes/EXR; a denoiser
A/B, temporal-flicker check or VRAM profiling; multi-process frame distribution (the final was one sequential Blender
process); Linux/macOS behaviour (every run was Windows + PowerShell); the 5.2 location of `motion_blur_position`.
