#!/bin/bash
set -e
cd /home/user/reno3d/tools
IN=$1; OUT=$2; S=$(mktemp -d)
npx gltf-transform resize "$IN" $S/o1.glb --width 512 --height 512 >/dev/null
npx gltf-transform webp $S/o1.glb $S/o2.glb --quality 78 >/dev/null
npx gltf-transform meshopt $S/o2.glb "$OUT" --level medium --quantize-texcoord 16 --quantize-position 16 >/dev/null 2>&1
ls -la "$IN" "$OUT"
