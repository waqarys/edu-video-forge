# Render the Two Sum sample lesson end to end on the Windows laptop (tests first).
#   powershell -ExecutionPolicy Bypass -File scripts\render_sample.ps1 [-Quality 1080p] [-Remote]
param([string]$Quality = "1080p", [switch]$Remote)
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
uv run pytest -q
$extra = @()
if ($Remote) { $extra += @("--blender-backend", "auto") }
uv run edu-video-forge all courses\dsa-java\lessons\two-sum --quality $Quality --brand practical_guide @extra
explorer.exe work\dsa-java\two-sum\export
