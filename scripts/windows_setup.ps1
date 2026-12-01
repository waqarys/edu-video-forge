<#
edu-video-forge one-time setup on the Windows laptop (RTX 3050, OBS + MiKTeX already installed). Safe to re-run.

  powershell -ExecutionPolicy Bypass -File scripts\windows_setup.ps1
  powershell -ExecutionPolicy Bypass -File scripts\windows_setup.ps1 -KokoroCuda -WhisperCuda

Installs (winget first, Chocolatey as fallback; already-installed packages are skipped):
  ffmpeg (with NVENC), Blender, OBS Studio, Eclipse Temurin JDK 21, Git, uv (+ Python 3.12 via uv),
  Geist / Geist Mono / Inter fonts (per-user, no admin), Kokoro model files, project deps (uv sync).
Detects (does not install): MiKTeX, NVIDIA driver / CUDA, CapCut, DaVinci Resolve, IntelliJ, Anaconda.
Ends with `edu-video-forge doctor`.
#>
param(
    [switch]$KokoroCuda,     # swap onnxruntime -> onnxruntime-gpu so Kokoro runs on the RTX GPU
    [switch]$WhisperCuda,    # pip cuBLAS + cuDNN 9 wheels so faster-whisper runs on CUDA (own/camera alignment)
    [switch]$SkipApps,       # only Python deps / fonts / models
    [switch]$NoFonts
)
$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo

function Have($cmd) { return [bool](Get-Command $cmd -ErrorAction SilentlyContinue) }
function Step($msg) { Write-Host "`n==> $msg" -ForegroundColor Cyan }
function Refresh-Path {
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
}

function Install-Pkg($wingetId, $chocoId, $probe) {
    if ($probe -and (Have $probe)) { Write-Host "  $wingetId already available ($probe)"; return }
    if (Have "winget") {
        winget list --id $wingetId -e --accept-source-agreements *> $null
        if ($LASTEXITCODE -eq 0) { Write-Host "  $wingetId already installed"; return }
        winget install --id $wingetId -e --silent --accept-package-agreements --accept-source-agreements
        if ($LASTEXITCODE -eq 0) { return }
        Write-Warning "  winget could not install $wingetId (exit $LASTEXITCODE)"
    }
    if ($chocoId -and (Have "choco")) {
        choco install $chocoId -y --no-progress
    } elseif ($chocoId) {
        Write-Warning "  install $wingetId manually (no winget/choco)"
    }
}

if (-not $SkipApps) {
    Step "Apps (winget / choco)"
    Install-Pkg "Gyan.FFmpeg" "ffmpeg-full" "ffmpeg"
    Install-Pkg "BlenderFoundation.Blender" "blender" $null
    Install-Pkg "OBSProject.OBSStudio" "obs-studio" $null
    Install-Pkg "EclipseAdoptium.Temurin.21.JDK" "temurin21" "javac"
    Install-Pkg "Git.Git" "git" "git"
    Install-Pkg "astral-sh.uv" "uv" "uv"
    Refresh-Path
}

Step "MiKTeX (LaTeX for formulas)"
$latex = Get-Command latex -ErrorAction SilentlyContinue
$mtx = @("$env:LOCALAPPDATA\Programs\MiKTeX\miktex\bin\x64", "$env:ProgramFiles\MiKTeX\miktex\bin\x64") | Where-Object { Test-Path $_ } | Select-Object -First 1
if ($latex) {
    Write-Host "  found: $((latex --version | Select-Object -First 1))"
} elseif ($mtx) {
    Write-Host "  MiKTeX found at $mtx (not on PATH in this shell; the pipeline adds it automatically)"
} else {
    Write-Warning "  MiKTeX not found. Optional: winget install MiKTeX.MiKTeX (formulas fall back to plain text without it)"
}
if ($latex -or $mtx) {
    $initexmf = if ($mtx) { Join-Path $mtx "initexmf.exe" } else { "initexmf" }
    try { & $initexmf --set-config-value="[MPM]AutoInstall=1" 2>$null; Write-Host "  MiKTeX auto-install of missing packages: on" } catch { }
}

Step "NVIDIA GPU"
if (Have "nvidia-smi") {
    nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader
} else {
    Write-Warning "  nvidia-smi not found: install/update the NVIDIA Studio or Game Ready driver for CUDA/NVENC/OptiX"
}

if (-not $NoFonts) {
    Step "Fonts: Geist, Geist Mono, Inter (per-user)"
    $fontDir = Join-Path $env:LOCALAPPDATA "Microsoft\Windows\Fonts"
    New-Item -ItemType Directory -Force -Path $fontDir | Out-Null
    $reg = "HKCU:\Software\Microsoft\Windows NT\CurrentVersion\Fonts"
    $tmp = Join-Path $env:TEMP "evf-fonts"
    New-Item -ItemType Directory -Force -Path $tmp | Out-Null
    $sources = @(
        @{ name = "Geist"; url = "https://github.com/vercel/geist-font/releases/download/v1.9.2/geist-font-v1.9.2.zip" },
        @{ name = "Inter"; url = "https://github.com/rsms/inter/releases/download/v4.1/Inter-4.1.zip" }
    )
    foreach ($s in $sources) {
        $have = Get-ChildItem $fontDir -Filter "$($s.name)*" -ErrorAction SilentlyContinue
        if ($have) { Write-Host "  $($s.name) already installed"; continue }
        $zip = Join-Path $tmp "$($s.name).zip"
        try {
            Invoke-WebRequest -Uri $s.url -OutFile $zip -UseBasicParsing
            $dst = Join-Path $tmp $s.name
            Expand-Archive -Force $zip $dst
            # static TTFs (Pango/PIL handle these best); Geist zip also carries Geist Mono
            Get-ChildItem $dst -Recurse -Include *.ttf | Where-Object { $_.FullName -notmatch "variable|Variable|\\web\\|GeistPixel" } | ForEach-Object {
                Copy-Item $_.FullName $fontDir -Force
                New-ItemProperty -Path $reg -Name "$($_.BaseName) (TrueType)" -Value (Join-Path $fontDir $_.Name) -PropertyType String -Force | Out-Null
            }
            Write-Host "  installed $($s.name)"
        } catch { Write-Warning "  could not install $($s.name): $_ (install it manually; text falls back to a system font)" }
    }
}

Step "Python 3.12 + project deps (uv)"
if (-not (Have "uv")) { throw "uv not found; open a new terminal (PATH refresh) or install: winget install astral-sh.uv" }
uv python install 3.12
$extras = @("--extra", "studio", "--extra", "asr")
if ($WhisperCuda -or $KokoroCuda) { $extras += @("--extra", "cuda") }   # cuBLAS + cuDNN 9 DLLs as pip wheels
uv sync -p 3.12 @extras
if ($KokoroCuda) {
    # kokoro-onnx depends on the CPU onnxruntime; swap in the CUDA build. `uv run` would re-sync and bring the CPU
    # build back, so UV_NO_SYNC=1 is set for your user: after `git pull`, re-run this script (it syncs, then swaps).
    uv pip uninstall onnxruntime
    uv pip install "onnxruntime-gpu>=1.21"
    [Environment]::SetEnvironmentVariable("UV_NO_SYNC", "1", "User")
    $env:UV_NO_SYNC = "1"
    Write-Host "  Kokoro on CUDA: onnxruntime-gpu installed; UV_NO_SYNC=1 set (re-run this script after pulling updates)"
}
[Environment]::SetEnvironmentVariable("PYTHONUTF8", "1", "User")     # UTF-8 everywhere (narration has symbols)
$env:PYTHONUTF8 = "1"

Step "Models"
& (Join-Path $PSScriptRoot "fetch_models.ps1")

Step ".env"
if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "  created .env - add ELEVENLABS_API_KEY / ELEVENLABS_VOICE_ID for your cloned voice"
} else { Write-Host "  .env exists (left unchanged)" }

Step "OpenSSH client (remote Blender on the Mac)"
if (Have "ssh") { Write-Host "  ssh: $((Get-Command ssh).Source)" } else {
    Write-Warning "  OpenSSH client missing: Settings > System > Optional features > Add 'OpenSSH Client' (admin), or:"
    Write-Warning "  Add-WindowsCapability -Online -Name OpenSSH.Client~~~~0.0.1.0"
}

Step "Doctor"
uv run edu-video-forge doctor
Write-Host "`nDone. Try: uv run edu-video-forge all courses\dsa-java\lessons\two-sum" -ForegroundColor Green
