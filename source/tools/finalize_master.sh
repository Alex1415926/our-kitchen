#!/bin/bash
# Master bedroom: denoise + encode its lightmaps, split thin faces, optimise, and build the viewer.
# usage: bash tools/finalize_master.sh   (after build_master.py bake=1 out=/home/user/reno3d/out/master/final/scene.glb)
set -e
R=/home/user/reno3d; BL=$R/tools/blender-4.5.18-linux-x64/blender; D=$R/out/master; V=$R/viewer/src/assets/master
G="LM_M_SHELL LM_M_FIT LM_M_EXT LM_M_OUT LM_M_GROUND"
for g in $G; do
  $BL -b --factory-startup -noaudio --python $R/tools/denoise.py -- $D/lm_$g.exr $D/lm_$g.npy 2>&1 | grep DENOISED
done
mkdir -p $V/lm
LM_SRC=$D LM_OUT=$V/lm LM_WB=LM_M_SHELL LM_WBP=1.0 python3 $R/tools/encode_lm.py $G
node $R/tools/splitthin.mjs $D/final/scene.glb $D/final/scene_split.glb 0.13 LM_M_SHELL,LM_M_FIT,LM_M_EXT,LM_M_OUT,LM_M_GROUND islands
$R/tools/optimize.sh $D/final/scene_split.glb $D/final/scene_opt.glb
cp $D/final/scene_opt.glb $V/scene.glb
cd $R/viewer && npx vite build 2>&1 | grep index.html
