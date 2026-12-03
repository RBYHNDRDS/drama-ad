#!/bin/zsh
# Generate one dialogue clip, download it and transcribe it with word timestamps.
# usage: gen_clip.sh <dir> <clip> <seconds> [--image f ...] [--audio f ...]   prompt is read from <dir>/<clip>.txt
# env:   VIDEO_MODEL (default magi_2)  ASPECT (default 9:16)  LANG_CODE (default en, for whisper)
# No automatic retry: after a failure, check `higgsfield generate list --video --json` first,
# because a failed request may still have produced and charged a job.
[ "$1" = "-h" -o $# -lt 3 ] && { sed -n 2,6p $0; exit 0; }
d=$1; c=$2; s=$3; shift 3
[ -f $d/$c.mp4 ] && { echo "$c exists, not regenerated"; exit 0; }
higgsfield generate create ${VIDEO_MODEL:-magi_2} --aspect_ratio ${ASPECT:-9:16} --duration $s "$@" --prompt "$(cat $d/$c.txt)" --wait --wait-timeout 25m </dev/null > $d/$c.log 2>&1
u=$(grep -oE 'https://[^ "]+mp4' $d/$c.log | tail -1)
[ -n "$u" ] && curl -s --max-time 300 -o $d/$c.mp4 "$u" && echo "$c ok $(ffprobe -v error -show_entries format=duration -of csv=p=0 $d/$c.mp4)" || { echo "$c FAIL: check the job list before retrying"; tail -c 400 $d/$c.log; exit 1; }
whisper $d/$c.mp4 --model medium --language ${LANG_CODE:-en} --word_timestamps True --output_format json --output_dir $d --fp16 False >/dev/null 2>&1
python3 -c "
import json,sys
for s in json.load(open(sys.argv[1]))['segments']: print(sys.argv[2],round(s['start'],2),round(s['end'],2),s['text'])" $d/$c.json $c
