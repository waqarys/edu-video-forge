#!/usr/bin/env bash
# Render the Two Sum sample lesson end to end (macOS / Linux; Windows: scripts\render_sample.ps1).
set -euo pipefail
cd "$(dirname "$0")/.."
uv sync --extra studio --extra asr
uv run pytest -q
uv run edu-video-forge all courses/dsa-java/lessons/two-sum --brand practical_guide "$@"
ls -la work/dsa-java/two-sum/export
