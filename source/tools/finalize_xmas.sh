#!/bin/bash
# Kitchen, Christmas version: denoise + encode its lightmaps, split thin faces, optimise, and build the viewer.
# usage: bash tools/finalize_xmas.sh   (after build.py xmas=1 furn=1 bake=1 lmdir=/home/user/reno3d/out/xmas out=/home/user/reno3d/out/xmas/final/scene.glb)
set -e
R=/home/user/reno3d; BL=$R/tools/blender-4.5.18-linux-x64/blender; D=$R/out/xmas; V=$R/viewer/src/assets/xmas
G="LM_FLOOR LM_SHELL LM_KITCHEN LM_MISC LM_EXT LM_FURN"
for g in $G; do
  $BL -b --factory-startup -noaudio --python $R/tools/denoise.py -- $D/lm_$g.exr $D/lm_$g.npy 2>&1 | grep DENOISED
done
mkdir -p $V/lm
LM_SRC=$D LM_OUT=$V/lm LM_WB=LM_SHELL python3 $R/tools/encode_lm.py $G
node $R/tools/splitthin.mjs $D/final/scene.glb $D/final/scene_split.glb 0.13
$R/tools/optimize.sh $D/final/scene_split.glb $D/final/scene_opt.glb
cp $D/final/scene_opt.glb $V/scene.glb
cd $R/viewer && npx vite build 2>&1 | grep index.html
