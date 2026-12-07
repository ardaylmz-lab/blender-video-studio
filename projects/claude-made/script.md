# "Being Made" — a spec ad for Claude, by Valid

Status: script for Arda's approval (2026-12-07). Supersedes "Whatever It Takes" (rejected: the story was about Claude running out of tokens).

## The idea in one line
A small orange agent is built, note by note, in front of us. She wants somewhere to go, then she wants company.
At the end the camera pulls back through the screen and we see the conversation that made her: this whole film, as plain-language notes and the code Claude wrote back.

## Why this one (decided by debate between four research lanes, 2026-12-07)
- All four lanes chose it over "Unmade" (the film peels itself down to one message) and "No Crew" (empty crew chairs that end up reading CLAUDE).
  "Unmade" is process with no character: take the end card off and nothing has happened to anyone (the Coca-Cola / Toys"R"Us failure).
  "No Crew" is the "technology replaces people" picture (Apple "Crush!", Google "Dear Sydney") and hits the Blender community's sore spot after Anthropic joined the Development Fund.
- "Made with code, no video model" is no longer news on its own (crowded genre, Nov-Dec 2026). What other code films cannot copy: a character people care about, and a real, checkable log of how it was made.
- Precedents: Apple "Misunderstood" (the film inside the ad was made with the product; the reveal reframes everything), Apple "Three Minutes" (story first, "Shot on iPhone X" at the end), Volvo "Epic Split" (the camera pull-back is the reveal; a dry factual end line).
- The only conflict is not a Claude weakness: she is alone at the edge of an unfinished world, and the answer is more of what Claude does.

## Rules this script keeps
- Every note and every line of code on screen is real: Arda types these notes into the production session for real, and the thread shown is that session, verbatim (real timestamps, real code). If a line is not real, it does not go on screen.
- Never say: "made without AI", "Claude made this alone", "first", "replaces animators". Voices/music are AI audio and the credits say so.
- Claude logo unaltered. "Rendered in Blender" only as a small credit, never a lockup with the Claude logo. No "Keep thinking" (Anthropic's campaign line on an unsolicited spec reads as endorsement).
- Labelled: "A spec ad by Valid. Not commissioned by Anthropic."
- No dialogue and no voice-over: the notes and Claude's replies are the only words. Picture, sound design and music carry it.

## Beat sheet (24 fps; about 37 s of film + 6 s of cards)
| Time | Beat | Picture | On screen (words) | Sound |
|---|---|---|---|---|
| 0:00-0:03 | Hook, already in motion | Dark void. Bevelled orange boxes snapping into a body in mid-air, one by one, mechanical, never morphing. Camera already arcing round her. | Above her, a typed note: `a small orange agent. alone on a desk. 3 AM.` Below it Claude's reply streaming as real Python (the line that builds her). | A clack per box. |
| 0:03-0:06 | Alive | She lands on nothing, blinks, looks down at herself, then up at the words. | (the note stays, fading) | A tiny landing thump. Music: one soft note. |
| 0:06-0:11 | A place | She takes a step; desk planks slide in under each foot as she runs. A lamp swings in and lights up warm; keyboard, mug and monitor drop into place on the beat. Camera tracks her run. | Note: `give her somewhere to go. make it warm.` | Pizzicato strings start; each object lands on a beat. |
| 0:11-0:15 | The catch | Mid-run she starts to shake (her pose jumping frame to frame). She stops, confused. Claude's reply pops up; she steadies at once and glances at the camera, relieved. | Note: `she's shaking.` Reply: `Found it: a random value changed between render machines. Fixed.` | The music stutters with her, then snaps back into time. |
| 0:15-0:20 | The edge | She runs on and reaches the edge of the desk. Past it the world is unfinished: grey wireframe, no light. She sits down on the edge, small. | (no words) | Music drops to a single held note. |
| 0:20-0:27 | A team | Beside her, three more agents build block by block (the professor, the cool one, the captain; his cap lands last with a clack). They look at each other, then all four turn to the camera together under the warm lamp: the best frame of the film. | Note: `she needs a team.` | The theme returns, fuller. |
| 0:27-0:32 | Reveal | The camera pulls back through the monitor glass. For under a second the picture drops through its layers (textures, grey clay, wireframe, code) and comes out the other side: the real chat thread, scrolling. | The thread: every note above with Claude's replies and code, real timestamps. | Music swells; keyboard ambience under it. |
| 0:32-0:37 | Let it land | The thread scrolls up to its first message. | `Every frame rendered from code Claude wrote.` | Music resolves. |
| 0:37-0:40 | Brand | Cream card, official Claude logo (vector, unaltered), gently scaling. | — | Last chord. |
| 0:40-0:43 | Label and credits | Petrol card. | `A spec ad by Valid. Not commissioned by Anthropic.` Small: `Direction: Arda (Valid), in plain language · Code, 3D, animation: Claude · Voices and music: ElevenLabs (AI audio) · Rendered in Blender` | Silence. |

## Where it lands
- Reveal at 0:27 of 0:37 (about 74 %), with 5-6 s after it. The viewer has seen notes from the first second, so the reveal is not "it was made with Claude", it is "that thread is this exact film".
- "Wait, Claude can do this?" lives in three places: the boxes building her (0:00), the catch (0:11, the human saw the shaking, Claude found a cause no one could see by looking), and the pull-back (0:27).

## The catch beat, and why it is phrased this way
Three lanes wanted Claude to flag the shaking itself ("Frame 212: she's jittering. Fixed."). That is not what happened: Arda saw the shaking and said so; Claude found the cause (a per-process random value made four render machines disagree on every frame) and fixed it. The script shows it as it happened, which is still the strongest beat: a person describes what they see in plain words, Claude finds the invisible reason in the code.

## Open for Arda
1. The notes: his real notes are in Turkish. Option A: type the production notes in English (the thread is then real and in English). Option B: keep them in Turkish with small English subtitles (more authentic, "plain language" stays true). Default: A.
2. Length: about 43 s with cards. A 30 s cut drops 0:03-0:06 and shortens the edge beat.
3. A 60-90 s "how it was made" companion (real counts, the before/after of the shaking fix) to publish next to it; this is what settled "fake" accusations around other code films.

## Production notes
- Reuses: the four mascots (`studio/mascot.py`), the night desk set, the Claude-style UI (`projects/claude-3am/screens/app.html`), sound pipeline, subtitles not needed.
- New: box-by-box assembly animation, set pieces arriving on beats, an unfinished wireframe edge, a render-layer drop (texture -> clay -> wireframe -> code) during the pull-back, the scrolling real thread as a screen state.
- The shaking in 0:11 is reproduced on purpose for 2 s (the same per-process phase bug), then fixed on screen.
</content>
</invoke>
<invoke name="Bash">
<parameter name="command">cd /home/user/blender-video-studio && S=/tmp/claude-0/-home-user-blender-video-studio/281a95ab-21bb-5a6d-b3d9-0ccc66d21998/scratchpad && mkdir -p projects/claude-made/research && cp $S/brief_made_by_claude.md $S/debate_round1.md projects/claude-made/research/ && python3 - <<'EOF'
p='projects/claude-made/research/brief_made_by_claude.md'; s=open(p).read()
a='- Claude reviews its own renders as images, finds and fixes its own bugs (examples: a per-process random seed made characters\n  jitter on every frame; a camera rotation wrapped and spun 358 degrees in a single frame; both found and fixed by Claude).'
assert a in s
s=s.replace(a,'- Claude reviews its own renders as images and fixes bugs. Correction (2026-12-07): the two best-known bugs were SEEN by Arda\n  ("the characters look like they are shaking"; "something like a filter at second 32"); Claude found the hidden causes\n  (a per-process random value; a camera rotation that wrapped 358 degrees in one frame) and fixed them.')
open(p,'w').write(s)
p='notes.md'; s=open(p).read()
add='''## New Claude spec ad direction: "Being Made" (2026-12-07)
- Stakeholders rejected "Whatever It Takes": an ad meant to praise Claude spent its story on Claude running out of tokens.
- Arda's new angle: the film is the proof (made with no AI video model; Claude drove Blender). Asked for deep research, 3-4 agents, a debate on hook/body/structure/CTA, then a script. No flattery; a story that ends in "wait, Claude can do this?"
- Four lanes (tech/AI ad craft, audience and honest claims, demonstration/reveal story craft, copywriter concepts), then one debate round. All four chose "Being Made" (`projects/claude-made/script.md`); research and debate brief in `projects/claude-made/research/`.
- Findings worth keeping: code-made Claude films are a crowded genre by Dec 2026, so "no video model" alone is not news; sceptics believe real logs, counts and before/after fixes; Blender community reacts badly to "replaces artists"; Blender logo only as a small credit; never reuse Anthropic's "Keep thinking" on a spec; label "Not commissioned by Anthropic".
- My error, corrected: the research brief said Claude found the shaking and the camera spin itself; Arda saw both, Claude found the causes. Three agents built on the wrong fact; the script uses the true version.

'''
i=s.index('## Open\n'); s=s[:i]+add+s[i:]
open(p,'w').write(s)
EOF
git add -A && git -c user.name="Claude" -c user.email="noreply@anthropic.com" commit -q -m "Claude spec ad: research, debate and new script \"Being Made\"

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01RjFD3RAJJifhodLwbx1z8i" && git push -q origin main; git log --oneline | head -1