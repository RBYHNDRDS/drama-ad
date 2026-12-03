# Drama ad SOP: AI soap-style video ads, independent of the video model

This document is written for any capable LLM agent that can run shell commands. Nothing in it depends on one vendor's assistant or on one video model. "The user" is the person who briefs and approves the ad. Talk to the user in the user's language; write image and video prompts in English.

It records what worked and what failed on two finished ads:

- **Ad A** (Nov 2026): Dutch, 7.5 minutes, 10 scenes, black screen method on Seedance 2.5.
- **Ad B** (27 Nov to 3 Dec 2026): British English, 6 min 41, 5 scenes, 25 clips plus 2 extra hooks, native dialogue on Magi2.

## How this SOP is built

- **This file** holds everything that stays the same whichever model makes the picture: the brief, the rules, the order of work, the approvals, the edit, the delivery.
- **`engines/`** holds one file per production method. An engine file says how to turn an approved script line into an approved clip with one model, with its limits, prices, prompt pattern, failure modes and scripts.

| Engine file | Method | Use when |
|---|---|---|
| `engines/native-dialogue.md` | The video model speaks the lines itself from the prompt (used: Magi2) | The model produces correct speech with lipsync in the target language. Default since Nov 2026 |
| `engines/black-screen.md` | TTS audio on a black video, video-edit model films mouths to it (used: Seedance 2.5 + Fish Audio) | You need full control of the voice performance, or the model cannot speak the language well |

**Switching model later** means: run the acceptance test in section 4, then write or update one engine file. Sections 1 to 3 and 5 to 10 of this file do not change.

## 1. What you are making

A long (1 to 8 minutes) fictional scene series in the style of a TV soap, 9:16, in which the product only appears late. Characters speak dialogue on camera. All picture is AI-generated. The ad is delivered in several versions: one per hook, each with and without burned-in subtitles.

## 2. Hard rules (all engines)

Every rule here was learned from a rejected version or wasted credits.

1. **Money.** Quote the cost before every paid generation and get the user's approval for that batch. An approval covers that batch only. Take prices from the live quote, never from this document.
2. **Board before video.** For every scene, make one still per camera setup and get it approved before generating video. Skipping this cost 240 credits on ad B (characters changed position between clips, wrong eyelines).
3. **One retake without asking, then stop.** After one failed retake of a clip, show the user what is wrong and what the next attempt costs.
4. **Cut before you regenerate.** A bad moment inside a good clip (props falling unnaturally, a long silence, a dead beat) is removed in the edit for free.
5. **Never resubmit after an API error without checking.** A failed or timed-out request may still have produced and charged a job. Read the job list and the transaction list first; download the finished job instead of paying twice.
6. **Never tell a checker the expected sentence.** Give speech-to-text the audio only and compare with the script afterwards.
7. **Stills prove positions, not motion or sound.** Say plainly what you could not judge (voice match, lip movement, how a cut feels) and ask the user to judge exactly that.
8. **Never slow down, speed up or stretch video** to fit a line. Fix sync by moving audio, trimming, or regenerating.
9. **Cast stays attractive.** Soap-actor looks, groomed, light makeup. "Realistic" applies to lighting and setting. A deliberate "before" look (tired, dull clothes) is a story choice the user approves on the character photo.
10. **Product rules come from the brief.** Allowed claims, forbidden claims, when the product appears, what the pack really looks like. Check every script line, on-screen text and subtitle against them, including lines the user did not mention. When the user cuts a claim, search the whole script for the same claim.
11. **The product must look like the real product.** Use real product photos as references (front, in a hand, side view) and describe its true shape and thickness in every prompt that shows it.
12. **All text inside the 4:5 safezone.** On 1080x1920 keep subtitles and on-screen text between y=285 and y=1635. Check by drawing that box on sample frames.
13. **Background sound never drops out.** Lay one continuous, soft ambience bed per location under the whole ad.
14. **Report failures as failures.** Name the clips or lines you know are weak when you send a version.
15. **Clean up.** No process of yours may be left running. Give every ffmpeg call a timeout.

## 3. The brief

Get these from the user or the client's own files, not from memory:

- Script or concept, language and accent, target length ("as long as the text needs" is a valid answer).
- Cast list: role, age, relation, one line of look per character, and any before/after change.
- Claims table: allowed claims with exact wording, forbidden claims and words.
- Product photos: front, held in a hand, side view. Product visibility rules.
- On-screen text wanted or not, end card or not, music or not, subtitles burned in or not.
- Number of hooks and what they must be about.
- Credit budget, and whether the account is shared.
- Delivery: folder, file naming, versions, and the client's documentation page.

Write the script as numbered clips grouped per scene: clip id, scene, picture, lines per speaker. Keep clip ids stable. Estimate seconds per clip from the word count (2.6 words per second, plus 0.5 s lead, 0.45 s per speaker change, 0.8 s tail) and multiply by the engine's price for a first budget. `scripts/native/plan_clips.py` does this.

## 4. Choosing or switching the engine: acceptance test

Before committing a budget to a model that has not been used for a drama ad, spend one short test clip (two speakers, about 10 seconds, in the target language and accent) and answer:

1. Does the model speak the prompt's lines word for word (check with speech-to-text)?
2. Is the accent right and are the lips in sync, by the user's ear and eye?
3. Can it hold a face from a reference photo across two shots?
4. Can it hold a voice from an audio reference across two clips?
5. Clip length limits, reference limits, resolution, price per second from the quote.

| Result | Engine |
|---|---|
| 1 to 4 pass | `native-dialogue.md` |
| Picture and faces pass, speech or accent fails | `black-screen.md` with a separate TTS |
| Faces fail | Do not use this model for drama |

Record the answers at the top of the engine file (model, date, price, limits). The first comparison for a new model is always cost per finished second including retakes, not the list price.

## 5. Order of work

Work one scene at a time and finish it before starting the next. Each numbered step ends with something the user sees and approves.

1. **Plan.** Clip table with seconds and cost per scene. Approval: the plan and the budget.
2. **Cast and locations.** One portrait per character per look, one wide photo per location, product reference photos. Approval: every face and location. Fix looks here, it is the cheapest place.
3. **Continuity board per scene.** One still per camera setup, derived from one master still of the scene so room, positions, clothes and props match. Use over-the-shoulder singles to lock eyelines. Fix the screen direction (who stands left, who right) and keep it for the whole scene. Approval: the board.
4. **Video per scene** with the chosen engine. Start with the first block of the scene; when the user approves it, continue.
5. **Check every clip yourself** before showing it: transcript against script, contact sheet at one frame per second, product shape, eyelines, who speaks.
6. **Scene block.** Join the clips of the scene, send it, say what you could not judge. Approval: the scene.
7. **Rough cut.** All scenes in order, no text. The user answers with timestamps.
8. **Edit round.** Shorten pauses, cut claims and dead shots, add ambience (section 6).
9. **Subtitles and text** (section 7).
10. **Hooks** (section 8).
11. **Delivery** (section 9).

## 6. Edit

- **Pauses and cuts.** Measure speech starts and ends with word timestamps, cut on frame boundaries, add 40 to 70 ms audio fades at every cut, and transcribe the result around each cut to prove no word was clipped. `scripts/native/cut_list.py` removes a list of intervals this way.
- **Removing a claim.** Cut at the pause before the clause; end the subtitle sentence there.
- **Ambience.** Generated clips have a very low and uneven noise floor between lines (about -48 dB), which reads as "no background sound". Generate one 10 to 20 second ambience per location, loop it with crossfades, and mix it about 18 dB under the voices (mean about -37 dB) under the whole ad, with half-second crossfades where the location changes. Measure the floor before and after.
- **Frame rate.** Join at the clips' own frame rate (check with ffprobe). Never overwrite a version; number them.

## 7. Subtitles and on-screen text

- Subtitle text comes from the script, not from speech-to-text. Align the script words to the word timestamps and report any script words that have no match (they show cuts or misreads). `scripts/native/subs_align.py` does this and writes an ASS file.
- Lines of at most 26 characters, bold white with black outline, bottom of the text at about y=1380 on 1080x1920. Where the product is held in the lower half, lower the line to about y=1540 but stay inside the safezone.
- Ask before adding on-screen text beyond subtitles. On ad B the user removed every top text except a time jump ("Later that afternoon...").
- Keep a text-free version of every cut; the user will ask for it.

## 8. Hooks

- A hook is a new opening clip of 5 to 8 seconds with its own picture, placed before the body. The body's own opening is hook 1.
- The hook must be about the juiciest conflict of the story and must cut straight into the body's first line. Write the hook, then check the cut: who is where, what the next line is.
- Keep the product and its category out of the hook when the brief is unaware-stage.
- Show the text and one still per hook before generating video.
- Give the hook the same ambience bed and subtitle style; shift the body's subtitles by the hook length.

## 9. Delivery

1. Final versions: one per hook, with subtitles; the same set without subtitles in one subfolder.
2. Upload files to the folder the user names. Large files exceed connector limits; use a file-sync tool already configured on the machine. Upload into a new subfolder one file at a time, or create the folder first: parallel uploads created three folders with the same name.
3. Compare checksums after upload.
4. Follow the names the user gives files in the destination; do not rename back.
5. Documentation page: if the client keeps a script page per ad, copy the structure of their most recent comparable page instead of inventing one. A typical form is a table with one row per speaker turn, the hooks as the first rows, the script in each language the team reads, an editor note saying who speaks and where, and a link to the delivery folder. Ask about house rules (for example no ellipses in script cells, or columns reserved for the team's feedback).

## 10. Budget planning (observed)

| Ad | Engine | Finished length | Credits | Per finished second |
|---|---|---|---|---|
| Ad A | Black screen, Seedance 2.5 at 720p | 7 min 34 | about 500 per finished minute before reshoots, plus 25 to 40 percent reshoots | about 10 to 12 |
| Ad B | Native dialogue, Magi2 at 1080p | 6 min 41 plus two 7 s hooks | about 1,468 in total, of which about 240 wasted before the board rule | about 3.5 |

Plan 40 percent on top of the list price for retakes and boards. Stop and tell the user as soon as the balance cannot cover the next approved batch. On a shared account, read the whole transaction list before saying what was charged.

## 11. Project layout

```
project/
  clips.py / clips.json     the script as clips (source of truth)
  photos/                   cast, locations, product references
  board/                    continuity stills and board sheets per scene
  s1/ s2/ ...               prompts, clips, transcripts, scene blocks
  hooks/                    hook clips
  ambience/                 ambience beds
  final/                    rough cuts, subtitle files, final versions
```

Keep rejected versions in a subfolder (`rejected/`) instead of deleting them.
