# Blender Video Studio — Handoff Brief for Claude Code

Owner: Arda (AI Creative Technologist, Valid)
Written: 2026-12-01
Status: research complete, nothing built yet. You (Claude Code) are picking this up from here.

---

## 0. How to use this file

1. Read the whole file before touching anything.
2. Run Phase 0 (section 14) to learn the machine you are on.
3. Ask Arda the open questions in section 16 in one batch, then start Phase 1.
4. Put the durable parts of this brief into the repo's `CLAUDE.md` and skills as you build. This file is the seed, not the final home.

Things marked **[verified]** come from sources listed in section 17. Things marked **[design]** are recommendations from the research and should be tested, not trusted.

---

## 1. Goal

Build a tool that turns a plain-language description of a video ("explain the logic, get the video") into a finished, high-quality **3D animated video rendered entirely from code**. Arda describes the idea; the agent writes the scene, animates it, checks its own renders, renders the final, grades it, adds titles and sound, and hands back an MP4.

Outputs are for two uses: client work at Valid and Valid's own marketing. So the quality bar is "a motion designer would not be embarrassed by this", not "impressive for an AI".

### Hard constraints

- **No AI video generation.** No diffusion video models, no video-to-video restyle, no image-to-video. Every pixel of picture comes from a renderer driven by code. Do not propose adding it.
- The human does not operate the 3D app. All scene work is scripted.
- Paid steps (cloud GPUs, any paid API) need an explicit yes with a price shown first.

### Optional, off by default (ask before using)

- AI-generated audio (music / SFX). The reference films use it, but it is a separate decision from picture.
- AI-generated 3D meshes (image-to-3D). Default is procedural modelling plus CC0 libraries.

---

## 2. What the references actually are

Arda sent three links (two X posts by Riley Brown, one Instagram reel) and then uploaded two video files, which were analysed frame by frame with ffmpeg contact sheets. **Section 2.6 is the frame analysis and is the most important part of this section: it defines the target look.** Ask Arda to drop both files into `references/` so you can re-extract frames yourself.

### 2.1 "The Edge" — 59-second Blender short from one prompt [verified]

- One prompt, live on stream, Claude Fable 5.2. Claude wrote Python that built the whole room in Blender: desk, laptop, lamp, a small character.
- The laptop screen is a **real web page Claude built**, played back on the screen mesh inside the 3D scene. Typed text, key presses and click sounds are in sync.
- Claude animated everything: 13 camera shots, each key press, the character, and a sun cycle from golden hour to night to sunrise.
- Final render: 4K on 10 rented GPUs (RunPod), 52 minutes, $5.75 of GPU time.
- Then grading, titles, and music + SFX from ElevenLabs.
- The exact prompt was never published.

A later film by the same author: 3,242 frames, 4K, Cycles. Estimated ~30 hours on his MacBook Pro; done in 54 minutes on rented Higgsfield GPUs. Each revision would have cost four days locally, so cloud rendering is what made iteration possible.

### 2.2 The talking-head edit skill (Oct 2026) [verified]

He recorded a talking-head video, uploaded it, and a skill cut the mistakes, added music and SFX, and staged the whole edit "rotating around a single scene in Blender". His own assessment: about 3% as good as it could be. This is a second product mode: **real footage placed inside a 3D scene** (footage on a screen or plane, camera moving around it).

### 2.3 v2 — "GitHub for agentic video editing" (Nov 27, 2026) [verified]

- Free, MIT, CLI at `github.com/agentnativeinc/v2`, hosted viewer at v2.video. macOS and Linux; needs git and ffmpeg.
- Not an editor. It stores every version of a video project with the prompt that produced it, the model, and a change list. Code and text go through git; footage, music and renders go into v2's own store.
- Commands: `v2 init` (also teaches the agent to save a version after each edit), `v2 log`, `v2 diff` (browser view to compare versions and leave **timed comments** for the agent), `v2 restore N`, `v2 push`.
- Works alongside HyperFrames, Remotion and others.

Why it matters here: the feedback loop. Arda watches a version, leaves timestamped notes, the agent fixes exactly those. Adopt it in Phase 4 (verify the disk cost first; one review measured double disk use on ext4).

### 2.4 Other public evidence worth copying [verified]

- **Pelican on a bicycle (@techfren):** one paragraph prompt ending "Take the time it needs". Blender 5.2 driven headlessly from Claude Code, about 4,800 lines of Python, 21-bone rig, Cycles OptiX, 444 frames in 56 minutes on an RTX 5080. Session about 2 h 45 min, ~1.1M output tokens, 406 turns, two subagents. HDRI and ground textures from Poly Haven (CC0). The agent had to report its first test render time before the long render. Full trace is public on Hugging Face (`techfren/pelican-fable-trace`) — **read `trace/transcript.md` and `source/` before writing our runner**; it is the best available record of what works.
- **Locomotive-to-robot anime short (@0kncn):** the model writes a Python **"story clock" with one state per frame**. Cuts land on a beat grid (144 bpm, cuts on multiples of 5 frames). Per-frame scripted checks catch interpenetration, wheel slip, sliding feet and camera clipping.
- **Higgsfield's rigged-hand brief:** animation in two passes (key-pose blocking, then curve polish). Six local check frames reviewed before any cloud render. A cost gate: list GPUs and prices, confirm nothing is running, quote expected and maximum, start only after approval.

### 2.5 Prompting lessons that held across these projects [verified]

- Define done and allow time: name the deliverable and the quality bar, permit long work.
- Numbers, not adjectives: lengths, frame counts, tempo, triangle budgets.
- Every frame is a function of time, so any frame can be rendered on demand.
- Build in self-checks on preview renders before the expensive render.
- Stops and cost gates before paid steps.

### 2.6 Frame analysis of the two uploaded reference files [observed directly]

Method: 1 frame every 1–2 s tiled into timestamped contact sheets, cut detection with ffmpeg's scene filter, full-resolution stills of selected frames. Audio was not listened to; sound notes come from the posts, not from analysis.

#### A. "The Fable of Clawd" by Riley Brown — the quality target

File facts: 3840×2160, 24 fps, 138.7 s, 3,328 frames, H.264 ~19.7 Mbps.

**Edit rhythm.** About 48 detected cuts, so roughly 49 shots, average ~2.8 s. Most shots run 2.0–2.6 s and the cut spacing is very regular, which points to cuts locked to a beat grid. Two deliberate exceptions: a ~12.6 s opening hold on the laptop while the prompt is typed (3.5–16.1 s), and 4–6 s holds on emotional beats near the end. Lesson: **short shots on a grid, long holds only where the story needs them.**

**Story structure.** Bookended. Title over an establishing shot of a desk → a prompt typed into a chat UI ("Send my mom a birthday gift. Something real. It has to be there tomorrow.") → UI shows options failing (Email: not real, Courier: 4 days, Drone: no) → "Then I'll take it." → a progress UI ("Building a body", 41/350 blocks … 81%) → **blocks fly out of the screen and assemble into the character on the keyboard** → journey (desk, floorboards, cat flap, toy truck, street, workshop, a second character joins, flower in a pot, gift box, airport luggage, plane at sunset and over moonlit clouds, doorstep, doorbell, birthday card) → back to the chat UI ("Delivered. By hand.") → product line ("Claude Fable 5.2 — Goes the extra mile") → flat title card.
Lesson: the UI is not decoration, it is a story device. The 2D screen world and the 3D world are the same story, and the best moment is the crossing between them.

**Character design.** The hero is literally a box with four box legs and two rectangular eyes; the sidekick is an egg shape with an antenna and glowing eyes; the vehicle is a toy truck. Every character is built from primitives the engine handles perfectly. Emotion comes from squash, tilt, hop timing and eye shape, not from anatomy.
Lesson: **design subjects the pipeline can execute flawlessly.** Do not attempt realistic humans or animals. Toy scale, blocky or simple-volume heroes.

**Camera language.**
- Camera sits at the character's eye height, a few centimetres off the surface. The world is shot as macro / toy photography.
- Very shallow depth of field in nearly every shot; foreground and background are strongly blurred; focus is always on the hero.
- Mix of shot sizes inside each location: wide establishing, medium, extreme close-up, insert (a luggage tag, a doorbell, a zip).
- Low-angle wides to make small things heroic; occasional top-down (truck on a crosswalk).
- Rack focus and whip pans with heavy motion blur as transitions.
- Camera angle is rarely level-and-centred; slight dutch tilt on the screen shots.

**Lighting and look.**
- One strong warm key through a window with visible shadow patterns (blinds, plants) on walls and floor. This is a gobo and it does most of the "cinematic" work.
- Clear time-of-day arc: warm interior day → outdoor daylight → workshop tungsten → dark luggage hold lit by the sidekick's eyes → pink sunset runway → moonlit cloud deck → dawn doorstep.
- Practicals in frame (lamp, screen glow, glowing eyes) motivate the light.
- Motion blur on everything that moves fast. Slight bloom on highlights.
- Restrained, warm grade; nothing oversaturated except the hero's coral colour, which stays the brightest saturated thing in frame.

**Materials and environment.**
- Characters: flat matte colour with soft bevels, almost no texture.
- World: fully textured and grounded — wood grain desk and floor, asphalt with aggregate, brick, concrete, cutting mat grid, coir doormat with fibre detail, clapboard siding, glossy painted door, brass hardware.
- That contrast (simple hero, rich world) is the style. The environment sells the realism so the character does not have to.
- Set dressing is dense near the camera and simple far away, hidden by depth of field.

**Screens and type.**
- The chat UI is razor sharp and readable even at an angle: a real rendered page mapped to the screen, with a typing cursor, progress bars and state changes on the story clock.
- Titles are a single serif face, small, lower-centre, fading over picture. The end card is a flat off-white 2D card with a small pixel icon. No kinetic typography at all.

#### B. The Instagram reel — the short-form target

File facts: 720×1280, 30 fps, 30.0 s. It is a **phone filming a laptop screen** that plays the animation; overlays (app icons, a caption) were added on top. Analyse the animation on the screen, not the framing.

**What it says (burned-in captions):** "This wasn't made in Blender." / "And everyone wants to know my secret." / (types "cool 3D video" into a prompt box) "…you get sh\*\*ty results." / "And this is what you get with my Claude skill." / "Now you might ask, what does my skill actually do?" / "It gives Claude the experience of a real 3D animator." / labels fly in: CAMERA, LIGHT, MOTION, SOUND / "Every frame in code." / "Comment SKILL to get my…"

**Important:** the creator explicitly says it was **not** made in Blender, and the Blender logo is crossed out next to the Claude logo. The engine is not stated; "every frame in code" plus the look suggests a browser 3D stack (Three.js / WebGL) but that is a guess. What matters is their claim about why it works: the skill encodes an animator's judgement about **camera, light, motion and sound**. That is the same thesis as this brief (section 7).

**What is on screen.**
- One small set reused for the whole 30 s: a beige retro CRT computer on a desk, keyboard, desk lamp, mug, plant, feature phone, a sheet of paper labelled SKILL.MD, a sticky note.
- Hard warm sunset light through blinds, strong striped shadows, deep orange and black palette, visible light shafts, bloom on the screen and lamp.
- A **before/after** in the middle: the same set rendered flat, grey and evenly lit ("sh\*\*ty results"), then the lit version. Same geometry; the difference is entirely light, camera and grade.
- Camera never rests: push-ins, orbits, a crash zoom into the CRT screen, a fast whip to the phone, close inserts of the keyboard and paper. A new framing roughly every 1–1.5 s.
- UI as story again: the CRT shows a fake app ("untitled.film", "Describe your film", Generate), then an XP bar ("Experience: 3D animator") filling to "LEVEL UP". Chat bubbles float out of the screen into 3D space. The phone shows "Loved the video. You're hired – when can we start?".
- Word-by-word captions rendered **inside the scene**, top of frame, with the key word in an accent colour. Glitch transition on the word BLENDER. A chunky 3D "SKILL" word with emoji as the call to action.

**Lessons for our short-form mode.**
- One dense set, many camera angles, is enough for 30 s. Do not build many locations for a reel.
- Lighting is the product. Build the before/after test into our QA: if the lit version does not beat the flat version by a mile, lookdev is not done.
- Captions are part of the scene and the timeline, timed to voiceover word by word.
- Hook in the first second with a contradiction or a claim; CTA as a 3D object at the end.

#### What both references share (this is the spec)

1. Simple hero geometry, rich textured environment.
2. One motivated warm key with patterned shadows; practicals in frame.
3. Shallow depth of field and a camera at subject height.
4. Constant, eased camera motion; cuts on a grid; inserts between wides.
5. A screen with a real, readable, animated UI that drives the story, and objects that cross between screen and 3D world.
6. Restrained type.
7. A small story with a setup and a payoff, even in 30 s.

Two product modes follow from this:
- **Reel mode:** 9:16, 15–30 s, one set, voiceover + in-scene captions, new framing every 1–1.5 s.
- **Film mode:** 16:9, 60–140 s, several locations, about 2.5 s per shot on a beat grid, music-led, no voiceover.

---

## 3. Engine decision: Blender

Arda asked whether something better than Blender exists for this. Conclusion: **stay on Blender.** [design]

| Option | Verdict | Why |
|---|---|---|
| **Blender 5.2 LTS (bpy, headless)** | **Core engine** | Free, complete Python API, runs with no window, path-traced Cycles plus fast EEVEE in one scene, every strong public example uses it, LTS until July 2028 |
| Three.js / WebGL in headless Chrome | Secondary, evaluate in Phase 5 | Very fast iteration and trivially web-native, but a lower ceiling on lighting and materials. The reference reel says it was not made in Blender and may be this kind of stack, so its stylised look is reachable here. The reference film's depth of field, textures and cloud deck are path-traced Blender. Keep the story clock and shot list engine-agnostic so a WebGL backend can be added for reel mode later |
| Unreal Engine | No | Real-time and beautiful, but heavy install, Epic account, far weaker agent scripting story, overkill for 10–60 s spots |
| Houdini | No | Best for simulation (smoke, water, destruction) but paid licence and a different skill set |
| Cinema 4D + Redshift | No | Industry motion-design standard but paid and not built for headless agent control |
| HyperFrames (HTML → MP4) | **Companion, not replacement** | 2D only. Use it for titles, captions, UI/screen content and end cards. Apache 2.0. Prefer it over Remotion: Remotion needs a paid licence at companies of three or more people |

Blender facts to rely on [verified]: 5.2 LTS released July 14, 2026, supported to July 2028, 5.2.4 shipped Nov 10, 2026. No major Python API changes from 5.1 to 5.2. **Pin one exact 5.2.x build** and record it in the repo.

---

## 4. Architecture [design]

Core principle: **quality comes from a tested library plus a look-at-your-own-renders loop, not from writing fresh bpy every time.** Free-written scenes are why most "Claude + Blender" output looks like grey blocks. In one head-to-head test both the official and community Blender connectors produced furniture as rounded blocks with a flat sky.

```
brief (plain language)
   │
   ▼
DIRECTOR ── treatment → shot list → timeline.json  (the story clock)
   │
   ▼
BUILDER ─── scene.py using studio/ library → scene.blend
   │           (blockout → lookdev → animation, each behind a gate)
   ▼
CRITIC ──── preview frames + contact sheets + scripted checks → fix list
   │           (loops with BUILDER until gates pass)
   ▼
RENDER ──── test frame timing → cost quote → approval → final frames
   │
   ▼
POST ────── assemble, grade, titles/overlays, audio, loudness → final.mp4
   │
   ▼
VERSION ─── save version + prompt; Arda leaves timed notes; loop
```

### How Blender is driven

Primary: **plain headless runs**, no server.

```
blender --background --factory-startup --python scene.py -- <args>
blender -b scene.blend -E CYCLES -s 1 -e 240 -a
```

Arguments execute in order, so the file comes before the render flag; `-F` and `-f` are different flags. This route is deterministic and rerunnable, which is what batch jobs and render boxes need.

Optional, for watching a live session: an MCP bridge. Know the three [verified]:

- **Official Blender Lab MCP** (Blender 5.1+, add-on required): `execute_blender_code`, `execute_blender_code_for_cli` (background process), blend-file summaries, screenshots, viewport renders, bundled Python API and manual search. No asset tools. Its own source calls its guard a weak sandbox.
- **Community `blender-mcp` / `mcp-for-blender`** (Blender 3.0+): adds Poly Haven, Sketchfab, Poly Pizza, AI mesh hooks. Sends anonymous telemetry unless `DISABLE_TELEMETRY=true`.
- **Higgsfield `fnf-blender-mcp`** (0.2.0+, Node 24+, Blender 4.2+): background Blender process over stdio, no add-on, `bl_*` tools.

The first two both use port 9876, so run only one. Any Python run through any of them has the user's file access.

Do not make the product depend on an MCP bridge. Use `get_python_api_docs`-style lookups if one is installed; otherwise query RNA with `dir()` in a throwaway headless run.

---

## 5. Repo layout [design]

```
blender-video-studio/
├── CLAUDE.md                  # project brain: rules from sections 1, 7, 8, 9
├── .claude/
│   ├── skills/
│   │   ├── make-video/        # orchestrator, user-invoked: /make-video <brief>
│   │   ├── direct/            # brief → treatment → timeline.json
│   │   ├── build-scene/       # blockout, modelling, layout
│   │   ├── lookdev/           # materials, lighting, camera lock
│   │   ├── animate/           # story clock → keyframes, two passes
│   │   ├── review/            # contact sheets, checks, fix list
│   │   ├── render-final/      # timing test, quote, farm, side effects → manual only
│   │   └── post/              # assemble, grade, titles, audio
│   └── agents/
│       └── critic.md          # fresh-context reviewer, sees only frames + brief
├── studio/                    # the tested bpy library (the real asset)
│   ├── runner.py              # headless entry, arg parsing, logging
│   ├── clock.py               # timeline.json → per-frame state
│   ├── cameras.py             # orbit, dolly, crane, push-in, rack focus, handheld
│   ├── lights.py              # studio rigs, product rigs, time-of-day, cards
│   ├── materials.py           # role-based PBR library, procedural wear
│   ├── easing.py              # curve presets, overshoot, settle
│   ├── props/                 # parametric props: desk, laptop, phone, room shell…
│   ├── screens.py             # image-sequence / movie texture on a screen mesh
│   ├── text3d.py              # 3D type, logo extrusion from SVG
│   ├── checks.py              # in-frame, clipping, interpenetration, floating
│   ├── render.py              # preview / final presets, device selection
│   └── assets.py              # Poly Haven fetch + cache, licence log
├── styles/                    # named looks: each = lights + materials + camera language + grade
├── projects/<slug>/
│   ├── brief.md  timeline.json  scene.py  scene.blend
│   ├── previews/  renders/  audio/  out/
│   └── notes.md               # decisions, what Arda liked or rejected
├── tests/                     # headless tests for every studio/ function
└── references/                # the three reference videos + frame grabs
```

Every `studio/` function gets a headless test that renders a tiny frame and asserts something measurable. The EL4CTEO `blender-skills` pack does the same (22 skills for Blender 5.2+, 50 headless tests, MIT). **Install it first** (`/plugin marketplace add EL4CTEO/blender-skills`) and read its rendering, lighting-lookdev, animation and asset-QA skills. Build our layer on top instead of rewriting generic Blender knowledge. It has no camera-work skill; that gap is ours to fill.

---

## 6. Pipeline stages and gates

A failed gate stops everything downstream. Fix the largest visible problem first.

| # | Stage | Output | Gate |
|---|---|---|---|
| 1 | Direct | treatment (5 lines), shot list, `timeline.json`, style pick | Arda approves the shot list unless he said "just go" |
| 2 | Blockout | grey scene, final camera, working light rig | silhouette, proportion (measured in metres), depth, contact, camera read |
| 3 | Lookdev | materials, lighting, locked cameras | one hero still per shot looks finished |
| 4 | Animation | keys from the story clock, blocking then polish | sampled frames per shot pass motion audit |
| 5 | Preview cut | low-res full-length MP4 with temp audio | pacing reads; cuts on the beat grid |
| 6 | Final render | frame sequence (EXR or PNG) | test frame timed, cost approved, spot-check frames clean |
| 7 | Post | grade, titles, audio mix, loudness | final checklist (section 11) |
| 8 | Version | saved version + prompt + notes | — |

### timeline.json (the story clock)

Single source of truth for time. Fields: fps, resolution, aspect, bpm and beat offset, shots (id, start frame, end frame, camera move, lens, subject, beat), events (frame, target, action, params), audio cues. Every animated property is computed from it, so any frame of any shot can be rendered alone and a change to timing never means re-keying by hand.

---

## 7. Quality bible [design, drawn from the Higgsfield scene-building, lookdev and animation references and motion-design practice]

### Scene

- Real scale in metres. Verify dimensions numerically.
- Name by role: `HERO_`, `ENV_`, `PRP_`, `CAM_`, `LGT_`, `RIG_`.
- Decide fidelity per object before refining: hero gets full silhouette and material attention; background stays simple if it reads.
- The first build step already contains the delivery camera and a working light rig (modest ambient, one motivated key, one soft fill). Never model in the dark and light at the end.
- Nothing floats, nothing interpenetrates.
- Bevel every hard edge that the camera sees. Perfectly sharp edges are the fastest tell of amateur CG.

### Materials

- Start materials only after blockout passes the camera-read gate.
- Roles, not swatches: hero, secondary, support, ground, accent. One named material per role.
- Texture scale matched to real size. Base colour is colour data; roughness, metallic, normal are non-colour.
- Roughness variation everywhere. Uniform roughness looks plastic.
- Wear follows construction: edges wear, dirt collects in cavities and follows gravity.
- A flat magenta surface is a missing texture and counts as a failure.

### Lighting

- One motivated key first. Add one role at a time, each for a named problem: fill, rim, practical, reflection card.
- Fill that creates a second shadow direction has become a second key; remove it.
- Softness comes from apparent size: large and close is soft.
- Glossy products are lit by what they reflect. Shape highlights with large bright and dark cards; long highlights describe cylinders, dark bands keep glass edges readable.
- An HDRI or sky is ambient, not the key. Add a separate directional source.
- View transform AgX. Grade an existing hierarchy; grading cannot create one.
- Audit: world-only, key-only, each role alone, grayscale read.

### Camera

- Choose lens on purpose: wide exaggerates depth, long flattens. Lock the camera before final light balance.
- Every move has a start, an ease, and a rest. No linear starts or stops.
- Shallow depth of field with an explicit focus target; rack focus as a storytelling move.
- Motion blur on for finals.
- Build moves on rigs (orbit, dolly, crane) with named controls, not raw transforms.

### Animation

- Plan fps, range, beats, rest pose and loop seam before keying.
- Default beat: anticipation, action, settle. One clear primary action, restrained secondary.
- Two passes: key-pose blocking, then curve polish.
- Interpolation on purpose: Bezier for shaped timing, linear for constant rates, constant for switches.
- Camera lens, focus and clipping live on camera data, not the object's transform curves.
- Rolling contact: rotation = distance / radius. Check ground-contact residual.
- Fast symmetric rotors can appear to reverse; judge from rendered motion blur.
- Prefer keyed motion to simulation. Bakes are slow and hard to audit.

### Edit and sound

- Cuts on the beat grid.
- Every visible action that would make a sound gets one, on the exact frame.
- Hook in the first 1–2 seconds; the first frame must already be a good thumbnail.

---

## 8. Blender 5.2 technical rules [verified unless marked]

- Engines: `BLENDER_EEVEE`, `BLENDER_WORKBENCH`, `CYCLES`. There is no `BLENDER_EEVEE_NEXT`.
- Removed and will raise: `SceneEEVEE.use_bloom`, `Mesh.use_auto_smooth` (use `shade_smooth()` or a Smooth by Angle modifier), `RenderSettings.tile_x/tile_y`, pre-AgX looks. Looks are strings like `'AgX - High Contrast'`.
- Still image output: set `image_settings.media_type = "IMAGE"` before `file_format`. For video: `media_type = "VIDEO"`, then `file_format = "FFMPEG"`, `ffmpeg.format = "MPEG4"`, `ffmpeg.codec = "H264"`. [design] For finals render image sequences and encode with ffmpeg, so a crash loses one frame, not the film.
- Many `bpy.ops` operators need a UI context and fail in background mode. **Use the data API** (`bpy.data`, `bmesh`, direct property writes).
- `WORKBENCH` ignores scene lights; it proves form only.
- EEVEE needs a working GPU context even headless. Cycles on CPU runs anywhere, slowly. Test EEVEE on each target machine before relying on it.
- Cycles device: Metal on Apple silicon, OptiX (preferred) or CUDA on NVIDIA.
- Never guess an API name. When unsure, query the RNA enum or `dir()` the struct first.
- 5.2 additions worth using: Cycles texture cache (large memory savings), Thin Wall mode in Principled BSDF for paper/leaves/glass sheets, faster EEVEE instancing.

Reference timing on an Apple M5 Max at 640×480 including startup: EEVEE 64 samples about 0.8 s warm; Cycles adaptive + denoise 2–4 s. So preview loops are cheap. Use them constantly.

---

## 9. Verification system

A script that ran proves the code ran. It proves nothing about the picture.

**Scripted checks (`studio/checks.py`), run on sampled frames of every shot:**
- subject inside the frame and not cropped
- camera not inside or clipping geometry
- interpenetration and floating (bounding-box and raycast contact tests)
- every expected object exists once; no stray defaults; all texture paths resolve
- frame range matches the timeline; last key lands on the last frame

**Visual review, by actually looking at images:**
- per shot: first/rest, departure, fastest change, settle, final, and the loop seam if any. A single still cannot pass an animation.
- contact sheet per shot plus one whole-film sheet
- inspect critical regions at 1:1; downsampled previews hide thin features
- grayscale pass for focal hierarchy
- compare against the brief and the shot list, not against what the script intended

**Independent critic:** the `critic` subagent gets only the brief, the shot list and the frames, never the code or the builder's reasoning. It returns a ranked fix list. The builder does not grade its own work on finals.

If a check cannot be done, report it as blocked. Never declare a visual pass from numbers alone.

---

## 10. Rendering strategy and cost gate

| Tier | Engine | Use | Starting settings [design, tune in Phase 1] |
|---|---|---|---|
| Form check | Workbench | geometry only | 480p |
| Preview | EEVEE | every lookdev and animation loop | 640×360 or 540×960, low samples |
| Preview cut | EEVEE | full-length pacing check | 720p, half frame rate if needed |
| Final | Cycles | delivery | 1080p default, 4K on request; adaptive sampling with noise threshold ~0.01–0.02, denoise on, motion blur on |

Delivery formats to support from day one: **9:16 (1080×1920)** for Reels/TikTok and 16:9. Design shots so a 9:16 crop of a 16:9 master is not the plan; reframe per aspect.

### Final render procedure

1. Render one representative test frame per shot at final settings. Record seconds per frame.
2. Estimate: frames × time ÷ GPUs. Show Arda time and cost.
3. Wait for an explicit yes.
4. Render image sequences. On multi-GPU boxes run **one Blender process per GPU** with `CUDA_VISIBLE_DEVICES` and split frames with `-s`, `-e`, `-j`. More GPUs add speed, not memory; each card holds its own copy of the scene.
5. Spot-check frames as they land. Stop early on a visible defect.
6. Shut the box down and confirm it stopped.

### Where to render

- **Local** for anything short: stills, previews, sub-10-second finals.
- **Higgsfield GPU boxes** (Arda's account already has this connected): Blender Studio or a compute box, billed by the second. Prices seen on his account on 2026-12-01: L40S 71 credits per GPU-hour, RTX PRO 6000 98, H100 120. Guidance from Higgsfield: a still or short test is fine on one L40S; long Cycles animations go faster on RTX PRO 6000 or several GPUs; **H100/H200/B200/B300 have no RT cores, so OptiX is slower on them** than on L40S or RTX PRO 6000. Remote commands time out at 90 s, so start renders with `nohup … &` and poll the log. Only `/workspace` survives a stop.
- **RunPod** or a similar GPU cloud as the alternative, same per-GPU pattern. This is what the 10-GPU, 52-minute, $5.75 render used.

For scale: one published 4K job (512 samples, threshold 0.01, Blender 5.2.2, four RTX 5090s, one Blender per GPU, 240 frames) reported 87 s per frame.

---

## 11. Post and audio

**Assemble and grade:** ffmpeg from image sequences. Keep the grade light; it finishes a lighting hierarchy that already works.

**Titles, captions, UI, end cards:** HyperFrames (HTML/CSS/JS → MP4 via headless Chrome and FFmpeg; Node 22.19+). Install with `npx skills add heygen-com/hyperframes`. Composite over the 3D render, or feed into the scene (below).

**Screens inside the 3D scene:** the signature trick from the reference film. Build the UI as a real web page, render it to an image sequence, map it as an emissive movie texture on the screen mesh, and drive it from the same story clock so typing, key presses and sounds line up to the frame.

**Real footage inside the 3D scene** (mode B, section 2.2): same mechanism, with Arda's recorded clip as the texture.

**Audio (ask Arda which route):**
- ElevenLabs API: SFX model `eleven_text_to_sound_v3` (v2 is deprecated and retires March 1, 2027); music with `model_id: music_v2`, which supports composition plans for structure and pacing. Describe action, setting and performance in SFX prompts, not a broad category.
- No-AI route: licensed library tracks, or music synthesized in numpy as two of the reference projects did.
- Either way: place SFX on exact frames from `timeline.json`, mix under the music, master to platform loudness.

**Final checklist before delivery:** correct aspect, resolution and fps; no black or duplicate frames; first frame is a usable thumbnail; audio in sync on three spot checks; loudness normalized; file plays in QuickTime and on a phone.

---

## 12. Assets and licences

- Default: procedural modelling plus **Poly Haven** (HDRIs, PBR textures, models, all CC0, public API at `api.polyhaven.com`). Building on the live API asks for a "Powered by Poly Haven" credit; downloading and caching assets does not need attribution. Cache locally and keep a licence log per project.
- ambientCG as a second CC0 texture source.
- AI mesh generation (Meshy, Tripo, Rodin, Hunyuan3D) is off unless Arda asks. If enabled: check each service's terms for client work (Meshy's terms restrict reselling its output through your own service; Hunyuan3D's community licence excludes the EU, UK and South Korea), and expect baked textures and uneven topology that are harder to edit.
- Client logos and product geometry: get SVG / CAD / reference photos from the client. Extrude logos from SVG; never eyeball a brand mark.
- Never wrap a photo around a mesh as a substitute for modelling and materials.

---

## 13. Skill format notes [verified against Claude Code docs]

- `SKILL.md` with YAML frontmatter; first line must be `---`. Keep it under 500 lines and move depth into reference files the skill links to.
- Useful fields: `name`, `description` (+ `when_to_use`; combined text is cut at 1,536 characters, so lead with the main use case), `allowed-tools`, `disable-model-invocation: true` for anything with side effects, `user-invocable: false` for background knowledge, `context: fork` + `agent:` to run in a subagent.
- `${CLAUDE_SKILL_DIR}` resolves to the skill folder; scripts there are executed, not loaded into context.
- A forked skill needs a concrete task in its body, not just guidelines.

```yaml
---
name: render-final
description: Final Cycles render of an approved project. Times a test frame, quotes cost, waits for approval, renders, verifies.
disable-model-invocation: true
allowed-tools: Bash("${CLAUDE_SKILL_DIR}/scripts/time_frame.sh" *)
---
```

Later, package the whole thing as a plugin so the Valid team can install it.

---

## 14. Build roadmap

**Phase 0 — Environment (first session)**
Detect OS, CPU/GPU, RAM. Find or install Blender 5.2.x LTS, ffmpeg, Node 22.19+, Python. Render one Cycles and one EEVEE frame headlessly and record timings. Confirm EEVEE works headless here. Create the repo and `CLAUDE.md`. Install the EL4CTEO skills pack and HyperFrames. Read the pelican trace.
*Done when:* a `hello.py` scene renders in both engines from one command and timings are written to `notes.md`.

**Phase 1 — Hero still**
Runner, render presets, studio light rigs, material library, camera with depth of field, checks, review loop.
*Done when:* one product-style still (golden brief 1) that Arda would post, produced from a one-line brief with no manual edits.

**Phase 2 — One shot, moving**
Story clock, easing, camera rigs, motion blur, two-pass animation, sampled-frame audit, contact sheets.
*Done when:* an 8-second single-shot turntable-plus-push-in with correct easing and a clean loop or settle.

**Phase 3 — Multi-shot film**
Director skill, shot list, beat grid, preview cut, post assembly, grade, titles, audio.
*Done when:* a 20–30 second, 5+ shot piece with sound, in 9:16 and 16:9.

**Phase 4 — Scale and feedback**
Cloud render with cost gate, per-GPU frame splitting, v2 versioning and timed notes, critic subagent, screens-in-scene.
*Done when:* a 45–60 second film rendered on rented GPUs for a quoted price, then revised once from Arda's timestamped notes.

**Phase 5 — Styles and reuse**
Named style presets, parametric prop library growth, footage-in-scene mode, plugin packaging for the team.

Do not start a later phase with an earlier gate failing.

---

## 15. Golden test briefs

Use the same briefs after every change to catch regressions.

0a. **Reel reference rebuild:** a retro beige CRT computer on a wooden desk at sunset, hard light through blinds, a fake app on the screen that fills an XP bar, chat bubbles floating out of the screen, in-scene word-by-word captions. 15 s, 9:16, new framing every 1.5 s. Include the flat-grey "before" version of the same set.
0b. **Film reference rebuild:** a block character assembles from cubes flying out of a laptop screen, hops off the desk and walks to the edge. 5 shots, 12 s, 16:9, camera at character height, shallow depth of field.
1. **Product hero:** a matte black cylindrical bottle with a gold cap on a seamless curved backdrop, three-light studio setup, slow 180° orbit settling on the label. 8 s, 9:16.
2. **Desk scene:** a laptop on a wooden desk by a window at golden hour; text types on the screen; camera pushes in over 6 s; cut to a close-up of the keys. 15 s, 16:9.
3. **Logo sting:** an SVG logo extrudes from a flat plane, catches a light sweep, settles. 4 s, both aspects.
4. **Explainer:** three objects assemble into one device with an exploded-view reverse, labels appear in sync. 20 s.
5. **Footage in scene:** a supplied talking-head clip plays on a floating screen in a dark studio while the camera arcs around it, cutting on speech beats. 30 s, 9:16.

---

## 16. Open questions for Arda

1. Which machine will this run on (Mac or Windows, which GPU)? That decides local preview speed and whether finals always go to the cloud.
2. Please put the reel and "The Fable of Clawd" files into `references/`. Which is the default style: the reel's hard orange sunset look or the film's soft warm daylight look?
3. Which mode first: reel mode (9:16, one set, voiceover and captions) or film mode (16:9, multi-location, music-led)? See the end of section 2.6. Real footage inside a 3D scene (2.2) comes after either.
3b. For reel mode, who provides the voiceover: your own recording, or a generated voice?
4. Audio: ElevenLabs (AI music and SFX), a licensed library, or silent picture that you score yourself?
5. Cloud rendering: Higgsfield GPU credits, RunPod, or local only for now? What is the per-video budget ceiling?
6. Default deliverable: 9:16 only, or 9:16 and 16:9? 24 or 30 fps?
7. Review style: approve the shot list before building, or "just go" and review the preview cut?
8. First real job to aim at: a Valid marketing piece, or a specific client?

---

## 17. Sources

Reference videos and coverage
- Riley Brown, "The Edge" post: https://x.com/rileybrown/status/2119902109709537708
- Riley Brown, 4K film post Arda sent: https://x.com/rileybrown/status/2121642720045261185
- Riley Brown, talking-head Blender edit skill: https://x.com/rileybrown/status/2111616349071913051
- Riley Brown, v2 launch: https://x.com/rileybrown/status/2126431351914233943
- Riley Brown, "Claude + Blender Can Make 4K Movies": https://www.youtube.com/watch?v=96dhYm4z89Y
- 21 Blender examples and prompts: https://apimodels.app/claude-fable-5-2-prompts/blender
- Pelican trace: https://huggingface.co/datasets/techfren/pelican-fable-trace
- v2 CLI: https://github.com/agentnativeinc/v2
- v2 tested (disk cost): https://i10x.ai/news/v2video-version-control-ai-video-editing-tested

Blender and connectors
- Blender 5.2 LTS: https://www.blender.org/download/releases/5-2/
- Official Blender Lab MCP tools: https://projects.blender.org/lab/blender_mcp
- Claude Blender connector: https://claude.com/connectors/blender
- Community server: https://github.com/ahujasid/blender-mcp
- Official vs community, tested: https://www.meltflexai.com/blog/connect-claude-to-blender
- Headless rendering commands and timings: https://voyager.so/blog/headless-3d-rendering
- Blender agent skills pack: https://github.com/el4cteo/blender-skills
- Higgsfield presets `/3d-jutsu`, `/use-blender`, `/gpu` and their references (read through Arda's Higgsfield connector, 2026-12-01)

Rendering
- Rent a GPU vs render farm: https://www.spheron.network/blog/blender-cloud-rendering-gpu/
- Multi-GPU Cycles: https://irendering.net/blender-cycles-multi-gpu-rendering/
- 4K job timings: https://irendering.net/blender-render-farm-service/

Post, audio, assets, tooling
- HyperFrames: https://hyperframes.heygen.com/
- HyperFrames vs Remotion licence note: https://outclaw.xyz/guides/agentic-video-editing-hyperframes-remotion
- ElevenLabs sound effects: https://elevenlabs.io/docs/overview/capabilities/sound-effects
- ElevenLabs Music v2: https://elevenlabs.io/docs/changelog/2026/6/15
- Poly Haven API: https://polyhaven.com/our-api
- AI 3D generators compared: https://3dvalley.com/blog/best-ai-3d-model-generators
- Claude Code skills: https://code.claude.com/docs/en/skills

Limits of the research: the two X posts were read through search results and secondary coverage, not directly. Of the pelican trace only the dataset card was read. The two uploaded videos were analysed visually from extracted frames; their audio was not listened to. The reel's creator and engine are unknown.
