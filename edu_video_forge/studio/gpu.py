"""GPU / hardware-acceleration probes shared by doctor, TTS, ASR, encode and Blender (all fail soft -> CPU).

Windows laptop target: NVIDIA RTX 3050 Laptop (4 GB VRAM) -> CUDA for faster-whisper (CTranslate2) and Kokoro
(onnxruntime-gpu), NVENC for H.264/HEVC, OptiX/CUDA for Blender Cycles. Linux CI / the box has no GPU: every
probe returns "not available" and the pipeline uses the CPU paths.
"""
from __future__ import annotations

import functools
import importlib.util
import platform
import subprocess

from .util import ENV, which

IS_WIN = platform.system() == "Windows"
IS_MAC = platform.system() == "Darwin"


@functools.lru_cache(maxsize=1)
def nvidia() -> dict | None:
    """{'name', 'vram_mb', 'driver', 'cuda'} from nvidia-smi, or None when there is no NVIDIA GPU/driver."""
    if not which("nvidia-smi"):
        return None
    try:
        r = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=15, env=ENV)
        if r.returncode or not r.stdout.strip():
            return None
        name, mem, drv = [x.strip() for x in r.stdout.strip().splitlines()[0].split(",")[:3]]
        head = subprocess.run(["nvidia-smi"], capture_output=True, text=True, timeout=15, env=ENV).stdout
        cuda = ""
        if "CUDA Version:" in head:
            cuda = head.split("CUDA Version:")[1].split()[0]
        return {"name": name, "vram_mb": int(float(mem)), "driver": drv, "cuda": cuda}
    except Exception:
        return None


def vram_gb(default: float = 0.0) -> float:
    n = nvidia()
    return round(n["vram_mb"] / 1024, 1) if n else default


@functools.lru_cache(maxsize=1)
def register_cuda_dlls() -> list[str]:
    """Windows: make the CUDA 12 / cuBLAS / cuDNN 9 DLLs from the pip wheels (`--extra cuda`: nvidia-cublas-cu12,
    nvidia-cudnn-cu12) loadable by CTranslate2 (faster-whisper) and onnxruntime-gpu (Kokoro). Those wheels put the
    DLLs in site-packages/nvidia/<lib>/bin, which is not on the DLL search path by default."""
    if not IS_WIN:
        return []
    import os
    import site
    import sys
    added = []
    roots = [*site.getsitepackages(), site.getusersitepackages(), *[p for p in sys.path if p.endswith("site-packages")]]
    for r in dict.fromkeys(roots):
        nv = os.path.join(r, "nvidia")
        if not os.path.isdir(nv):
            continue
        for lib in os.listdir(nv):
            b = os.path.join(nv, lib, "bin")
            if os.path.isdir(b) and b not in added:
                try:
                    os.add_dll_directory(b)
                except Exception:
                    pass
                os.environ["PATH"] = b + os.pathsep + os.environ.get("PATH", "")
                added.append(b)
    return added


@functools.lru_cache(maxsize=1)
def ct2_cuda() -> int:
    """CUDA devices visible to CTranslate2 (faster-whisper). 0 when not installed / no GPU / no cuDNN."""
    if not importlib.util.find_spec("ctranslate2"):
        return 0
    register_cuda_dlls()
    try:
        import ctranslate2
        return int(ctranslate2.get_cuda_device_count())
    except Exception:
        return 0


@functools.lru_cache(maxsize=1)
def ort_providers() -> list[str]:
    if not importlib.util.find_spec("onnxruntime"):
        return []
    register_cuda_dlls()
    try:
        import onnxruntime as ort
        if hasattr(ort, "preload_dlls") and "CUDAExecutionProvider" in ort.get_available_providers():
            try:
                ort.preload_dlls()            # onnxruntime-gpu >= 1.21: load CUDA/cuDNN from the nvidia-* wheels
            except Exception:
                pass
        return list(ort.get_available_providers())
    except Exception:
        return []


def ort_cuda() -> bool:
    return "CUDAExecutionProvider" in ort_providers()


def asr_device(cfg: dict) -> tuple[str, str]:
    """(device, compute_type) for faster-whisper. float16 on CUDA, int8_float16 when VRAM < 6 GB with a big model,
    int8 on CPU."""
    a = cfg.get("asr", {})
    dev = a.get("device", "auto")
    if dev == "auto":
        dev = "cuda" if ct2_cuda() else "cpu"
    ct = a.get("compute_type", "auto")
    if ct == "auto":
        if dev == "cuda":
            big = any(k in str(a.get("model", "")) for k in ("large", "medium"))
            ct = "int8_float16" if big and 0 < vram_gb(4) < 6 else "float16"
        else:
            ct = "int8"
    return dev, ct
