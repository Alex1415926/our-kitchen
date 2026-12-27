#!/bin/bash
# usage: finalize.sh <bake dir with scene.glb>   (lightmap EXRs are read from out/)
set -e
R=/home/user/reno3d; BL=$R/tools/blender-4.5.18-linux-x64/blender; DIR=${1:-$R/out/final2}
G="LM_FLOOR LM_SHELL LM_KITCHEN LM_MISC LM_EXT LM_FURN"
for g in $G; do
  $BL -b --factory-startup -noaudio --python $R/tools/denoise.py -- $R/out/lm_$g.exr $R/out/lm_$g.npy 2>&1 | grep DENOISED
done
python3 $R/tools/encode_lm.py $G
node $R/tools/splitthin.mjs $DIR/scene.glb $DIR/scene_split.glb 0.13
$R/tools/optimize.sh $DIR/scene_split.glb $DIR/scene_opt.glb
cp $DIR/scene_opt.glb $R/viewer/src/assets/scene.glb
cd $R/viewer && npx vite build 2>&1 | grep index.html
mkdir -p $R/deliverable && cp $R/viewer/dist/index.html "$R/deliverable/our-new-kitchen.html" && ls -la $R/deliverable
