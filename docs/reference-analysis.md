# Reference re-analysis (2026-12-01)

Re-extracted from the two files Arda uploaded (`references/film.mp4`, `references/reel.mp4`, not in git).
Contact sheets: `references/frames/{film,reel}/sheet_*.jpg`, stills in `references/frames/film/stills/`, reel screen crops in `references/frames/reel/crops.jpg`.
Method: film 1 fps sheets + ffmpeg scene detection (threshold 0.25 at 640 px) + 1920 px stills; reel 2 fps sheets + crops of the laptop-screen area.
Audio was not analysed. This file checks `docs/HANDOFF.md` section 2.6 against the frames; where they differ, this file wins.

## Film ("The Fable of Clawd") — 3840x2160, 24 fps, 138.7 s, 3328 frames

Confirmed from frames: 48 cuts / 49 shots; bookended story; chat UI as story device; box hero + egg sidekick + toy truck;
camera at character height; very shallow DOF; warm window key with plant/blind shadow patterns; time-of-day arc; restrained serif titles; flat off-white end card.

Measured, new:
- **Beat grid.** Shot lengths cluster at 48, 53, 58, 62, 67, 72, 77 frames (median 58 = 2.4 s). Cut times sit on a 0.2 s lattice with a constant ~0.1 s offset.
  That is a 4.8-frame half-beat: **~150 bpm at 24 fps, cuts on half-beats, typical shot = 5 to 8 beats**. (Inferred from cut spacing only.)
  Exceptions: 12.6 s opening hold (303 f), 6 s hold at 70–76 s (144 f), 4.4 s holds on emotional beats, two 3-frame flash cuts.
- **Shot count per location is high.** Each location gets 3–6 framings (wide, medium, close, insert) before moving on. ~12 locations in 139 s.
- **Screen shots are not flat.** The UI is filmed like an object: tilted, shallow DOF so only a band of text is sharp, light sweeping across the panel, slight dutch angle.
  The handoff's "razor sharp" is true only inside the focal band.
- **The crossing is staged in three steps:** voxels assemble *inside* the UI viewport with a progress bar (16–19 s), then a wide of the laptop shows blocks leaving the screen (20 s),
  then blocks pile up on the keyboard and resolve into the smooth hero (21–22 s). The hero is voxel-built first, then swaps to the clean beveled model.
- **Hero model, exactly:** wide box body, four short box legs, two side stubs (arms), eyes are dark recessed rectangles. Matte coral, tiny bevel, no texture.
  Sells because of the floor: glossy surfaces give a coral contact reflection; dust motes float in the key light; background is large soft bokeh.
- **Emotion is posing:** body tilt, squash on landing, tumble with motion blur (36 s), lean toward the sidekick. Eyes never change shape much on the hero; the sidekick's eyes glow and narrow.
- **Environment cost is the real cost.** Truck, airliner, suitcases with zips and leather tag, house exterior with siding, pavers, planters, workshop with pegboard/3D printer/clutter.
  These are not primitives. Hero simplicity is what frees the budget for this. For us: a multi-location film is mostly an environment-building problem.
- **Lens language:** macro/toy look = close focus, wide aperture, foreground object out of focus in most shots (mug, pot, truck wheel), whip pans with full-frame blur as transitions (36 s, 80–81 s).
- **Grade:** warm, low contrast in shadows (lifted blacks), highlights roll off softly, mild bloom on practicals and windows. Coral is the most saturated thing in frame except the blue door/truck accents.
- One fade through black at ~94 s (into the luggage hold).

## Reel — 720x1280, 30 fps, 30 s (phone filming a laptop)

Confirmed: one desk set (beige CRT, keyboard, lamp, mug, plant, phone, SKILL.MD paper, sticky note), hard orange sunset through blinds,
flat-grey "before" (9.5–10.5 s), fake app + XP bar to LEVEL UP, chat bubbles leaving the screen, in-scene word-by-word captions with an accent word, 3D "SKILL" CTA.

Measured, new / corrections:
- **The animation itself is 16:9.** It plays landscape on the laptop; only the phone recording is 9:16. "Reel mode = 9:16 native" is our product decision, not something this reference shows.
- Scene detection is useless here (phone footage); by eye there are roughly 20–24 distinct framings in ~29 s, so ~1.2–1.5 s each, most of them joined by fast moves rather than hard cuts.
- Look details: volumetric light shafts and visible dust/sparkle particles; strong bloom on lamp bulb and CRT; deep near-black shadows with orange highlights (high contrast, unlike the film);
  striped blind shadows on every surface; chromatic RGB-split glitch on the word BLENDER.
- Camera-viewfinder overlay at 22–24 s: corner brackets, REC dot, "24mm f/2.8 1/60" readout, then chrome 3D labels CAMERA / LIGHT / MOTION / SOUND placed in the scene.
- Captions: bold sans, white with one yellow accent word, two lines, upper third, each word popping in on the voiceover.
- The "before" version uses the same props under flat grey light with a striped wall and no DOF: a ready-made template for our lookdev A/B test.
- Insert on the feature phone with a red backdrop (11–12 s): a different colour world for one beat.

## What this changes for the build
1. `timeline.json` needs a half-beat grid (bpm, offset) and shots expressed in beats; default film tempo ~150 bpm, shots 5–8 beats.
2. Screens need two things: a sharp emissive UI texture, and being lit and shot as a physical object (tilt, DOF, glare sweep).
3. The hero recipe is fixed and cheap; effort goes to floors (gloss + contact reflection), foreground blur objects, dust, and dense near-camera set dressing.
4. Two distinct grades to offer as styles: `soft-warm-daylight` (film) and `hard-sunset-blinds` (reel, with volumetrics and bloom).
5. Reel mode aspect is a choice: ask Arda whether 9:16 native is wanted or 16:9.
