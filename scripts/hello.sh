#!/usr/bin/env bash
# Phase 0 smoke test: one command renders the hello scene in every engine and prints timings.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/projects/_hello/renders"; mkdir -p "$OUT"
for e in CYCLES BLENDER_EEVEE BLENDER_WORKBENCH; do
  blender --background --factory-startup --python "$ROOT/projects/_hello/hello.py" -- \
    --engine "$e" --out "$OUT/hello_$e.png" "$@" 2>&1 | grep HELLO_RESULT || { echo "FAILED $e"; exit 1; }
done
