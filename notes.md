# Notes — decisions, measurements, Arda's feedback

## Status
- 2026-12-01: Phase 0 done. Phase 1 (hero still) in progress on the first real job: `projects/valid-iterations` (film style). Gate NOT passed yet.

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

## Phase 1 — hero still, Valid Iterations (2026-12-01)
Arda's direction: film style, subject Valid Iterations, ElevenLabs for voice, talking character with lip sync.
Built: `studio/` core, materials, props (desk, room, laptop, mug, notebook, pencil, sticky pads, plant, framed print), character (winner), lights (HDRI ambient, window key with real gobo), cameras, render presets; `scripts/fetch_assets.py` (Poly Haven + licence log), `scripts/render_html.js` (HTML to PNG for screens).
Measured: 960x540 preview 48 spp ~25-30 s; 1920x1080 160 spp hero still 267 s.
Learned by looking:
- `american_walnut_veneer` diffuse is near-neutral grey (114,110,105): needs a warm multiply tint or it reads as grey laminate.
- The window gobo centre (mullion cross, blinds) lands exactly on the target point: shift the gobo (`gobo_shift`) so the hero stands in clear light. (-0.3, 0.3) works for this set.
- AgX washes a bright lime to pale yellow under a warm key: use a deeper base (#C4EA36), look "AgX - Punchy", exposure ~0.45.
- Flat-grey A/B (`--flat`) vs lit version: lit wins clearly (previews/hero_flat_v03.png vs hero_v04.png).
Still wrong (gate open): wall reads dull beige, background lacks bokeh highlights and colour separation, print disc missing, no dust/foreground variety, hero face is plain, no tests/checks yet for studio/ functions.
ElevenLabs: reachable through the session proxy (plan quota: ~141k characters left on 2026-12-01). Never store API keys in the repo.

## Valid office as a set (2026-12-01)
Arda sent two phone videos of the Valid office (`references/office/`, not in git; sheets in `references/frames/office/`). Night, 720p, handheld: layout reference only.
Seen: white-painted brick walls, pale wood plank floor, tall sash windows, white columns, track lights, white desks with black legs, grey sofa, round marble coffee table, leather sling chair, bicycle,
black frames with white mats holding classic ads (Lucky Strike "Just one more", TWA San Francisco, Rolls-Royce, Red Bull Stratos, Coca-Cola).
Plan if approved: rebuild as a code-built set (never footage or photo-wrapping). Third-party ads in the frames must not be reproduced in marketing output: replace with Valid's own art or keep unreadable.

## Office set + character recolour (2026-12-01)
- Arda: "no other office footage, try with these." Built `studio/sets.py: valid_office()` from the two phone videos (estimated dimensions): white painted brick (Poly Haven `painted_brick` desaturated, it is blue in the source), pale plank floor, three tall sash windows with roller shades and the exterior diagonal brace, column, beam, track lights, white sit-stand desks, black frames with Valid-owned posters (`projects/valid-iterations/art/`). Real windows now shape the key light (no abstract gobo).
- Arda: logo is just "Valid." (petrol on cream); the raster he sent is enough for now. Door sign and phone booth in the office videos confirm "Valid.".
- Arda: "character should be close to Valid colours." Now petrol body (#17323A), cream face screen, petrol eyes/mouth, lime feet as the accent. Posters still show the old lime card: update.
- Previews: `previews/office_{room,wide,hero}_v0*.png`. Preview time rose to ~45 s (enclosed room, more bounces).
- Render farm question: explained RunPod; Higgsfield is already connected to his account. No decision yet.

## Decisions 2026-12-01 (Arda)
- Render farm: start with Higgsfield (already connected), move to RunPod later.
- Voice: "you choose." Generated two candidates with ElevenLabs `eleven_v4` + character timestamps: Jessica (playful, bright, warm) and Will (relaxed optimist), ~17 s each, in `projects/valid-iterations/audio/`. Working default: Jessica (my pick, unheard: I cannot listen; Arda should confirm by ear).
- Higgsfield on 2026-12-01: balance 390.75 credits (plan ultra). L40S 71, RTX PRO 6000 98, H100 120 credits per GPU-hour. No rental made yet.

## Phase 2 start — first moving, talking shot (2026-12-01)
- `scripts/vo_envelope.py`: mp3 + alignment -> per-frame mouth open/shape + word times. `studio/easing.py`, `studio/anim.py` (per-frame LINEAR keys, continuous camera aim).
- Test shot `--anim talk` (100 frames): drop-in with squash and settle, 46 degree orbit with push-in and rise (never resting), speech bob, look left/right on "the only one", blinks, mouth driven by the voice.
- Tiny preview (480x270, 24 spp, motion blur): ~6.8 s/frame here.
- Learned: scale a mouth from its top edge, not its centre, or it grows into the eyes.

## Higgsfield test rental — went over budget (2026-12-01)
- Approved ceiling: 18 credits (15 min of one L40S). Actual: **43.94 credits**, box ran 37 min (22:40–23:17 UTC) and ended by idle auto-pause. Balance now 346.81.
- Why: my session's worker restarted several times mid-rental, so minutes passed between commands, and I never called stop. Setup also took longer than planned: download.blender.org returns 403 from the box (mirror.clarkson.edu works), the box has no `xz` (extract with Python `tarfile`), and Blender needs `libxrender1 libxfixes3 libxi6 libxkbcommon0 libsm6 libice6`.
- State: three test renders were started with nohup (hero look, hero final, 3 animation frames at final). Their log and outputs, if they finished, are in `/workspace/bvs/out/` on the account's persistent storage; unread. Blender tarball is cached at `/workspace/blender/b.tar.xz`, project bundle at `/workspace/bvs/`.
- Rules from now on for any rental: (1) one self-contained script prepared and tested before renting, started with a single command; (2) `auto_pause_minutes: 5`; (3) the script uploads its own results and log, so nothing depends on my session staying alive; (4) call stop the moment the script reports done; (5) quote the ceiling as wall-clock minutes of the box, not render minutes.

## L40S timings (measured 2026-12-01 on Higgsfield, office set, 1920x1080, OptiX)
- Hero still: look (160 spp, 0.02) 8.9 s; final (512 spp, 0.01) 16.4 s.
- Animation frames with motion blur at final: 16.1–17.1 s/frame. So 100 frames ≈ 27 min ≈ 32 credits at final; a 672-frame film ≈ 3 h ≈ 215 credits on one L40S (or split across GPUs).
- For comparison this container's CPU: 482 s for one look-quality frame.

## First GPU-rendered clip (2026-12-02)
- `previews/talk_v02_1080_jessica.mp4`: the 100-frame talking shot at 1920x1080, look preset (160 spp, 0.02, motion blur), rendered on one Higgsfield L40S by a self-contained job (`scripts/box/run_talk_job.sh`; the presigned upload URL travels in the bundle, never in git).
- Measured: 7.2 s/frame median at look; final probe 16 s/frame. Box wall-clock 21 min (56 s setup, 12.3 min render, 5 min idle auto-stop), **24.72 credits**. Balance 322.09.
- Checked: consecutive frames now show the same background detail (no denoiser boiling). This render predates the whiter brick and the new face details.
- Job pattern worked across a worker restart: nothing depended on my session. Next improvement: have the job stop the box itself instead of waiting for the 5 min idle timer (~6 credits wasted).
- Gotcha: `pgrep -f run.sh` inside gpu_rental_exec matches the exec shell itself; test for the log file instead.
- Budget for the full 28 s film on one L40S: 672 frames x 7.2 s ≈ 81 min ≈ 96 credits at look; ≈ 3 h ≈ 215 credits at final.

## Film v1 delivered (2026-12-02)
- `projects/valid-iterations/out/valid_iterations_film_v1.mp4` (not in git, 23 MB): 1920x1080, 24 fps, 29.9 s, 718 frames, voice + music at -14 LUFS. Contact sheet: `previews/film_v1_sheet.png`.
- Render: 658 frames, median 10.4 s/frame, 36.7 min on 3x L40S = 148.97 credits. A second 3-GPU box rented to render in reverse was useless and cost 51.24 credits: **/workspace is not live-shared between two running boxes** (each sees a snapshot plus its own writes). Never split one job across boxes through /workspace; use more GPUs in one box.
- Session spend 2026-12-02: 24.72 + 148.97 + 51.24 = 224.93 credits. Balance about 122.
- Not verified by me: motion smoothness, lip sync, music fit and mix balance (I cannot watch or listen). No SFX yet. Logo on the end card is cut from a small raster.

## Film v2: sound effects (2026-12-02)
- Arda: "add the sound effects." Nine effects from ElevenLabs sound-generation (`audio/sfx/`), 35 events placed on exact film frames from the timeline (`audio/sfx_events.json`): bubble pops, exit whoosh, landing, hops, toggle clicks, copies landing, spins, pencil roll, grid burst, logo chime. Onset silence is trimmed so each starts on its frame. `scripts/assemble_film.py --mux-only` swaps audio without re-encoding picture.
- Output: `out/valid_iterations_film_v2_sfx.mp4`, mix -14.7 LUFS. Not listened to: levels and whether each generated sound fits are unverified.

## Film render log (2026-12-02)
- Arda: "make the long version now." `projects/valid-iterations/film.py`: 15 3D shots (658 frames) + 60-frame 2D end card = 29.9 s. Voice segments re-placed per shot from the alignment; music from ElevenLabs Music (`audio/music_v1.mp3`); mix at -14 LUFS (`scripts/assemble_film.py`).
- Probed 2 frames of every shot locally before renting; fixed four framings (screen shots too tight, look line-up too close, pencil shot blurred: the pencil was yawing instead of spinning on its axis, Euler order).
- Box: 3x L40S (213 credits/h), one Blender per GPU (`--mod k n`). With 85 character rigs in the scene frames take 11–15 s, not the 7 s measured on the single-character shot: per-frame scene sync and denoise matter. Switched denoising to GPU mid-run (15 s -> 11 s). First job timeout (45 min) would have cut the render; restarted with 90 min, existing frames kept.
- Gotcha: `pkill -f run.sh` in gpu_rental_exec kills the exec shell itself (its command line contains the pattern). Use `pkill -x blender` / `pkill -x timeout`.

## Valid office map (2026-12-03)
- Arda sent a 23.6 s daylight walkthrough and asked for the whole room mapped "without changing anything", no people, as one map with tagged zones and desks for reuse in videos.
- Read all 708 frames at 3 fps (`references/frames/office_walk/`). Built `studio/furniture.py` (24 props) and `studio/office_map.py` (`build()` returns 37 tags: 14 zones, 9 desks, 4 other surfaces, walls/boards, landmarks; each zone has tested cameras). Plan: `docs/valid_office_plan.png`; views: `docs/office_views/`; doc: `docs/valid-office-map.md`; data: `studio/data/valid_office_map.json`.
- Layout is L-shaped: main room 10 x 11.5 m plus a 4 x 4.2 m entry lounge; windows on the south wall, long white brick wall on the west, plaster north wall (kitchen opening, whiteboard, glass door), sage TV wall and two charcoal pods on the east.
- Honest limits: no measurements, all sizes by eye (about ±0.5 m); furniture is simple volumes in the right colours and places, not exact models; frames hold Valid posters as placeholders instead of the real third-party ads; desk clutter, whiteboard writing and the two people are left out; the kitchen interior and the area behind the pods are guesses; nothing outside the windows.
- Zone cameras needed three rounds: several first guesses sat inside furniture. A camera clearance check belongs in `studio/checks.py`.
- The Iterations film still uses the older small `sets.valid_office()` corner; next film should build on `office_map`.

## New topic: Creative Emergency Hotline (2026-12-03)
- Arda: asked for a new video on the office map, then: "not about Iterations, change the topic" and attached the logic of the two Hotline videos (`projects/hotline/brief_logic_tr.md`). Also topped up Higgsfield (balance 4121.88).
- Dropped: `projects/office-tour/` (character tours the zones; probed, never rendered). Kept as an unused draft.
- New episode written by me, angle "reporting theatre" from section 9 of his file: `projects/hotline/script.json` ("The Deck"). Same five-step skeleton, deadpan, "Oh, honey" closer, hard cut to the full-screen logo, no sales line. Expert = the little Valid character with a headset on the clear desks (DESKS_C); caller = a 2D character on the laptop video call with a flat CPA chart, a pinned 40-slide deck, a bin fire that grows, and a coworker ignoring it.
- Voices (ElevenLabs v4, my picks, unheard): expert Sarah, caller Chris. 9 lines, 28.8 s of speech; film 851 frames (35.5 s) + 2.5 s logo = 38 s, longer than the series' ~30 s.
- Not asked, decided by me under the standing "don't ask" instruction: the angle, the lines, the voices, the staging. All cheap to change except the render.

## Hotline v1 delivered (2026-12-03)
- `projects/hotline/out/hotline_the_deck_v1.mp4` (not in git): 1920x1080, 24 fps, 37.96 s. Contact sheet `projects/hotline/sheet_v1.png`.
- Render: 851 frames, median 6.2 s/frame, 22 min on 4x RTX PRO 6000 = **151.29 credits**; stopped the box myself as soon as the upload appeared. Balance about 3970.
- Seen on the sheet: all 14 shots present; caller screen states, fire stages, deflated mood and the hard cut to the logo work.
  Weak: at the end of X2b the expert turns so far toward the laptop that we see its back; in X4 the expert is small in frame; in C1 the expert is not in the foreground as planned.
- Off-brand, known before delivery: sign and caller UI use Archivo + lime (Iterations system) and the light is warm; Valid's general identity is petrol/cream, Source Serif/Sans, cool light.
- Not verified: voices, lip sync, music level, ringtone (cannot listen).

## Hotline v2 (2026-12-03)
- `projects/hotline/out/hotline_the_deck_v2.mp4` (not in git): 41.4 s, 933 film frames + logo. New closing line (L9 bedtime story), fixes to C1/X2b/X4.
- New opening from Arda's idea: I1 the expert sprawled on a human-size task chair sipping through a straw (macro, pull back), I2 ringing screen insert, I3 hops seat -> desk -> space bar and answers, lands on its mark in X1.
- REJECTED by Arda mid-way: first straw ("what kind of straw is that"): it was a long thin rod from a cup as big as the character. Now a cup at the character's scale under its chin with a short bendy straw (stem, elbow, spout). Lesson: props the character uses are built to the character's scale and checked in a close frame before any box time.
- Spend: 75.09 (re-render of 5 shots; its encode step failed, frames reused from /workspace/bvs4) + 11.85 (box started, stopped when the straw was rejected) + the opening render (226 frames, median 5.9 s, box auto-stopped on idle; about 100, not read back).
- Old frames reused by renumbering (+86) instead of re-rendering: `/workspace/bvs5/out/film` holds the full v2 sequence.
- Not verified: sound (slurp, long ring, hops, click), lip sync, motion in the hops (stills only).

## Claude spec ad "Whatever It Takes" (2026-12-03/04)
- `projects/claude-3am/out/claude_whatever_it_takes_v1.mp4` (not in git): 50.3 s, 1099 film frames + end cards (Claude logo + "Whatever it takes.", then "A spec ad by" Valid).
- Brief (Arda): spec ad for Claude, a user's home at 3 AM, the orange block mascots as agents coming out of the screen, fun but moving, 30-40 s. No approvals while he sleeps.
- REJECTED scenarios: (1) "3 AM" banter draft: "tells nothing, no logic, no topic, they do nothing". (2) pitch-deck night shift: superseded. (3) "No Mistakes" (bigger text for dad): superseded by his own idea.
- His story, used: the last user message on screen ("finish the app. no mistakes. demo at 9."), usage at 97%, one agent must stay behind so the work can finish; the others cry and hug, he pushes them back into the screen and dissolves in blocks; inside the Claude interface the three stand still like icons with tears; final card Claude logo + an epic line.
- His corrections: the plain agent is the lead and female, four agents in total; a voice per type (lead Jessica, captain George, prof Liam, cool Roger); the screen must look like the real Claude app (dark, his screenshot), the small usage ring red and nearly full with a close-up, the three agents small on top of the chat box at the left, then a close-up on them; use the Claude spark he sent (official vector used); the app must matter more than "dad's pill reminder" (now an earthquake early-warning app).
- Research on Claude's own advertising ("Keep thinking", "A Time and a Place") is in the conversation, not in the repo; the film does not use Anthropic's taglines.
- New library: `studio/mascot.py` (five agent types), `scripts/tts_lines.py`, `scripts/prep_states.sh`, `SCALE` in `render_states.js`, `--music-through` in `assemble_dialogue.py`.
- Lessons: a box character facing sideways has no face; two characters talking are cheated about half-way toward the camera (`CHEAT`), and angles are mixed the short way round (`mix`). Screens the camera goes close to are rendered at 4x.
- Spend: one box ended idle before the job started (session restart, about 33 credits, not read back), 156.31 for the full render (1077 frames, median 3.9 s; the upload URL from the day before had expired, a fresh one was used), 82.13 for the second pass (S3b, S4b, longer S14, S15).
- Longer than asked: 50 s against 30-40 s. The sacrifice story plus 26 s of speech did not fit; shortening means cutting lines.
- Not verified: voices, mix, music fit, motion (stills only). Spec work using Anthropic's mascot and logo: label it as spec when shared.

## Claude spec ad v2 (2026-12-04)
- `projects/claude-3am/out/claude_whatever_it_takes_v2.mp4`: 52.1 s, 1143 film frames.
- REJECTED in v1 (Arda): "the characters always look like they are shaking, or the camera is; no smooth animation"; "the message at the start is on screen far too briefly, unreadable"; "the hug looks bad, they look merged into each other: no hug".
- Cause of the shake, found in the code: per-agent phases used Python `hash(name)`, which is randomised per process. Four Blender workers rendered interleaved frames, so breathing, blinks, tears and one yaw term jumped on every frame. Fixed with a constant table `PH`. Rule: never use `hash()` (or any unseeded randomness) in a film script; workers must agree frame for frame.
- Also: speech envelope averaged over 5 frames and its body bob reduced; crying shake slowed from ~5-frame to ~15-frame periods.
- Opening: new shot S0, 44 frames held on the message with a slow push, before the first agent comes out.
- Hug removed: the lead stops beside the captain, head down, crying; nobody touches. Characters built from boxes cannot hug without intersecting.
- Check used: mean frame-to-frame difference inside one close-up, old cut 1.5/6.5 alternating, new cut 0.9-2.8. A measure, not a viewing.
- Spend: 136.33 (full re-render, median 3.3 s/frame). Film total about 408 credits.

## Claude spec ad v3 (2026-12-04)
- `projects/claude-3am/out/claude_whatever_it_takes_v3.mp4`: 52.1 s. Arda on v2: "at second 32 something like a filter comes in and goes out; in the first scene the message is not smooth, a slight slip there too; fix these two, nothing else."
- Second 32 (S10, orbit): the camera's Z euler wrapped from -178 to +180 degrees between two frames, so the camera spun 358 degrees in one frame and motion blur smeared the picture. Same wrap on the last frame of S6b. Fixed by unwrapping each euler axis against the previous frame in the keying loop. The film script now prints `CAMERA_JUMPS` (must be empty).
- First scene: S0 had a sideways drift and a roll, and S1 started from a different position with a 3 degree roll, so the cut slipped. Now S0 is a straight push and S1 starts on S0's last frame (measured change across the cut 0.0).
- My mistake on the way: a slice-and-replace edit found its end marker earlier in the file than its start, duplicated 350 lines, left the old camera function in force and built a second cast. One render pass (73.02 credits) was thrown away. Caught because the cut measured identical to v2. Rule for edits by script: assert that each anchor occurs exactly once and that start < end; the film script prints `RIGS`/`DUPES`.
- Whole-film scan for one-frame spikes away from cuts: two left, both intended (the captain turning into glowing blocks at S13 lf 10; the "Done" state appearing at S14 lf 30).
- Spend this round: 73.02 (discarded pass) + 74.09 = 147.11. Film total about 555 credits.

## Claude spec ad v4: subtitles (2026-12-04)
- Arda: "add subtitles at the bottom centre, not big, two or three words entering together, Source Serif 4, no animation."
- `scripts/burn_subtitles.py`: cues from the TTS word timings, each sentence split into even chunks of at most 3 words, 56 px at 1080p, 72 px from the bottom (40 px was "too small" for Arda; v5), cream with a thin dark edge, hard on/off. Output `out/claude_whatever_it_takes_v4.mp4` (v3 picture and sound, re-encoded once).
- Font: Source Serif 4 Regular (OFL), fetched from Google Fonts into `projects/claude-3am/art/fonts/` (GitHub is not reachable from this session).

## New Claude spec ad direction: "Being Made" (2026-12-07)
- Stakeholders rejected "Whatever It Takes": an ad meant to praise Claude spent its story on Claude running out of tokens.
- Arda's new angle: the film is the proof (made with no AI video model; Claude drove Blender). Asked for deep research, 3-4 agents, a debate on hook/body/structure/CTA, then a script. No flattery; a story that ends in "wait, Claude can do this?"
- Four lanes (tech/AI ad craft, audience and honest claims, demonstration/reveal story craft, copywriter concepts), then one debate round. All four chose "Being Made" (`projects/claude-made/script.md`); research and debate brief in `projects/claude-made/research/`.
- Findings worth keeping: code-made Claude films are a crowded genre by Dec 2026, so "no video model" alone is not news; sceptics believe real logs, counts and before/after fixes; Blender community reacts badly to "replaces artists"; Blender logo only as a small credit; never reuse Anthropic's "Keep thinking" on a spec; label "Not commissioned by Anthropic".
- My error, corrected: the research brief said Claude found the shaking and the camera spin itself; Arda saw both, Claude found the causes. Three agents built on the wrong fact; the script uses the true version.

## "Being Made" v1 delivered (2026-12-07)
- `projects/claude-made/out/being_made_v1.mp4` (not in git): 42.0 s, 1080p. 718 3D frames (first 10 trimmed so it opens mid-action) + clay/wire layer drop + code layer + the conversation + Claude card + spec card. No dialogue; notes and Claude's replies on screen, all English. Every code line on screen is verbatim from `film.py` (the fix diff is the real one from `projects/claude-3am/film.py`, commit 3182801).
- Render: 4x RTX PRO 6000, median 2.0 s/frame, 498 s for beauty + passes. That box (c37db54c) finished and uploaded, then auto-paused (its cost not read back, about 55). I checked it with a second box (58.47) because the session restarted and the first box reported "ended: idle"; the result was already uploaded. Lesson: check the result URL before assuming a box failed.
- Music: ElevenLabs `music_v2` ignores a section plan (`composition_plan` only works on `music_v1`), and even v1 did not follow the planned quiet section. The structure (stutter during the shaking, near-silence at the edge, swell at the reveal) is imposed in the mix with a gain envelope in `assemble.py`.
- On-screen notes are written as Arda's direction but were not typed by him in a session; the code is real. Told him; offered to swap in notes he types.

## "No Shortcuts" (2026-12-07/08) — projects/no-shortcuts
- Rejected "Being Made" (boring, no story) -> dialogue comedy after Arda's reference: AI logos as toy characters at the 3 AM desk.
  Cast: Claude = Claude Code mascot (no extra spark); ChatGPT knot, Blender eye-logo, Grok (black sphere, white eye, full ring broken
  only by ONE straight slash behind the sphere — took 6 rounds, see art/lineup_v*.png), 4 half-size crew mascots.
- Voices ElevenLabs eleven_v4 (Sarah/George/Chris/Liam/Lily); sfx via sound-generation; music music_v2 (92 s).
- film.py builds 26 shots from script.json, 2026 frames 1080x1920; post.py does word-by-word Inter Black captions (speaker colour),
  the rainbow-subtitles gag (Unifont, per-letter colours; per-letter \frz scattered it — don't), Claude-chat outro, end card, mix (-15 LUFS).
- GPU: 4x RTX PRO 6000 often fails to start (start_failed after ~15 min, no charge). A box that starts while this session's worker
  restarts sits idle and bills until auto-pause (35 credits lost once). Render ~5 s/frame/GPU at the look preset.

## "No Shortcuts" v2 cutdown (2026-12-13/14)
- Arda on v1: cramped ("looks shot wide and cropped to vertical"), voice tags like (quietly) in captions, characters passing
  through things, his name must not appear anywhere. ChatGPT = Codex type: runs ahead without a brief, fast and wrong;
  Claude = step by step. He then supplied the cutdown script himself (in script.json; Notion page "No Shortcuts").
- film.py: cameras are fitted to the subject (fr(): subject width / fill of the frame's short side), --aspect v|h renders
  9:16 and 16:9 each framed for itself. --check fails the run on: camera or character inside anything, characters
  overlapping, subject out of frame or too tight, subject occluded, another character as a foreground blob.
- post.py: spoken() drops anything in [] or () even when split across words; --aspect h uses outro_h.html.
- Delivered out/no_shortcuts_v2_vertical.mp4 and _horizontal.mp4 (75.4 s, -15.1 LUFS). Both 1560 frames, ~3 s/frame/GPU.
- GPU: presigned upload URLs made the day before came back 400 ExpiredToken despite "24 h"; mint them right before the job.
  A session restart while a box is starting loses nothing if the job is one self-contained script fetched by URL.

## "No Shortcuts" v3 (2026-12-14)
- Arda on v2: why is there a box on ChatGPT's head (my gag: the top tower box stayed there; it read as a mistake); during
  the roll call the other characters kept turning left and right "like a problem"; wants ChatGPT startled by the crew, then
  watching curiously; nothing glitch-like anywhere, everything smooth and fun.
- Cause of the turning: facing snapped to each speaker and back to camera between lines. Fix: poses precomputed per film
  frame, yaw low-passed (gaussian, sigma 7 frames); one steady look target during S16/S17; `gpt_react()`; 4-frame blinks;
  the camera spin settles slowly instead of shaking; captions end at the cut. `--check` now also audits motion snaps.
- Delivered out/no_shortcuts_v3_vertical.mp4 and _horizontal.mp4. Box: 407 credits (62 min; the full-frame check costs
  ~5 min per aspect on the box, and the box idled ~10 min after finishing while the session restarted).
- Handoff for a new session: docs/PLAYBOOK.md, .claude/skills/make-film, scripts/box/run_two_aspects_job.sh.

## Open
- Treatment and shot list drafted in `projects/valid-iterations/brief.md`: needs Arda's approval.
- No git remote yet: this container is ephemeral, the repo needs a GitHub home.

## Arda — liked / rejected
- 2026-12-03: closing line chosen by Arda: "Oh, honey. That's not a report. That's a bedtime story." He rejected "You're buying slides" (had to ask what the slide was) and called "They're managing you" nonsense. Lesson: do not hang a punchline on jargon the picture never showed.
- 2026-12-03 (standing): openings must not always be a wide push-in toward the desk; make them more striking. Rule in CLAUDE.md. Hotline intro replaced by a cold open inside the ringing screen.
- 2026-12-03: the Hotline file is context, not a template: "understand the logic, that is enough; we do not have to make an Emergency Hotline; continue the current video, do not cancel it." Distilled into `docs/valid-video-logic.md`.
- 2026-12-03 REJECTED in the office map: (1) meeting chairs faced away from the table (rotation sign error, fixed); (2) frames held the Iterations posters: "those must not be there, everything must be the same as the real office." Now the default artwork is the real prints cropped from his own videos (`studio/data/office_art/`: Lucky Strike, TWA, Rolls-Royce, Red Bull). His decision, made after I flagged the third-party-ad risk on 2026-12-01. Rule: the office map shows the office as it is; never substitute project artwork into it.
- 2026-12-02 REJECTED: end card logo in film v1/v2: "very low resolution, looks like a photo separate from the text, a logo must never be like this." It was cut from a 364 px raster. Fixed in v3 with the official 1180 px cream logo from valid.co. Rule added to CLAUDE.md.
- 2026-12-02 (standing): "Don't ask me for approval for anything, I approve everything, continue." Also: "credits don't matter." No more approval stops; report spend after the fact.
- 2026-12-02 REJECTED: first talking clip (`previews/talk_v01_jessica.mp4`): "quality is very low, looks very bad, background has distortions and shifting." Cause confirmed by comparing consecutive frames: tiny preset (480x270, 24 spp, upscaled 2x) and per-frame denoiser blotches in the defocused brick wall. Same frame at 1080p / 160 spp is clean (`previews/talk_frame45_1080.png`) but takes 482 s on this CPU, so a clean moving clip needs the GPU box.
- 2026-12-01 (standing rule): "Videos must always be very dynamic and impressive: static scenes in the same place must not run long; there should always be movement and continuity." Now in CLAUDE.md as the Motion rule. My interpretation of the numbers (1.5–2.5 s shots, 3 s hold limit) is mine, not his: confirm on the first preview cut.
