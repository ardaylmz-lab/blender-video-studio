# Brief: a Claude spec ad whose subject is how it was made

## The ask (client: Arda, AI Creative Technologist at Valid, a creative agency)
Make a 30-45 s spec ad that praises Claude intelligently. New angle: the film itself is the proof.
It was made with no AI video model at all: Claude wrote code that drove Blender (open-source 3D software) and built,
animated, lit and rendered every frame. The film should tell a story that moves forward logically and ends with viewers thinking
"wait, Claude can do THIS?" or "look at Claude". No cheap flattery, no hype adjectives, no "Claude is amazing" lines.
He may add the Blender logo. He wants hook, body, structure and CTA argued over and decided, not guessed.

## Why the previous script was rejected
"Whatever It Takes": four orange agent mascots climb out of a monitor at 3 AM, usage meter at 97%, one agent sacrifices
himself so the task finishes within the token budget, the others cry. Stakeholders disliked it: an ad meant to praise Claude
spent its story on Claude running out of tokens, i.e. on a limitation. Lesson: the conflict must not be a Claude weakness.
Earlier lessons from the same client: do not hang a punchline on jargon the picture never showed; the first frame must
already be the hook (no slow establishing push-in); every shot keeps moving (camera always travelling, 1.5-2.5 s shots).

## True production facts (any claim in the film must stay inside these)
- Pipeline: plain-language brief in a chat -> Claude (Claude Code, cloud session) writes Python that drives Blender 5.2 headless
  -> Cycles path tracing on rented GPUs (4x RTX PRO 6000, about 3-6 s per 1080p frame) -> ffmpeg. No human ever opened Blender.
- No AI image or video generation anywhere. Every pixel comes from a 3D renderer driven by code Claude wrote.
- Not "Claude alone": a human creative director (Arda) gave the brief and notes in plain language. Voices, sound effects and
  music were generated with ElevenLabs (AI audio). Screen UIs were HTML rendered by a headless browser, then mapped onto 3D screens.
- Claude reviews its own renders as images and fixes bugs. Correction (2026-12-07): the two best-known bugs were SEEN by Arda
  ("the characters look like they are shaking"; "something like a filter at second 32"); Claude found the hidden causes
  (a per-process random value; a camera rotation that wrapped 358 degrees in one frame) and fixed them.
- Scale so far: 6 days, 38 commits, about 4,200 lines of code (a 1,750-line reusable 3D library + film scripts),
  three short films, the latest 1,143 frames in 21 shots. Characters are built from about 20 bevelled boxes each.
  The client's real office was rebuilt as a 3D set from two phone videos (37 tagged zones).
- Assets that exist and can be reused: four orange block mascots ("agents": a plain lead, a professor with glasses and
  mortarboard, a cool one with pixel shades and top hat, a captain with moustache and sailor cap); a night-time home desk set;
  a Claude-style app UI on a monitor; the Valid office set; the official Claude logo (vector); end card "A spec ad by Valid".
- Delivery: 1920x1080, 24 fps, English voice-over/dialogue, subtitles in Source Serif 4, ends on Claude logo + line.

## Hard constraints
- No AI video generation; no claims that are not true (do not say "no AI was used", do not say "Claude did it alone",
  do not invent numbers). It is a spec ad (unsolicited, not commissioned by Anthropic): label as such.
- Must be buildable with the pipeline above in a few days (simple block characters, sets, UI screens, camera moves, text).
</content>
</invoke>
