"""`edu-video-forge doctor`: what this machine has, what's missing, and which fallback is active.

Windows laptop focus: NVIDIA GPU / CUDA (nvidia-smi), NVENC (real test encode), Blender (+ optional Cycles GPU
backends), MiKTeX, OBS, CapCut / DaVinci Resolve / IntelliJ / Anaconda, CUDA for faster-whisper + Kokoro, fonts,
keys, and the remote Blender host on the Mac.
"""
from __future__ import annotations

import importlib.util
import os
import platform
import subprocess
from pathlib import Path

from . import gpu
from .config import ROOT
from .util import ENV, which


def _out(cmd, timeout=30):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, env=ENV, timeout=timeout,
                              encoding="utf-8", errors="replace").stdout.strip()
    except Exception:
        return ""


def _first_existing(paths) -> str | None:
    for p in paths:
        if p and Path(p).exists():
            return str(p)
    return None


def _win_apps() -> dict:
    pf = os.environ.get("ProgramFiles", r"C:\Program Files")
    pf86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
    la = os.environ.get("LOCALAPPDATA", "")
    import glob
    jb = sorted(glob.glob(os.path.join(pf, "JetBrains", "IntelliJ IDEA*", "bin", "idea64.exe")) +
                glob.glob(os.path.join(la, "Programs", "IntelliJ IDEA*", "bin", "idea64.exe")) +
                glob.glob(os.path.join(la, "JetBrains", "Toolbox", "apps", "*", "*", "*", "bin", "idea64.exe")), reverse=True)
    return {
        "OBS Studio": (_first_existing([os.path.join(pf, "obs-studio", "bin", "64bit", "obs64.exe")]), True,
                       "winget install OBSProject.OBSStudio"),
        "CapCut": (_first_existing([os.path.join(la, "CapCut", "Apps", "CapCut.exe"), os.path.join(pf, "CapCut", "CapCut.exe")]),
                   False, "capcut.com/download (edit/capcut package)"),
        "DaVinci Resolve": (_first_existing([os.path.join(pf, "Blackmagic Design", "DaVinci Resolve", "Resolve.exe")]), False,
                            "optional: blackmagicdesign.com (EDL/FCPXML import)"),
        "IntelliJ IDEA": (jb[0] if jb else None, False, "winget install JetBrains.IntelliJIDEA.Community"),
        "Anaconda": (_first_existing([os.path.join(os.path.expanduser("~"), "anaconda3", "Scripts", "conda.exe"),
                                      os.path.join(os.path.expanduser("~"), "miniconda3", "Scripts", "conda.exe"),
                                      r"C:\ProgramData\anaconda3\Scripts\conda.exe"]), False, "winget install Anaconda.Anaconda3"),
        "Windows Terminal": (_first_existing([os.path.join(la, "Microsoft", "WindowsApps", "wt.exe")]), False, "built into Windows 11"),
    }


def blender_gpu_backends(bl: str) -> str:
    expr = ("import bpy\np=bpy.context.preferences.addons['cycles'].preferences\nres=[]\n"
            "for k in ('OPTIX','CUDA','HIP','METAL','ONEAPI'):\n"
            "    try:\n        p.compute_device_type=k\n        p.refresh_devices()\n"
            "        d=[x.name for x in p.devices if x.type==k]\n        res.append(k+':'+('|'.join(d) if d else '-'))\n"
            "    except Exception: pass\nprint('EVF_DEVICES '+' '.join(res))")
    out = _out([bl, "-b", "--factory-startup", "--python-expr", expr], timeout=120)
    line = next((l for l in out.splitlines() if l.startswith("EVF_DEVICES")), "")
    return line.replace("EVF_DEVICES ", "") or "could not query"


def check(blender_gpu: bool = False, remote: bool = False, cfg: dict | None = None) -> list[tuple[str, str, str]]:
    """(name, status OK/WARN/MISSING, detail)."""
    rows = []
    sysname = platform.system()
    win, mac = sysname == "Windows", sysname == "Darwin"
    rows.append(("machine", "OK", f"{platform.platform()} · {platform.machine()} · py {platform.python_version()}"))
    try:
        import ctypes
        if win:
            class MS(ctypes.Structure):
                _fields_ = [("l", ctypes.c_ulong), ("load", ctypes.c_ulong), ("total", ctypes.c_ulonglong),
                            ("avail", ctypes.c_ulonglong), ("a", ctypes.c_ulonglong), ("b", ctypes.c_ulonglong),
                            ("c", ctypes.c_ulonglong), ("d", ctypes.c_ulonglong), ("e", ctypes.c_ulonglong)]
            m = MS()
            m.l = ctypes.sizeof(MS)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            rows.append(("memory", "OK", f"{m.total / 2**30:.0f} GB RAM"))
    except Exception:
        pass
    if mac:
        chip = _out(["sysctl", "-n", "machdep.cpu.brand_string"])
        mem = int(_out(["sysctl", "-n", "hw.memsize"]) or 0) / 2**30
        rows.append(("apple silicon", "OK" if "Apple" in chip else "WARN", f"{chip} · {mem:.0f} GB"))
    nv = gpu.nvidia()
    if nv:
        rows.append(("nvidia gpu", "OK", f"{nv['name']} · {nv['vram_mb'] / 1024:.1f} GB VRAM · driver {nv['driver']} · CUDA {nv['cuda'] or '?'}"))
    else:
        rows.append(("nvidia gpu", "WARN" if win else "OK", "no NVIDIA GPU/driver found (nvidia-smi): CPU paths" if win
                     else "none (not needed here)"))
    ff = which("ffmpeg")
    for tool, need, hint in [("ffmpeg", True, "winget install Gyan.FFmpeg" if win else "brew/apt install ffmpeg"),
                             ("ffprobe", True, "comes with ffmpeg")]:
        p = which(tool)
        rows.append((tool, "OK" if p else "MISSING", p or hint))
    if ff:
        from .render.assemble import encoder_works, encoders
        enc = encoders()
        hw = [e for e in ("h264_nvenc", "hevc_nvenc", "h264_videotoolbox", "hevc_videotoolbox", "h264_qsv", "h264_amf") if e in enc]
        ok = [e for e in hw if encoder_works(e)]
        listed_only = [e for e in hw if e not in ok]
        det = ", ".join(ok) if ok else "software libx264/libx265 fallback"
        if listed_only:
            det += f" (built in but not usable here: {', '.join(listed_only)})"
        rows.append(("hw encode (NVENC)", "OK" if ok else ("WARN" if win else "OK"), det))
    tex = which("latex")
    tex_v = _out(["latex", "--version"]).splitlines()[0] if tex else ""
    tex_hint = ("MiKTeX: winget install MiKTeX.MiKTeX, then enable 'install missing packages on-the-fly'" if win
                else "TinyTeX/MacTeX/TeX Live (MathTex formulas; falls back to plain text)")
    rows.append(("latex", "OK" if tex else "WARN", f"{tex_v or tex}" if tex else tex_hint))
    rows.append(("dvisvgm", "OK" if which("dvisvgm") else "WARN", which("dvisvgm") or "comes with MiKTeX/TeX Live"))
    if win and tex and "MiKTeX" in tex_v:
        rows.append(("miktex", "OK", "detected (packages install on first use if auto-install is on)"))
    from .visuals.blender import binary
    bl = binary()
    if bl:
        v = _out([bl, "-b", "--factory-startup", "--version"], timeout=60).splitlines()
        rows.append(("blender", "OK", f"{(v[0] if v else 'Blender')} · {bl}"))
        if blender_gpu:
            rows.append(("blender gpu", "OK", blender_gpu_backends(bl)))
    else:
        rows.append(("blender", "WARN", "winget install BlenderFoundation.Blender (3D intros; placeholder card without it)"))
    for tool, hint in [("java", "winget install EclipseAdoptium.Temurin.21.JDK (real Java runs)"), ("javac", "comes with the JDK"),
                       ("python", ""), ("node", "optional: JS lessons"), ("git", "winget install Git.Git"),
                       ("ssh", "Windows: Settings > Optional features > OpenSSH Client (remote Blender on the Mac)"),
                       ("scp", "comes with OpenSSH"), ("gh", "optional: winget install GitHub.cli")]:
        p = which(tool)
        if p or hint:
            rows.append((tool, "OK" if p else "WARN", p or hint))
    if not win:
        rows.append(("espeak-ng", "OK" if which("espeak-ng") else "WARN", which("espeak-ng") or "Linux CI fallback voice only"))
    for mod, need, hint in [("manim", True, "uv sync"), ("soundfile", True, "uv sync"), ("pygments", True, "uv sync"),
                            ("kokoro_onnx", False, "uv sync --extra studio"), ("edge_tts", False, "uv sync"),
                            ("faster_whisper", False, "uv sync --extra asr (own/camera alignment)"),
                            ("mlx_whisper", False, "Apple Silicon only")]:
        if mod == "mlx_whisper" and not mac:
            continue
        ok = importlib.util.find_spec(mod) is not None
        rows.append((f"py:{mod}", "OK" if ok else ("MISSING" if need else "WARN"), "installed" if ok else hint))
    prov = gpu.ort_providers()
    if prov:
        rows.append(("kokoro device", "OK", "CUDA (onnxruntime-gpu)" if gpu.ort_cuda() else
                     "CPU (fine; CUDA: windows_setup.ps1 -KokoroCuda)"))
    if importlib.util.find_spec("faster_whisper"):
        n = gpu.ct2_cuda()
        rows.append(("whisper device", "OK", f"CUDA x{n} (float16)" if n else "CPU int8 (CUDA: uv sync --extra asr --extra cuda, i.e. cuBLAS + cuDNN 9 wheels)"))
    fonts = _out(["fc-list", ":", "family"]) if which("fc-list") else ""
    font_dirs = []
    if win:
        font_dirs = [Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/Windows/Fonts", Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"]
    elif mac:
        font_dirs = [Path.home() / "Library/Fonts", Path("/Library/Fonts")]
    if not fonts:
        fonts = " ".join(p.name for d in font_dirs if d.exists() for p in d.iterdir())
    from .visuals import theme as T
    for f in dict.fromkeys((T.DISPLAY, T.BODY, T.MONO)):
        if f in ("Sans", "Monospace"):
            continue
        ok = f.replace(" ", "").lower() in fonts.replace(" ", "").replace("-", "").lower()
        rows.append((f"font:{f}", "OK" if ok else "WARN", "found" if ok else
                     ("scripts/windows_setup.ps1 installs Geist / Geist Mono / Inter per-user" if win else "install Geist, Geist Mono, Inter")))
    from .voice.tts import kokoro_dir
    kd = kokoro_dir()
    rows.append(("kokoro models", "OK" if (kd / "kokoro-v1.0.onnx").exists() else "WARN",
                 str(kd) if (kd / "kokoro-v1.0.onnx").exists() else "scripts/fetch_models.ps1 (or .sh)"))
    env_file = ROOT / ".env"
    if not env_file.exists():
        rows.append(("dotenv", "WARN", "no .env — copy .env.example to .env (own-voice courses can leave ElevenLabs blank)"))
    el = bool(os.environ.get("ELEVENLABS_API_KEY")) and bool(os.environ.get("ELEVENLABS_VOICE_ID"))
    rows.append(("elevenlabs", "OK" if el else "WARN", "cloned voice ready" if el else
                 "optional for voice: own. For the ElevenLabs clone, set ELEVENLABS_API_KEY + ELEVENLABS_VOICE_ID in .env"))
    llm = [k for k in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "OPENROUTER_API_KEY") if os.environ.get(k)]
    rows.append(("llm (write)", "OK" if llm else "WARN", ", ".join(llm) or "set ANTHROPIC_API_KEY (or OPENAI/OPENROUTER) or use --provider ollama/offline"))
    if win:
        for name, (path, rec, hint) in _win_apps().items():
            rows.append((name, "OK" if path else "WARN", path or hint))
    elif mac:
        rows.append(("OBS Studio", "OK" if Path("/Applications/OBS.app").exists() else "WARN", "brew install --cask obs"))
    # visual engines (Manim Cairo/OpenGL, ModernGL shaders, WebGL capture)
    try:
        from .visuals.engines import ENGINES, probe
        for name in ("manim", "manim-gl", "shader", "webgl"):
            st = probe()[name]
            rows.append((f"engine {name}", "OK" if st["ok"] else ("MISSING" if name == "manim" else "WARN"),
                         st["detail"] + ("" if st["ok"] else f" -> {ENGINES[name]['install']}")))
    except Exception as e:
        rows.append(("visual engines", "WARN", f"probe failed: {e}"))
    # remote Blender (Mac Studio over SSH)
    if cfg is None:
        from .config import base_config, resolve
        cfg = resolve(base_config(), "youtube", None, None)
    bc = cfg.get("blender", {})
    rc = bc.get("remote") or {}
    if rc.get("host"):
        if remote or bc.get("backend") in ("remote", "auto"):
            from .visuals.blender import Remote
            ok, det = Remote(rc).check()
            rows.append(("remote blender", "OK" if ok else "WARN", det + ("" if ok else " -> local render fallback")))
        else:
            rows.append(("remote blender", "OK", f"{rc.get('user')}@{rc['host']} configured (backend: {bc.get('backend')}; --remote to test)"))
    else:
        rows.append(("remote blender", "OK", f"not configured (backend: {bc.get('backend', 'local')})"))
    return rows


def main(blender_gpu: bool = False, remote: bool = False) -> int:
    rows = check(blender_gpu, remote)
    w = max(len(r[0]) for r in rows)
    for name, st, det in rows:
        mark = {"OK": "+", "WARN": "!", "MISSING": "x"}[st]
        print(f"{mark} {name:<{w}}  {det}")
    missing = [r for r in rows if r[1] == "MISSING"]
    print(f"\n{len(missing)} required missing" if missing else "\nready: required tools present")
    return 1 if missing else 0
