# edu-video-forge run helper for Windows PowerShell.
#   .\run.ps1 setup | doctor | new-lesson <course> <id> --title "..." | render <lesson> | manual <lesson>
#   .\run.ps1 assist <lesson> | gallery [subject] | ypp <lesson> | capcut <lesson> | demo | test
param([Parameter(Position = 0)][string]$Command = "help",
      [Parameter(Position = 1, ValueFromRemainingArguments = $true)][string[]]$Rest)
Set-Location -Path $PSScriptRoot
$ErrorActionPreference = "Continue"

function Have($name) { return [bool](Get-Command $name -ErrorAction SilentlyContinue) }
function HaveLibreOffice {
  return (Have "soffice") -or (Test-Path "C:\Program Files\LibreOffice\program\soffice.exe")
}
function NeedUv {
  if (-not (Have "uv")) {
    Write-Host "uv is not installed. Install it:  winget install --id astral-sh.uv -e   (then open a new terminal)"
    exit 1
  }
}
function Usage {
  Write-Host "usage: .\run.ps1 setup | doctor | new-lesson <course> <id> --title ... | render <lesson> | manual <lesson>"
  Write-Host "       .\run.ps1 assist <lesson> | gallery [subject] | ypp <lesson> | capcut <lesson> | demo | test"
}

switch ($Command) {
  "setup" {
    NeedUv
    uv sync --extra studio --extra asr
    Write-Host "Setup done. Next: .\run.ps1 doctor"
  }
  "doctor" {
    NeedUv
    $fail = 0
    foreach ($t in @("ffmpeg", "ffprobe")) {
      if (Have $t) { Write-Host "ok    $t" } else { Write-Host "MISS  $t  -> winget install --id Gyan.FFmpeg -e"; $fail = 1 }
    }
    if ((Have "pdftoppm") -or (HaveLibreOffice)) { Write-Host "ok    PDF slides (pdftoppm or LibreOffice)" }
    else { Write-Host "warn  PDF slides: install LibreOffice (winget install --id TheDocumentFoundation.LibreOffice -e) or export slides as PNG" }
    if (HaveLibreOffice) { Write-Host "ok    LibreOffice (PPTX slides)" } else { Write-Host "warn  LibreOffice not found: export PPTX to PDF yourself" }
    $fonts = @("$env:WINDIR\Fonts\Nirmala.ttc", "$env:WINDIR\Fonts\NotoSansDevanagari-Regular.ttf", "$env:LOCALAPPDATA\Microsoft\Windows\Fonts\NotoSansDevanagari-Regular.ttf")
    if ($fonts | Where-Object { Test-Path $_ }) { Write-Host "ok    Devanagari font (Nirmala UI or Noto Sans Devanagari)" }
    else { Write-Host "warn  no Devanagari font found: install Noto Sans Devanagari from Google Fonts" }
    if ((Have "blender") -or (Test-Path "C:\Program Files\Blender Foundation")) { Write-Host "ok    Blender" } else { Write-Host "info  Blender not found (optional, only for 3D scenes)" }
    uv run evf engines
    exit $fail
  }
  "new-lesson" { NeedUv; uv run evf new-lesson @Rest }
  "render"     { NeedUv; uv run evf all @Rest }
  "manual"     { NeedUv; uv run evf manual @Rest }
  "assist"     { NeedUv; uv run evf assist @Rest }
  "gallery" {
    NeedUv
    if ($Rest.Count -gt 0 -and -not $Rest[0].StartsWith("-")) {
      $s = $Rest[0]; $more = @($Rest | Select-Object -Skip 1)
      uv run evf manim gallery --subject $s @more
    } else { uv run evf manim gallery @Rest }
  }
  "ypp"    { NeedUv; uv run evf ypp @Rest }
  "capcut" { NeedUv; uv run evf capcut export @Rest }
  "demo" {
    NeedUv
    $m = "courses\manual-demos\lessons\maths-carrying-manual"
    $r = "courses\manual-demos\lessons\marathi-kana-matra-assist"
    if (-not (Test-Path "$m\voice\lines\s01_L01.wav")) {
      if (Have "espeak-ng") { uv run python courses\manual-demos\make_placeholders.py }
      else { Write-Host "Placeholder voice files are missing. Record your own voice files, or install espeak-ng to regenerate the placeholders."; exit 1 }
    }
    uv run evf manual $m @Rest
    if ($LASTEXITCODE -eq 0) { uv run evf assist $r @Rest }
  }
  "test" { NeedUv; uv run pytest -q @Rest }
  default { if ($Command -ne "help") { Write-Host "unknown command: $Command" }; Usage; if ($Command -ne "help") { exit 2 } }
}
