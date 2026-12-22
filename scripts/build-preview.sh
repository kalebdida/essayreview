#!/usr/bin/env bash
# Builds a static, backend-free preview for GitHub Pages: the front page and the example reviews.
# Usage: scripts/build-preview.sh [base-path] [output-dir]
#   base-path   URL prefix the site is served under (default /marginai)
#   output-dir  where the static files are written (default ./preview-out)
set -euo pipefail
BASE="${1:-/marginai}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$(mkdir -p "${2:-$ROOT/preview-out}" && cd "${2:-$ROOT/preview-out}" && pwd)"
WORK="$ROOT/frontend/.preview-build"   # inside frontend/ so node_modules resolves normally
rm -rf "$WORK"; mkdir -p "$WORK"
trap 'rm -rf "$WORK"' EXIT

# Copy the frontend without build artefacts, then keep only the front page and the examples.
tar -C "$ROOT/frontend" --exclude=./node_modules --exclude=./.next --exclude=./test-results --exclude=./out --exclude=./.preview-build --exclude=./e2e --exclude=./tsconfig.tsbuildinfo -cf - . | tar -C "$WORK" -xf -
find "$WORK/src/app" -mindepth 1 -maxdepth 1 -type d ! -name example -exec rm -rf {} +
# The preview isn't the app, so it can't be installed as one. Its icon has to include the base path.
rm -f "$WORK/src/app/manifest.ts" "$WORK/public/sw.js" "$WORK/public/offline.html" "$WORK/public/icon-maskable-512.png"
sed -i.bak "s|\"/icon-192.png\"|\"$BASE/icon-192.png\"|g" "$WORK/src/app/layout.tsx" && rm -f "$WORK/src/app/layout.tsx.bak"
cat > "$WORK/next.config.ts" <<CFG
import type { NextConfig } from "next";
const config: NextConfig = { output: "export", basePath: "$BASE", trailingSlash: true, images: { unoptimized: true }, turbopack: { root: "$ROOT/frontend" } };
export default config;
CFG

(cd "$WORK" && NEXT_PUBLIC_PREVIEW=1 npx next build)
rm -rf "$OUT"/* && cp -r "$WORK/out/." "$OUT/"
touch "$OUT/.nojekyll"   # let GitHub Pages serve the _next/ folder
echo "Preview written to $OUT (served under $BASE)"
