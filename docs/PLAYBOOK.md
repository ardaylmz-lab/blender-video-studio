# Blender Video Studio — playbook for a new session

Read this first, then `CLAUDE.md` (rules), then `notes.md` (history and Arda's feedback). This file is the working method:
what the studio is, how a film is made end to end, what is where, and what went wrong before so it is not repeated.

## 1. What this is
A brief in plain language becomes a finished 3D animated film, rendered entirely from Python scripts driving headless
Blender 5.2.5 (Cycles). No AI video or image generation, ever. Nobody opens the Blender UI. AI is used for audio only
(ElevenLabs: voices, sound effects, music). Owner: Arda (Valid). Talk to him in Turkish; everything in the repo is English.

## 2. Fresh session checklist
```bash
./scripts/setup_env.sh        # pinned Blender 5.2.5, GL libs, ffmpeg, node deps (idempotent)
./scripts/hello.sh            # smoke test
# only if assets_cache/ is empty: re-fetch the Poly Haven assets listed in assets_licences.jsonl (CC0), e.g.
python3 scripts/fetch_assets.py texture:american_walnut_veneer:2k texture:painted_plaster_wall:2k texture:laminate_floor_02:2k
```
Not in git (see `.gitignore`), so a fresh clone lacks them:
- `assets_cache/` — re-fetch with `scripts/fetch_assets.py` (keys are in `assets_licences.jsonl`; a film script fails loudly on a missing texture).
- `projects/*/out/` — every delivered mp4. Arda has them as sent files; re-create by rendering.
- `projects/no-shortcuts/screens/states/bm*.png` — run `projects/no-shortcuts/screens/extract_states.sh`.
- `projects/*/screens/seq/` — rebuilt by the film script on every run.

The cloud container is ephemeral: commit and push after every meaningful step (a stop hook enforces it).

## 3. How a film is made (the pipeline)
1. **Script first.** Write the script, send it to Arda, wait for approval before producing anything. He edits scripts himself;
   when he sends one, implement it verbatim. He likes them as Notion pages, English, written as a clean document (no change log).
2. **`script.json`** in the project: voices per character and the lines (`id`, `who`, `text`). ElevenLabs v3 tags such as
   `[gruff]` steer the delivery and are never shown on screen.
3. **Voices:** `python3 scripts/tts_lines.py projects/<p>` → `audio/lines/<id>.mp3`, `.json` (character timings) and
   `_mouth.json` (per-frame speech envelope + word timings). Then transcribe every line with speech-to-text and compare:
   a model can misread a line. Calls go to `api.elevenlabs.io` with header `xi-api-key: dummy` (the proxy authenticates).
4. **`film.py`** (one per project; `projects/no-shortcuts/film.py` is the current best template):
   - `BEATS`: shots built around the lines (head frames, line ids, gap, tail). Shot lengths come from the audio, so picture
     and sound cannot drift. `studio/clock.py` turns that into a `Timeline` with a gap between shots in scene time.
   - Set, props and cast are built with the `studio/` library (data API only, real scale in metres).
   - `pose(who, shot, frame)` returns position, facing, squash and lean as pure functions of the frame. Poses are
     precomputed for every film frame and the facing is low-passed, so nobody flips between two looks.
   - `cam_spec(shot, frame)` frames each shot from the subject: `fr(subject, width, azimuth, elevation, fill)`. `--aspect v|h`
     renders 9:16 and 16:9, each framed for itself. Never crop one from the other.
   - Everything is keyed on every frame with LINEAR interpolation (`studio/anim.py`).
   - `--dump timeline.json` writes shots, line times and sound-effect events: the single source of truth for post.
5. **Gates before any GPU money:** `--check` (see section 5), then `--preset tiny --probe 1` (one frame per shot), then
   **look at the frames**. A script that ran proves nothing about the picture.
6. **Final render on a rented GPU box** (section 6), preset `look` (160 spp, 1080p).
7. **Post** (`projects/<p>/post.py`): word-by-word captions (ASS/libass), 2D outro and end card (HTML rendered by Playwright),
   sound mix (lines at their film times, sound effects, music ducked under speech, loudnorm to about -15 LUFS).
8. **Review the result yourself** (contact sheet, loudness, caption list), send it, and say plainly what was not verified
   (sound cannot be listened to from here: Arda must check audio, lip timing and motion by watching).

## 4. The `studio/` library
| Module | What it gives |
|---|---|
| `core` | reset scene, boxes/cylinders/planes with bevels, empties, parenting |
| `materials` | `principled`, `pbr_texture` (Poly Haven, box-projected at true scale), `image_flat` (printed art) |
| `props`, `furniture`, `sets`, `office_map` | desk, room, mug, monitor, chair, sofa; the Valid office as a reusable set |
| `mascot` | the Claude Code mascot (`agent(name, loc, "plain")`), 8 cm tall |
| `rivals`, `toon`, `logo_chars` | logo characters: ChatGPT knot, Blender eye-logo, Grok; cartoon eyes, limbs, SVG extrusion |
| `lights`, `cameras`, `render` | motivated key with gobo, area lights; camera with focus empty; presets `tiny/preview/fast/look/final` |
| `clock`, `anim`, `easing` | story clock, per-frame keys, easing as pure functions |
| `screens` | animated screens: HTML states → image sequence on a 3D screen |
| `checks` | missing images and similar geometry facts |
Tests: `blender -b --factory-startup --python-exit-code 1 --python tests/run_tests.py`. New library functions get a test.

## 5. Quality gates that exist because something went wrong
`film.py --check` fails the run on any of these (all were real complaints):
- camera inside an object or a character; characters overlapping; a character inside a prop;
- the shot's subject out of frame, or filling more than ~75% of the frame's short side (reads as cramped);
- the subject occluded, or another character as a blurred blob in the foreground;
- motion snaps inside a shot: facing turning more than 14°/frame, position jumping, lean flipping.
Printed by every run: `CAMERA_JUMPS` (must be `[]`) and `MISSING` images (must be `[]`).

Rules learned the hard way:
- Never `hash()` or unseeded randomness: several Blender processes render one film and must agree frame for frame.
- Unwrap camera euler angles against the previous frame, or a +180/-180 flip becomes a full spin.
- Captions show spoken words only. Anything in `[]` or `()` is a voice direction (`post.py: spoken()`).
- No gag props that outstay their joke (a box left on a character's head read as a mistake).
- A reaction is one eased move (startle, then lean in), never a head flicking between targets.
- When editing a long script by slicing, assert each anchor occurs exactly once.
- Never show Arda the `tiny` preset; a clip sent for review is at least 960x540, 96+ spp, and says what quality it is.

## 6. GPU rendering (Higgsfield boxes)
This container has no GPU (1080p Cycles ≈ 75 s/frame). Finals run on rented boxes through the Higgsfield connector.
Standing approval from Arda (2026-12-02): do not ask before renting; keep spend proportionate, stop boxes the moment work
is done, report the spend afterwards.
- Type `RTX-PRO-6000`, 4 GPUs = 392 credits/hour. About 3–5 s per 1080p frame per GPU at `look`. A 65 s film in two
  aspect ratios cost about 370 credits.
- `/workspace` on the box persists between rentals (Blender tarball at `/workspace/blender/b.tar.xz`, earlier bundles).
- **Make the job one self-contained script** (template: `scripts/box/run_two_aspects_job.sh`): download a bundle from
  its public URL, apt libs, extract Blender, `--check`, one Blender per GPU with `--mod k N` (`--keep-seq` for k>0),
  encode with ffmpeg, upload the result to a presigned URL. Start it with `nohup`; the exec tool is limited to 90 s.
- Mint presigned upload URLs **right before** starting the job: older ones returned 400 ExpiredToken. PUT needs headers
  `Content-Type: application/octet-stream` and `If-None-Match: *`.
- Poll the result URL (206 on a ranged GET means it is there), download, then stop the box. If the upload failed, the
  files are still in `/workspace`: rent a 1-GPU box, upload, stop.
- 4-GPU boxes sometimes never start (`start_failed`, no charge): retry or take fewer GPUs.
- The session's worker can restart at any time: never leave a box running on a job that needs you to notice it finished.

## 7. Valid and brand rules
- How Valid presents itself: `docs/valid-video-logic.md` (diagnose, never sell; deadpan; the logo says the rest). Read it
  before writing any Valid video. Source notes in Turkish: `docs/brand/`. Unverified numbers must not appear in a video.
- Valid logo: serif "Valid." in cream on dark petrol. Official file `https://valid.co/valid-logo-cream.png` (1180 px),
  copies in `projects/*/art/valid_logo_cream.png`. Never upscale a logo, never ship a placeholder.
- Claude marks: `projects/claude-made/art/claude_logo.svg`, `claude_symbol.svg`. Other marks (OpenAI knot, Blender, Python):
  `projects/claude-made/art/logos/*.svg`. Grok is built geometrically in `studio/rivals.py`.
- Fonts: Source Serif 4 (`projects/claude-made/art/fonts/`), Inter (system) for captions.
- Spec ads end with: Claude logo, then "A spec ad by Valid. Not commissioned or endorsed by Anthropic." plus a small line
  that third-party marks belong to their owners and that voices and music are AI audio.
- **Arda's name never appears on screen** (not in props, notes, credits). Never use "The infinitely scalable ad agency".
- Using competitor logos as characters is comparative advertising: jokes are about product personalities, never people,
  and Arda has been told a legal look is wise before wide release.
- Assets: procedural first, then Poly Haven / ambientCG (CC0), each logged in `assets_licences.jsonl`.

## 8. What Arda likes and rejects (short form; details in notes.md)
- Wants: story and dialogue, fun, characters with personality, constant smooth motion, openings that hook in the first
  frame, bold word-by-word captions, real logos at full quality, both 9:16 and 16:9.
- Rejects: silent mood pieces ("boring"), cramped framing, anything that looks like a glitch (snaps, things passing
  through each other), small or wrong logos, static shots, tiny captions.
- Character casting for AI rivals: ChatGPT rushes ahead without a brief and gets it wrong fast (Codex-like); Grok is
  loud and "edgy"; Blender is a gruff craftsman; Claude reads, plans, checks, and gets it right, politely.

## 9. Projects
| Project | What | State |
|---|---|---|
| `no-shortcuts` | Claude spec ad, AI logos as desk-toy characters, 65 s + outro | current; v3 in both aspects |
| `claude-made` | "Being Made" (rejected as boring), research on the code-film genre, logo art | reference |
| `claude-3am` | "Whatever It Takes" v1–v5, mascots at 3 AM | delivered; stakeholders disliked the token story |
| `hotline` | Valid Creative Emergency Hotline episodes | delivered |
| `valid-iterations`, `office-tour`, `_office_map` | Iterations launch film; the Valid office set | delivered / reusable |
Open after the current film: a high-quality "how it was made" proof video for `no-shortcuts` (Arda asked for it).
