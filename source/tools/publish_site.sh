#!/bin/bash
# Copy the freshly built single-file viewer to the repository root, where GitHub Pages serves it,
# together with version.json (an open page compares it with its own build id and reloads itself when it changes).
# Usage: bash source/tools/publish_site.sh   (after `npx vite build` in source/viewer, or after finalize.sh)
set -e
SRC=$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)
REPO=$(cd "$SRC/.." && pwd)
cp "$SRC/viewer/dist/index.html" "$REPO/index.html"
cp "$SRC/viewer/dist/version.json" "$REPO/version.json"
ls -la "$REPO/index.html"; cat "$REPO/version.json"
