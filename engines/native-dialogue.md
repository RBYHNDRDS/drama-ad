# Engine: native dialogue (the video model speaks the lines)

Read `../SOP.md` first. This file only covers step 4 of its order of work: turning an approved board and script into approved clips.

## Model record

| Field | Value |
|---|---|
| Model | Magi2 (`magi_2`) through the `higgsfield` CLI |
| Tested | 27 Nov to 3 Dec 2026, British English, ad B of the SOP |
| Price | 2.5 credits per second (quote of 27 Nov 2026) |
| Clip length | 4 to 30 seconds |
| Resolution | 1080p only, 9:16, 25 fps |
| Audio | Native, with lipsync and ambience |
| References | Up to 10 images, up to 5 audio clips of 2 to 30 s, video references. A start image cannot be combined with reference media |
| Stills | Nano Banana Pro, 2 credits per 2K still |
| Ambience | Mirelo text to audio, 0.25 credits per second |

When you switch to another speaking model, copy this file, fill the table from the acceptance test in SOP section 4, and re-check every line under "What went wrong".

## What worked

- **Speech from the prompt alone.** In all 27 dialogue clips the transcript matched the script word for word. No separate TTS was needed.
- **Accent by instruction.** "They speak natural British English with a neutral southern English accent" was enough.
- **Voice consistency by audio reference.** Cut 5 to 15 seconds of clean speech per character from the first approved clip and pass it as an audio reference in every later clip. Say in the prompt that the reference is only for how the voice sounds.
- **Voice-over.** The model lays an off-screen voice over b-roll when the prompt says nobody on screen speaks and all mouths stay closed.
- **Several shots in one clip.** Shot timings in the prompt ("Shot 1 (0 to 6 seconds)") are followed closely when each shot points at its own board still.

## Prompt pattern

One prompt per clip, in this order:

1. One line saying what it is: "A filmed television drama scene with spoken British English dialogue."
2. Which reference image is the staging of which shot: "Image 4 is the exact staging of shot 1."
3. Per shot: timing, "exactly as image N", who is in frame, what they do, the tone, and the line in double quotes.
4. Characters: one sentence per person with the image number and look.
5. Location and fixed screen direction: who is left and looks right, who is right and looks left. "They look at each other, never into the camera."
6. Speech rules: language and accent, "exact lip sync", "only the person who has the line speaks and moves the lips".
7. Look and sound: "natural British television drama look, handheld camera with slight movement. Audio: only the spoken dialogue and soft room tone. No music. No subtitles, no text, no logos."
8. Product block when the product is in frame (true shape, thickness, artwork, "never a box").
9. Voice reference block: "Audio 1 is X's voice. Use the audio reference only for how the voice sounds; the words spoken are only the lines written in this prompt."

For a clip without speech, say so at the start and again at the end.

## Clip planning

- Seconds per clip: words divided by 2.6, plus 0.5 s lead, 0.45 s per speaker change, 0.8 s tail, rounded up, minimum 4.
- Keep one clip to one camera setup or at most three shots. Long monologues of 20 to 28 seconds in one shot worked.
- Quick two-person exchanges of three or four lines in one clip worked when each shot had its own board still.

## What went wrong, and the fix

| Problem | Fix |
|---|---|
| Characters stood somewhere else in every clip; wrong eyelines | Continuity board per scene, over-the-shoulder singles, fixed screen direction, "exactly as image N" |
| Location came out dirty and run-down | Say the room is clean and bright in the location photo and regenerate it before any video |
| Props behaved unnaturally (basket put down, bottles falling) | Cut the moment in the edit; do not stage tricky physics |
| Product rendered as a box, then as a stiff board, then too thick | Real product photos as references (front, in hand, side view) plus the shape block in every prompt |
| Wrong product variant colours leaked from a reference | Use references of the right variant only; say which artwork never to use |
| Two characters too close, gaze read as inappropriate, clothes dirty again | Shoot that line as a single of the speaker with no reference of the other person |
| Clip starts or ends with seconds of silence | Trim in the edit |
| Mouth slightly open during a voice-over | Say "closed-mouth smile"; check face crops over time |
| Extra arm or person in a mirror | Avoid mirrors facing the camera, or say what the mirror shows |
| Image filter refused children in swimwear, also as a reference | Dress them in T-shirts and shorts with towels; do not use the refused image as a reference |
| API outage: requests failed but jobs were made and charged | Check the job list and download the finished jobs (SOP rule 5) |
| Speech-to-text invented words on a silent clip | Check the log probability and the loudness curve before believing a transcript of silence |

## Scripts

All in `../scripts/native/`. Run each with `-h`.

| Script | Purpose |
|---|---|
| `plan_clips.py` | Seconds and credits per clip from a clips file and a price per second |
| `still.sh` | Generate one board or cast still from a prompt file and reference images |
| `gen_clip.sh` | Generate one clip from a prompt file and references, download it, transcribe it |
| `cut_list.py` | Remove a list of time intervals from a video with audio fades at each cut |
| `subs_align.py` | Align script text to word timestamps and write an ASS subtitle file inside the 4:5 safezone |

`gen_clip.sh` does not retry on its own. After any failure, look at the job list before running it again.

## Checks per clip

1. Transcript against the script (the script is not given to the transcriber).
2. Contact sheet at one frame per second: right person per shot, positions as on the board, product shape, nothing extra in frame.
3. For voice-over clips: face crops at two frames per second to see the mouth stays closed.
4. Tell the user what only they can judge: whether the voice matches earlier clips, lip movement, and how cuts feel.
