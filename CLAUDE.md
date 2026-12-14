# Blender Video Studio

Turns a plain-language brief into a finished 3D animated video rendered entirely from code (Blender 5.2 LTS, headless).
Owner: Arda (Valid). Full seed brief: `docs/HANDOFF.md`. Decisions and Arda's likes/rejections: `notes.md` (keep it current).
**New session: read `docs/PLAYBOOK.md` first** (how a film is made end to end, quality gates, GPU boxes, brand rules).

## Hard constraints
- No AI video generation of any kind (no diffusion video, video-to-video, image-to-video). Every pixel comes from a renderer driven by code. Do not propose it.
- The human never operates the 3D app. All scene work is scripted.
- Paid steps (cloud GPU, paid API): Arda gave standing approval on 2026-12-02 ("don't ask me for approval for anything, I approve everything, continue").
  Do not stop to ask. Still: keep each spend proportionate, cap box time in the job script, stop boxes the moment work is done, and report what was spent afterwards.
- AI audio (ElevenLabs) is approved. AI-generated meshes stay off unless Arda asks.
- Talk to Arda in Turkish. Code, file names, skills, docs stay English.

## Quality bar
"A professional motion designer would not be embarrassed by this", not "good for AI". Target look: `docs/HANDOFF.md` section 2.6
(simple hero geometry, rich textured world, one motivated warm key with patterned shadows, shallow DOF at subject height,
eased constant camera motion, cuts on a beat grid, readable animated UI screens, restrained type).

## Motion rule (Arda, 2026-12-01 — applies to every video)
Videos must always feel alive and continuous. No long static scenes.
- No locked-off shots: the camera is always travelling (push, track, orbit, crane, rack focus counts only alongside a move).
- Something in the subject or set moves in every shot, from its first frame to its last.
- Default shot length 1.5–2.5 s. A hold above 3 s needs a story reason written in the shot list, and still has camera drift.
- Continuity: cut on action, carry screen direction and speed across the cut, let one moving element hand off to the next shot.
- Never the same framing twice in a row; alternate wide, close, insert.
- Motion audit (review gate): per shot, measure camera travel and screen-space motion; a shot below threshold fails.

## Valid videos
Before writing any Valid video, read `docs/valid-video-logic.md`: the argument Valid makes and how it is told (diagnose, never sell; deadpan; logo says the rest). It is reasoning to apply, not a format to repeat.

## Smooth motion and framing (Arda, 2026-12-13/14)
- Nothing may look like a glitch: no snaps, no characters flicking between two looks, nothing passing through anything.
  `film.py --check` must print `CHECKS OK` for every aspect ratio before a GPU render.
- Frame each aspect ratio for itself (9:16 and 16:9 are both delivered); never crop one from the other. Leave air around characters.
- Captions show spoken words only, never voice directions. Arda's name never appears on screen.

## Brand marks (Arda, 2026-12-02: "a logo must never look like this")
- A logo is never upscaled, never cut out of a small raster, never shown soft. Use vector, or a raster at least 2x its on-screen size.
- If no adequate source is in the project, fetch the official asset (Valid: `https://valid.co/valid-logo-cream.png`, 1180 px, kept in `brand/`) or stop and say so. Do not ship a placeholder.
- The logo and its tagline are one lockup: same edge quality, aligned, sharing one background.

## Openings (Arda, 2026-12-03)
"The start does not always have to be a push-in from far away toward the desk; make a more impressive opening."
- Never default to the wide establishing push. The first frame must already be the hook: a readable claim, the conflict, or the strangest image of the film.
- Vary the opening per video (cold open inside a screen, macro detail, mid-action, match cut from the logo...). Do not reuse the previous film's opening move.
- Establish the location later, in passing, once the viewer cares.

## How to work
- Phases in order (`docs/HANDOFF.md` section 14). Never start a phase while an earlier gate fails. Current phase: see `notes.md`.
- A script that ran proves nothing about the picture. Look at every render (Read the PNG) before claiming anything about it.
  Inspect critical regions at 1:1; a single still cannot pass an animation.
- Fix the largest visible problem first. A failed gate stops everything downstream.
- Quality comes from the tested `studio/` library plus the review loop, not from fresh bpy each time.
  Every `studio/` function gets a headless test in `tests/` that renders a tiny frame and asserts something measurable.
- `timeline.json` is the single source of truth for time; every animated value is a function of frame.
- Film scripts are rendered by several Blender processes at once: never use `hash()` or unseeded randomness for per-object phases (it differs per process and makes every frame jump). Use fixed tables or `random.Random(seed)`.
- Never show Arda the `tiny` preset (480x270, 24 spp): it is for my own motion checks only. Per-frame denoising at that sample count makes the
  blurred background boil from frame to frame. A clip sent for review is at least 960x540 and 96+ spp; say what quality it is.
- Finals: render image sequences, encode with ffmpeg. Time one test frame per shot and state the expected time/cost before starting.

## Running Blender
```
./scripts/setup_env.sh                     # fresh machine: pinned Blender 5.2.5, GL libs, node deps
./scripts/hello.sh                         # smoke test, all engines, prints timings
blender --background --factory-startup --python <scene.py> -- <args>
```
Arguments execute in order. Pinned build: **Blender 5.2.5 LTS** (sha256 in `scripts/setup_env.sh`).

## Blender 5.2 rules
- Engines: `BLENDER_EEVEE`, `BLENDER_WORKBENCH`, `CYCLES`. No `BLENDER_EEVEE_NEXT`.
- Removed: `SceneEEVEE.use_bloom`, `Mesh.use_auto_smooth`, `RenderSettings.tile_x/y`, pre-AgX looks. Looks are strings like `'AgX - High Contrast'`.
- `Material.use_nodes` / `World.use_nodes` are deprecated (removal in 6.0): new materials already have a node tree; do not set them.
- Stills: `image_settings.media_type = "IMAGE"` before `file_format`.
- Use the data API (`bpy.data`, `bmesh`, property writes). Most `bpy.ops` need UI context and fail in background.
- Never guess an API name: query RNA / `dir()` in a throwaway headless run first.
- View transform AgX. Workbench ignores lights: form check only.
- Naming by role: `HERO_`, `ENV_`, `PRP_`, `CAM_`, `LGT_`, `RIG_`. Real scale in metres. Bevel every camera-visible hard edge.

## This machine (cloud container, measured 2026-12-01; details in notes.md)
- 4 vCPU Xeon, 15 GB RAM, no GPU. Ephemeral: only what is committed and pushed survives.
- Cycles CPU is the preview engine here (640x360, 16 spp ≈ 3 s). EEVEE runs on software GL and is slower and uglier than Cycles: do not use it for lookdev here.
- 1080p Cycles finals ≈ 70–80+ s/frame on a trivial scene: anything beyond stills and very short tests goes to a GPU box (cost gate).

## External pieces
- `vendor/blender-skills` (EL4CTEO, MIT, pinned commit): reference reading for rendering, lighting-lookdev, animation, asset-QA. Not auto-installed.
- HyperFrames CLI (`npx hyperframes`, pinned in package.json): 2D titles, captions, UI screens, end cards. Never Remotion.
- Assets: procedural first, then Poly Haven / ambientCG (CC0), cached, with a licence log per project.
