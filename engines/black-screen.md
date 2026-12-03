# Engine: black screen (TTS audio, video-edit model films the mouths)

Read `../SOP.md` first: it holds the rules and order of work that apply to every engine. This file is the full method as used on ad A of the SOP (Seedance 2.5 video-edit plus Fish Audio, Nov 2026). Its scripts are in `../scripts/` and its file formats in `../examples/`. Where this file and `../SOP.md` overlap, `../SOP.md` leads for the general rules and this file leads for anything specific to the black screen method (audio first, lipsync measurement and fixes).

This document is written for any capable LLM agent that can run shell commands. Nothing in it depends on one vendor's assistant. Where it says "the user", it means the person who briefs and approves the ad. Talk to the user in the user's language; write image and video prompts in English.

It records what worked and what failed while making a 7.5 minute Dutch drama ad (10 scenes, 140 lines, 6 characters). Follow it in order. Every rule in "Hard rules" was learned from a rejected version or wasted credits.

## 1. What you are making

A long (1 to 8 minutes) fictional scene series in the style of a TV soap, 9:16, in which the product only appears late. Characters speak dialogue on camera. All picture is AI-generated; all voices are TTS.

**The black screen method**

1. Generate each dialogue line with a TTS voice (one fixed voice per character).
2. Put the lines of one clip on a black video, with pauses between them.
3. Give that black video plus reference photos to a video model in video-edit mode. It replaces the black with filmed shots whose mouths follow the audio. Generate WITHOUT audio.
4. Lay the approved TTS lines back under the silent clip, shift each line onto the real mouth movement, add subtitles and soft room tone.

The model's lipsync is approximate. Most of the work is step 4 and getting the user's verdict per line.

## 2. What you need

| Capability | What was used | Notes |
|---|---|---|
| Shell with `python3`, `ffmpeg`, `ffprobe` | macOS | All scripts are standard library plus ffmpeg |
| Video model with video-edit and image references | Seedance 2.5 through the `higgsfield` CLI | 8.5 credits per second at 720p on 3 Dec 2026 (7.5 in Nov 2026), clips of 4 to 15 s, up to 4 reference images, output is about 0.29 s shorter than requested. Prices change: always take the number from the quote, never from this table |
| Image model with reference images | Nano Banana Pro through the same CLI | 2 credits per 2K image |
| TTS with acting ability and stable voice ids | Fish Audio, model `drama-3` | Any TTS works; the scripts only need audio files or URLs |
| Speech-to-text for checking | local Whisper (`whisper` executable) | Optional but strongly advised |
| `uv` for throwaway Python environments | mediapipe, numpy, Pillow | Only for mouth tracking, lag measurement and hook overlays |

If you use another video model, change `model` in the scene file and re-check the cost and length limits before promising a budget.

## 3. Hard rules

1. **Money.** Quote the exact cost before every paid generation and get the user's approval for that amount. Run with a hard cap (`make_clips.py --go --cap N`). An approval covers that batch only.
2. **Audio first.** The user hears and approves the audio of a scene before any picture is generated for it. Regenerating a voice line is cheap; regenerating picture is not.
3. **Never tell a checker the expected sentence.** When you ask Whisper or any model to verify a line, give it the audio only and compare afterwards.
4. **Never slow down, speed up or stretch video to fit a line.** Keep clips at natural speed. Fix sync by moving audio, trimming video, or regenerating. (Slowing shots made 17 of 26 lines drift in one scene.)
5. **The user's eye decides lipsync.** Your measurements propose; they do not approve. Never label a line "good" from a measurement. Report it as "measured, needs your eye".
6. **Do not guess the direction of a sync fix.** "The mouth is too late" has been used for both directions. If one shift did not fix it, send labelled A/B/C variants (`variants.py`) and let the user pick.
7. **Never make an approved line worse.** If the user said a line was fine or "almost", do not re-time it from a measurement. Change only the lines that were flagged. If a fix is rejected, put the line back exactly as it was.
8. **Cast stays attractive.** Soap-actor looks, groomed, light makeup. "Realistic" applies to lighting and setting only.
9. **Product rules come from the brief.** Allowed claims, forbidden words, when the product may appear, whether the pack may be held in moving picture: collect these before writing a line and check every script change against them.
10. **Background sound is soft and fits the location.** Never forget it; never let it compete with voices.
11. **Report failures as failures.** If a line cannot be fixed without a reshoot, say so and give the price. Do not send a version you already know is wrong without saying which lines are wrong.
12. **Clean up.** No process of yours may be left running. Never combine ffmpeg `-shortest` with an unbounded `apad`; that never ends. Give every ffmpeg call a timeout.

## 4. Before you start: the brief

Get these from the user or the client's own source files, not from memory:

- Concept, target length, language, how the story opens and where the product enters (as a percentage of runtime).
- Cast list with role, age and relation; one line of look per character.
- Claims table: allowed claims with exact wording, forbidden claims and words.
- Product visibility rules (for example: no pack held in moving picture, pack only as a still on the end card).
- Packshot file for the end card, end card text, offer.
- Hook texts (three variants) or the instruction to write them.
- Credit budget and whether the account is shared with other people.
- Delivery: where files go, which variants (with hook, without hook, without subtitles), and any documentation page the client expects.

Write the script as numbered lines grouped per scene, each scene with a heading (place, time) and a short stage direction. Keep the line numbers stable; when a line is removed, leave the gap.

## 5. Workflow per scene

Work one scene at a time and finish it before starting the next.

**Step 1. Voices.** Pick one voice per character and let the user choose between two or three samples for new characters. Record the voice ids in the project notes.

**Step 2. Generate and check the audio.**
- One TTS call per line. Short acting directions in brackets can help, but some voices speak them aloud or add a laugh; listen for that.
- `tts_cut.py` trims, levels and transcribes each line and builds a preview of the whole scene.
- Compare the transcript with the script yourself. Re-record lines where a word is unclear. Single words and names transcribe unreliably; flag them for the user instead of re-recording forever.
- Send the preview with the list of doubtful lines and the cost estimate for picture (seconds times the per-second price, plus photos).

**Step 3. Reference photos.** Only after the audio is approved.
- One clean portrait per character in the exact wardrobe of the scene, one wide photo of the room that shows where everyone sits or stands, plus special states (lights off, end image).
- Reference photos leak everything they contain. A party hat, a torch in a hand or a cardigan in the reference will show up in the clip even when the prompt forbids it. Make a clean reference first.
- Use wardrobe to prevent impossible effects. Example: only one character's blouse had to glow under UV, so the other character was given a blue sweater instead of a white blouse.
- Look at every photo before using it. Check hands, object size (a "small sheet" came out as A5), and who holds what.

**Step 4. Plan the clips** in a scene file (`examples/scene.example.json`).
- **Most reliable: one person, one line, one continuous shot.** These came out right nearly every time.
- **Least reliable: several short lines by two people in one clip.** The model drifts (shots start 1 to 2 s late), lets the wrong person mouth a line, compresses the last line, or returns a wide shot. Use multi-line clips only for quick exchanges and accept that you will fix cues by hand.
- Long lines (over about 5 s): give them their own clip.
- Add a silent end shot only where the story needs it.
- Optional scene file keys: `language` (spoken language named in the prompt) and `eye_line` (replaces the default rule that nobody looks into the camera).
- The scene file must fit the audio; `make_clips.py` refuses a clip whose lines do not fit and tells you the minimum length.

**Step 5. Quote, approve, generate.**
- `make_clips.py scene.json` prints the cost per clip and the total without generating.
- After approval: `make_clips.py scene.json --go --cap <approved total>`.
- Upload errors are not charged and are retried. Other errors (for example HTTP 503) may still have produced and charged a job: the script looks the job up before retrying. If you generate by hand, check the job list before you retry.
- On a shared account, read the whole transaction list, not the first lines, before you say what was or was not charged.

**Step 6. Look at every clip** (contact sheet at 1 frame per second) before measuring: right person per shot, one person per shot, no black lead-in, wardrobe and props right, no stray objects.

**Step 7. Measure.**
- `mouth.py` tracks mouth opening per frame; `runs.py` lists shot boundaries and mouth runs against the speech cues; `lag.py` gives the lag at which mouth and voice correlate best (`--window 1.6` when a clip seems offset by more than half a second).
- Mouth tracking fails or lies when a second face is in frame, when the face is small or looking down. In those cases look at face crops yourself.
- A line where the mouth run is much shorter or longer than the audio cannot be fixed by shifting.

**Step 8. Assemble** with `edit.py` (`plan.json` for order and cues, `edit.json` for shifts, speakers, subtitle text, ambience). Subtitles stay inside the frame and wrap at 24 characters.

**Step 9. Send the scene with a table of all lines**: line number, speaker, text, shift applied, and an honest label (good / reasonable / weak / doubt, with the reason). Name the lines you already know are wrong. The user answers with line numbers.

**Step 10. Fix only the flagged lines**, in this order of preference:

| Problem | Fix |
|---|---|
| Mouth starts before or after the voice | Shift that line's audio |
| Voice already starts at the first frame and still needs to be earlier | Trim the head of the shot |
| Mouth keeps moving after the line, or moves again | Cut the shot right after the line |
| Shot starts with a laugh or pause before speaking | Trim the head, or place the audio on the second mouth movement |
| Mouth movement shorter than the line | Cut the shot at a pause in the sentence and let the rest of the audio run over the next shot (L-cut); insert a second or two of the listener if needed |
| Wrong person mouths the line, wide shot, mouth never moves, mouth pauses do not match the sentence | Reshoot that one line as a single-person clip; quote it first |
| Unwanted object at the edge or top of frame | Crop in (accept slightly softer picture) |

When the direction or amount is unclear, build `variants.py` with three positions and ask which letter is right.

## 6. Sound

- Voice level: lines are normalised to about -18 dB mean; set per-speaker gain or EQ in `edit.json` (`gains`).
- Room tone per location, very soft (around -39 dB in pauses). Loop it; fade in and out per scene.
- Generated ambience usually has swells; flatten it (compressor or dynamic normaliser) before use.

## 7. Final assembly and delivery

1. Build every scene once more without subtitles (`edit.py --nosubs`) if a dubbing or clean version is wanted, and confirm the audio is identical to the approved scene.
2. Hook overlays (`overlay.py`): small, at most two lines, starting below the top 14 percent of the frame, visible for the first 3 seconds. Always deliver one variant with no hook. When the user sends a screenshot as an example, copy its layout only, never its wording. Scene files must not contain a baked-in hook.
3. End card: packshot still with slow zoom, product name, offer, 3 seconds.
4. `final.py` joins everything with the concat filter and renders each variant.
5. `sync_check.py` proves the join did not shift sound against picture. If the user still sees sync problems, they were already in a scene file: ask for timestamps and fix them in the scene.
6. Deliver to the place the user named. Large files often exceed connector upload limits; use a file-sync tool that is already configured on the machine.
7. If the client keeps a script page per ad (for example a database with one row per line: original, English, editor note), copy the structure of the most recent comparable page instead of inventing one.

## 8. Budget planning (observed)

- One minute of finished scene cost about 500 credits at 720p before reshoots (at 7.5 credits per second; scale with the current price).
- Plan 25 to 40 percent on top for reshoots. Scenes with many short two-person exchanges need the most.
- A full rewrite of a scene's staging costs the whole scene again. Agree on staging (who talks to whom, no direct-to-camera switch at the end of a drama) before generating.
- Stop and tell the user as soon as the balance cannot cover the next approved batch.

## 9. Scripts

All in `scripts/`. Run each with `-h` for options.

| Script | Purpose |
|---|---|
| `tts_cut.py` | Trim, level and transcribe TTS lines; build a scene preview |
| `photo.py` | Quote and generate a reference photo |
| `make_clips.py` | Build black clips and prompts, quote, enforce the cap, generate |
| `mouth.py` | Track mouth opening per frame |
| `runs.py` | Shot boundaries and mouth runs against speech cues |
| `lag.py` | Best lag between voice and mouth per line |
| `edit.py` | Assemble a scene: clips, shifted lines, subtitles, room tone |
| `variants.py` | A/B/C comparison of audio positions for one line |
| `overlay.py` | Hook overlay image |
| `final.py` | Join scenes and render variants |
| `sync_check.py` | Check sound and picture offsets after the join |

## 10. Project layout

```
project/
  script.md            numbered lines per scene, cast, claims table
  fish/<scene>/        raw<n>.mp3, l<n>.wav   (or any audio dir name)
  <scene>/             scene.json, reference photos, *_black.mp4, clips,
                       plan.json, edit.json, mouth.json
  sfx/                 room tones
  <scene>-v<N>.mp4     approved scene versions (never overwrite a version)
  final/               overlays, end card, final.json
```

Keep originals of every clip you trim (`A_orig.mp4`) and every plan or edit file you replace.
