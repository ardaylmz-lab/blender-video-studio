---
name: make-film
description: Make or revise a code-rendered 3D film in this repo (Blender headless, ElevenLabs audio, GPU box render, post). Use for any request to create, change, re-render or fix a video here, including Valid videos and the Claude spec ads.
---

# Make a film in the Blender Video Studio

Before anything else read `docs/PLAYBOOK.md` (method, gates, GPU boxes, brand rules), `CLAUDE.md` (hard rules) and the
newest sections of `notes.md` (what Arda last said). For a Valid video also read `docs/valid-video-logic.md`.

## Order of work
1. Script → send to Arda → wait for his approval or his own edit. Implement his text verbatim.
2. `script.json` → `python3 scripts/tts_lines.py projects/<p>` → transcribe each line and compare with the text.
3. `film.py` from the `projects/no-shortcuts/film.py` template: BEATS around the lines, `pose()`, `cam_spec()`.
4. `--dump timeline.json`, then `--check` for every aspect ratio until it prints `CHECKS OK`.
5. `--preset tiny --probe 1` and **look at every frame** (Read the PNG). Fix the largest visible problem first.
6. Rent a GPU box, run one self-contained job (`scripts/box/run_two_aspects_job.sh`), poll the upload, stop the box.
7. `post.py` (captions, outro, end card, mix). Look at a contact sheet of the result, measure loudness, list the captions.
8. Send the files. Report in Turkish: what was checked, what could not be (audio), and the credits spent.
9. Update `notes.md`, commit, push.

## Never
- AI video or image generation. EEVEE for lookdev on this machine. `hash()` or unseeded randomness in a film script.
- Arda's name on screen. A logo upscaled or soft. The `tiny` preset shown to Arda. A box left running.
- Claiming something about a picture that was not looked at.
