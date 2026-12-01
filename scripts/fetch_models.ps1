# Download local models once on Windows. Safe to re-run; never deletes caches.
#   powershell -ExecutionPolicy Bypass -File scripts\fetch_models.ps1 [-Whisper small.en]
#  * Kokoro-82M onnx files into $env:KOKORO_DIR (default %USERPROFILE%\.cache\edu-video-forge\kokoro)
#  * optional faster-whisper model for own-voice / camera alignment (Hugging Face cache)
param([string]$Whisper = "")
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
$kd = if ($env:KOKORO_DIR) { $env:KOKORO_DIR } else { Join-Path $env:USERPROFILE ".cache\edu-video-forge\kokoro" }
New-Item -ItemType Directory -Force -Path $kd | Out-Null
$base = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"
foreach ($f in @("kokoro-v1.0.onnx", "voices-v1.0.bin")) {
    $dst = Join-Path $kd $f
    if (-not (Test-Path $dst)) {
        Write-Host "downloading $f ..."
        Invoke-WebRequest -Uri "$base/$f" -OutFile $dst -UseBasicParsing
    }
}
if ($Whisper) {
    uv run python -c "from faster_whisper import WhisperModel; WhisperModel('$Whisper', device='cpu', compute_type='int8'); print('whisper ready')"
}
Write-Host "models ready ($kd)"
