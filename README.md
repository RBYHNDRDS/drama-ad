# drama-ad

An agent skill and standard operating procedure for making long, soap-style AI video ads: fictional scenes with spoken dialogue, 9:16, 1 to 8 minutes, delivered with several hooks and with or without burned-in subtitles.

The procedure does not depend on one video model. The steps, rules and approvals stay the same; only one "engine" file changes when you switch model.

## See it work

<p align="center">
  <a href="assets/demo.mp4?raw=1">
    <img src="assets/demo.gif" alt="Animated walkthrough: plan the clips and the cost, lock the continuity board, generate and check every clip with a swappable engine, then edit, subtitle inside the 4:5 safezone and deliver one file per hook" width="100%" />
  </a>
</p>

<p align="center"><sub>Real workflow, with stills and clips from a finished ad. Click the animation for the higher-quality MP4.</sub></p>

The walkthrough shows the order of work: every scene is planned and quoted first, the board is approved before any video is made, each clip is checked against the script, and the final edit is delivered once per hook, with and without subtitles.

## What it makes

<p align="center">
  <a href="assets/example.mp4?raw=1">
    <img src="assets/example.gif" alt="The first 15 seconds of a finished drama ad: a hook clip of a woman on the phone at a beach club, cutting straight into the opening scene on a boardwalk, with burned-in subtitles" width="300" />
  </a>
</p>

<p align="center"><sub>The first 15 seconds of an ad made with this procedure: a hook clip, then the opening scene. Picture, voices and lipsync are generated. Click for the MP4 with sound.</sub></p>

## What is in here

| Path | What it is |
|---|---|
| `SKILL.md` | Entry file for agents that load skills (Claude Code and compatible tools) |
| `SOP.md` | The procedure: brief, hard rules, order of work, edit, subtitles, hooks, delivery, budget |
| `engines/native-dialogue.md` | The video model speaks the lines itself (tested with Magi2) |
| `engines/black-screen.md` | TTS audio on a black video, a video-edit model films the mouths (tested with Seedance 2.5 and Fish Audio) |
| `scripts/native/` | Planning, stills, clips, cutting and subtitles for the native dialogue engine |
| `scripts/` | Audio preparation, clip generation, lipsync measurement and assembly for the black screen engine |
| `examples/` | File formats for the black screen scripts |

## Install

Copy or clone this folder into the skills directory of your agent, for example:

```bash
git clone https://github.com/RBYHNDRDS/drama-ad ~/.claude/skills/drama-ad
```

Then ask the agent to make a drama ad, or point any LLM agent that can run shell commands at `SOP.md`.

## Requirements

- `python3`, `ffmpeg`, `ffprobe`
- A speech-to-text tool with word timestamps (the scripts call the `whisper` executable)
- A video model and an image model. The scripts call the `higgsfield` CLI; set `VIDEO_MODEL` and `IMAGE_MODEL` to use other models on it, or adapt the two generation wrappers for another provider
- For the black screen engine: any TTS that returns audio files, and `uv` for the mouth-tracking scripts

No API keys are stored in this repository. Each tool reads its own credentials from its own login or environment.

## Switching to another model

`SOP.md` section 4 has a five-question acceptance test on one short test clip. Its result tells you which engine to use; record the model's price and limits at the top of that engine file.

## Notes

Prices and limits in the engine files are observations from late 2026 and will change. Always take the price from a live quote.

## License

MIT. See `LICENSE`.
