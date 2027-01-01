#!/usr/bin/env bash
# edu-video-forge run helper for macOS / Linux.
#   ./run.sh setup | doctor | new-lesson <course> <id> --title "..." | render <lesson> | manual <lesson>
#   ./run.sh assist <lesson> | gallery [subject] | ypp <lesson> | capcut <lesson> | demo | test
set -uo pipefail
cd "$(dirname "$0")"

have() { command -v "$1" >/dev/null 2>&1; }

need_uv() {
  if ! have uv; then
    echo "uv is not installed. Install it:  curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
  fi
}

usage() { sed -n '2,4p' "$0" | sed 's/^# \{0,1\}//'; }

cmd="${1:-help}"; shift || true
case "$cmd" in
  setup)
    need_uv
    uv sync --extra studio --extra asr || exit 1
    echo "Setup done. Next: ./run.sh doctor"
    ;;
  doctor)
    need_uv
    fail=0
    for t in ffmpeg ffprobe; do
      if have $t; then echo "ok    $t"; else echo "MISS  $t  -> install ffmpeg (macOS: brew install ffmpeg, Linux: sudo apt install ffmpeg)"; fail=1; fi
    done
    if have pdftoppm || have soffice || have libreoffice; then echo "ok    PDF slides (pdftoppm or LibreOffice)"
    else echo "warn  PDF/PPTX slides need poppler (pdftoppm) or LibreOffice (macOS: brew install poppler; Linux: sudo apt install poppler-utils libreoffice)"; fi
    if have soffice || have libreoffice; then echo "ok    LibreOffice (PPTX slides)"; else echo "warn  LibreOffice not found: export PPTX to PDF yourself, or install LibreOffice"; fi
    if fc-list 2>/dev/null | grep -i devanagari >/dev/null || ls ~/Library/Fonts /Library/Fonts 2>/dev/null | grep -qi -e devanagari -e kohinoor; then
      echo "ok    Devanagari font"
    else echo "warn  no Devanagari font found: install Noto Sans Devanagari (Linux: sudo apt install fonts-noto-core)"; fi
    if have blender || [ -x /Applications/Blender.app/Contents/MacOS/Blender ]; then echo "ok    Blender"; else echo "info  Blender not found (optional, only for 3D scenes)"; fi
    uv run evf engines || fail=1
    exit $fail
    ;;
  new-lesson) need_uv; uv run evf new-lesson "$@" ;;
  render)     need_uv; uv run evf all "$@" ;;
  manual)     need_uv; uv run evf manual "$@" ;;
  assist)     need_uv; uv run evf assist "$@" ;;
  gallery)    need_uv; if [ $# -gt 0 ] && [[ "$1" != -* ]]; then s="$1"; shift; uv run evf manim gallery --subject "$s" "$@"; else uv run evf manim gallery "$@"; fi ;;
  ypp)        need_uv; uv run evf ypp "$@" ;;
  capcut)     need_uv; uv run evf capcut export "$@" ;;
  demo)
    need_uv
    M=courses/manual-demos/lessons/maths-carrying-manual
    R=courses/manual-demos/lessons/marathi-kana-matra-assist
    if [ ! -f "$M/voice/lines/s01_L01.wav" ]; then
      if have espeak-ng; then uv run python courses/manual-demos/make_placeholders.py || exit 1
      else echo "Placeholder voice files are missing and espeak-ng is not installed (Linux: sudo apt install espeak-ng, macOS: brew install espeak-ng)."; exit 1; fi
    fi
    uv run evf manual "$M" "$@" && uv run evf assist "$R" "$@"
    ;;
  test) need_uv; uv run pytest -q "$@" ;;
  help|-h|--help) usage ;;
  *) echo "unknown command: $cmd"; usage; exit 2 ;;
esac
