#!/bin/bash
# Copy the freshly built single-file viewer to the repository root, where GitHub Pages serves it.
# Usage: bash source/tools/publish_site.sh   (after `npx vite build` in source/viewer, or after finalize.sh)
set -e
SRC=$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)
REPO=$(cd "$SRC/.." && pwd)
cp "$SRC/viewer/dist/index.html" "$REPO/index.html"
ls -la "$REPO/index.html"
