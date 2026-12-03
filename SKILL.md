---
name: drama-ad
description: Make an AI soap-style drama video ad with any video model. Covers the brief, cast and continuity board, per-scene video, edit, ambience, subtitles in the 4:5 safezone, hooks, delivery and the script page. Two engines, native dialogue (Magi2) and black screen (TTS plus video-edit lipsync), and an acceptance test for switching to a new model. Use when asked to make, continue, re-edit or fix a drama ad or a soap-style AI ad, or to move the drama-ad workflow to another model. Works with any LLM agent that can run shell commands.
---

# Drama ad

Read `SOP.md` in this folder and follow it in order. It is self-contained, does not assume a particular assistant, and does not depend on one video model.

- Rules that may never be broken: SOP section 2.
- Order of work and approvals: SOP section 5.
- Which production method to use, and how to switch model: SOP section 4, then one file in `engines/`.
  - `engines/native-dialogue.md`: the video model speaks the lines (Magi2). Default.
  - `engines/black-screen.md`: TTS audio on black video, video-edit lipsync (Seedance 2.5 plus Fish Audio).
- Scripts: `scripts/` for the black screen engine, `scripts/native/` for native dialogue (run any with `-h`); file formats: `examples/`.

If your environment has subagents, hand bulk work (transcript checks, frame sheets, measurements) to a cheaper model and keep the decisions, prompts and everything shown to the user yourself.
