#!/bin/zsh
# Generate one still (cast photo, location or continuity-board frame).
# usage: still.sh <dir> <name> [reference-image ...]     prompt is read from <dir>/<name>.txt
# env:   IMAGE_MODEL (default nano_banana_pro)  ASPECT (default 9:16)  RES (default 2k)
[ "$1" = "-h" -o $# -lt 2 ] && { sed -n 2,4p $0; exit 0; }
d=$1; name=$2; shift 2; a=()
for i in "$@"; do a+=(--image $i); done
[ -f $d/$name.png ] && { echo "$name exists, not regenerated"; exit 0; }
higgsfield generate create ${IMAGE_MODEL:-nano_banana_pro} --aspect_ratio ${ASPECT:-9:16} --resolution ${RES:-2k} "${a[@]}" --prompt "$(cat $d/$name.txt)" --wait < /dev/null > $d/$name.log 2>&1
u=$(grep -o 'https://[^ ]*png' $d/$name.log | tail -1)
[ -n "$u" ] && curl -s --max-time 300 -o $d/$name.png "$u" && sips -Z 900 -s format jpeg $d/$name.png --out $d/${name}_s.jpg >/dev/null && { echo "$name ok"; exit 0; }
echo "$name FAIL (not retried; a content filter refusal needs a different prompt or reference)"; tail -c 300 $d/$name.log; exit 1
