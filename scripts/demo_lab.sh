#!/usr/bin/env bash
# Third Angle Demo Lab: a local page that walks one seed through generate, 3D view, drawings,
# certificate, gates, fault injection and (optionally) a live model call. Local only (127.0.0.1).
set -euo pipefail
cd "$(dirname "$0")/.."
[ -d .venv ] || { echo "no .venv: run  uv venv .venv -p 3.11 && uv pip install -e '.[dev,demo]'" >&2; exit 1; }
. .venv/bin/activate
exec python -m demo --port "${1:-8765}"
