#!/bin/bash
# One-time setup for a fresh Claude Code session on the our-kitchen repository.
# Run from anywhere:  bash source/tools/setup.sh
# - links the repo's source/ folder to /home/user/reno3d (every script uses that path)
# - installs the viewer + glTF tooling (npm)
# - optional (only needed to rebuild/re-bake the 3D scene): Blender 4.5 LTS + the CC0 textures/models
set -e
SRC=$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)
if [ "$(readlink -f /home/user/reno3d 2>/dev/null)" != "$SRC" ]; then
  [ -e /home/user/reno3d ] && mv /home/user/reno3d "/home/user/reno3d.old.$(date +%s)"
  ln -s "$SRC" /home/user/reno3d
fi
cd "$SRC/viewer" && npm ci --no-audit --no-fund >/dev/null && echo "viewer deps ok"
cd "$SRC/tools" && npm ci --no-audit --no-fund >/dev/null && echo "gltf-transform ok"
if [ "$1" = "--full" ]; then
  if [ ! -x "$SRC/tools/blender-4.5.18-linux-x64/blender" ]; then
    curl -sSL -o "$SRC/tools/blender.tar.xz" https://download.blender.org/release/Blender4.5/blender-4.5.18-linux-x64.tar.xz
    tar -xf "$SRC/tools/blender.tar.xz" -C "$SRC/tools" && rm "$SRC/tools/blender.tar.xz"
  fi
  echo "blender ok"
  mkdir -p "$SRC/assets"/{acg,ph,hdri,thumbs}
  python3 "$SRC/tools/fetch_assets.py" | tail -1
fi
echo "setup done ($SRC)"
