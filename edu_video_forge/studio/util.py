"""Shared helpers: logging, subprocess, ffprobe, hashing, JSON, stage timing."""
from __future__ import annotations

import hashlib
import json
import logging
import os
import shutil
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path

LOG = logging.getLogger("forge")


def setup_logging(verbose: bool = False) -> None:
    logging.basicConfig(level=logging.DEBUG if verbose else logging.INFO,
                        format="%(asctime)s %(levelname)-5s %(message)s", datefmt="%H:%M:%S")


def _windows_tool_dirs() -> list[str]:
    """Typical install folders on Windows (winget / choco / official installers) so tools work even when the
    installer did not touch PATH or the terminal was opened before the install."""
    import glob
    pf = [os.environ.get(k, d) for k, d in (("ProgramFiles", r"C:\Program Files"), ("ProgramFiles(x86)", r"C:\Program Files (x86)"))]
    la = os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))
    out = [os.path.join(la, "Microsoft", "WinGet", "Links"), r"C:\ProgramData\chocolatey\bin",
           os.path.join(la, "Programs", "MiKTeX", "miktex", "bin", "x64"), os.path.join(pf[0], "MiKTeX", "miktex", "bin", "x64"),
           os.path.join(pf[0], "obs-studio", "bin", "64bit"), os.path.join(pf[0], "Git", "bin"),
           os.path.join(pf[0], "NVIDIA Corporation", "NVSMI")]
    out += sorted(glob.glob(os.path.join(pf[0], "Blender Foundation", "Blender*")), reverse=True)        # newest first
    out += sorted(glob.glob(os.path.join(la, "Microsoft", "WinGet", "Packages", "Gyan.FFmpeg*", "*", "bin")), reverse=True)
    for jdk in ("Eclipse Adoptium", "Java", "Microsoft"):
        out += [os.path.join(p, "bin") for p in sorted(glob.glob(os.path.join(pf[0], jdk, "jdk*")), reverse=True)]
    return out


def tool_env(extra_path: list[str] | None = None) -> dict:
    """Child-tool environment: common install folders for ffmpeg, TeX, Blender, Java, OBS on PATH when present
    (Windows: winget/choco/MiKTeX/Blender Foundation; macOS: Homebrew/TinyTeX/MacTeX/Blender.app; Linux: TinyTeX)."""
    env = dict(os.environ)
    cand = list(extra_path or [])
    if os.name == "nt":
        cand += _windows_tool_dirs()
    else:
        cand += ["/opt/homebrew/bin", "/usr/local/bin", "~/Library/TinyTeX/bin/universal-darwin", "/Library/TeX/texbin",
                 "/Applications/Blender.app/Contents/MacOS", "~/.TinyTeX/bin/x86_64-linux"]
    paths = [str(Path(p).expanduser()) for p in cand if p and Path(p).expanduser().exists()]
    env["PATH"] = os.pathsep.join(paths + [env.get("PATH", "")])
    return env


ENV = tool_env()


def which(tool: str) -> str | None:
    return shutil.which(tool, path=ENV["PATH"])


def run(cmd: list, cwd=None, check: bool = True, timeout: float | None = None, input: str | None = None,
        env: dict | None = None) -> subprocess.CompletedProcess:
    LOG.debug("$ %s", " ".join(map(str, cmd)))
    if env is None:          # keep late os.environ changes (EVF_BRAND, PYTHONPATH, keys from .env) visible
        env = {**os.environ, "PATH": ENV["PATH"]}
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, env=env, cwd=cwd,
                       timeout=timeout, input=input, encoding="utf-8", errors="replace")
    if check and r.returncode:
        raise RuntimeError(f"command failed ({r.returncode}): {' '.join(map(str, cmd[:8]))} ...\n"
                           f"{(r.stderr or r.stdout or '')[-2500:]}")
    return r


def ffprobe(path: Path) -> dict:
    return json.loads(run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", path]).stdout)


def duration(path: Path) -> float:
    return float(ffprobe(path)["format"]["duration"])


def sha(*parts) -> str:
    h = hashlib.sha1()
    for p in parts:
        if isinstance(p, Path) and p.exists():
            h.update(p.read_bytes())
        else:
            h.update(json.dumps(p, sort_keys=True, default=str).encode())
    return h.hexdigest()[:16]


def write_json(path: Path, data) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    return path


def read_json(path: Path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def fmt_ts(sec: float, srt: bool = False) -> str:
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}" if srt else (f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}")


class Timings:
    """Wall-clock per stage, saved to work/<lesson>/timings.json."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.data = read_json(self.path, {})

    @contextmanager
    def stage(self, name: str):
        t0 = time.perf_counter()
        try:
            yield
        finally:
            self.data[name] = round(time.perf_counter() - t0, 2)
            write_json(self.path, self.data)
            LOG.info("stage %-8s %.1f s", name, self.data[name])
