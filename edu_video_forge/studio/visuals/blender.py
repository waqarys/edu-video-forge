"""Blender 2D/3D clips: render any .blend headless, run a scene-building script, or drop in a pre-rendered clip.

Scene data:
  blend: blender/intro.blend           # rendered with its own camera/frame range (engine/samples overridable)
  script: blender/logo_sting.py        # or a Python file that builds the scene (bundled: logo_sting)
  assets: [blender/tex, blender/hdri.exr]   # extra files/folders a remote render needs (default: the .blend's folder)
  clip: clips/attention.mp4            # or just a pre-rendered clip (also auto-found at clips/<scene id>.*)
  engine: CYCLES | BLENDER_EEVEE_NEXT  # EEVEE default; Cycles uses OptiX/CUDA on the RTX laptop, Metal on the Mac
  backend: local | remote | auto       # per-scene override of blender.backend

Backends (studio.yaml `blender.backend`):
  local   Blender on this machine (Windows: C:\\Program Files\\Blender Foundation\\Blender x.y\\blender.exe).
  remote  Ship the job (params + scripts + .blend + assets, one tar) to the Mac Studio over SSH/scp, render there
          headless (Cycles Metal / EEVEE), copy the PNG frames back. Results are cached by content hash, so an
          unchanged scene never re-renders. If the Mac is unreachable or the remote render fails, it falls back to
          the local GPU render automatically.
  auto    remote when blender.remote.host answers within connect_timeout, else local.
"""
from __future__ import annotations

import json
import os
import platform
import shlex
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path

from ..util import ENV, LOG, run, sha, which

HERE = Path(__file__).parent / "blender_scripts"
CLIP_EXT = (".mp4", ".mov", ".mkv", ".webm", ".png", ".jpg", ".jpeg")


def binary() -> str | None:
    """Local Blender: PATH, then the standard install folders (Windows / macOS)."""
    b = which("blender")
    if b:
        return b
    if platform.system() == "Darwin":
        p = Path("/Applications/Blender.app/Contents/MacOS/Blender")
        return str(p) if p.exists() else None
    if os.name == "nt":
        import glob
        pf = os.environ.get("ProgramFiles", r"C:\Program Files")
        hits = sorted(glob.glob(os.path.join(pf, "Blender Foundation", "Blender*", "blender.exe")), reverse=True)
        steam = os.path.join(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"), "Steam", "steamapps",
                             "common", "Blender", "blender.exe")
        return hits[0] if hits else (steam if os.path.exists(steam) else None)
    return None


def find_clip(lesson, scene) -> Path | None:
    if scene.data.get("clip"):
        p = lesson.dir / scene.data["clip"]
        return p if p.exists() else None
    for ext in CLIP_EXT:
        p = lesson.dir / "clips" / f"{scene.id}{ext}"
        if p.exists():
            return p
    return None


# ------------------------------------------------------------------------------------------------ job building
def build_job(lesson, scene, cfg, dur: float, W: int, H: int, fps: int) -> dict:
    """Everything a render needs, with paths relative to a job folder (so it can run locally or on the Mac)."""
    from . import theme as T
    d = scene.data
    bc = cfg["blender"]
    engine = d.get("engine") or bc["engine"]
    samples = int(d.get("samples") or bc["samples"])
    params = {"out": "frames/f_", "width": W, "height": H, "fps": fps, "frames": int(round(dur * fps)),
              "engine": engine, "samples": samples, "device": bc.get("device", "auto"),
              "vram_gb": float(bc.get("vram_gb") or 0), "metal": platform.system() == "Darwin",
              "data": d.get("params") or {}, "title": d.get("text") or scene.title,
              "brand": {"accent": T.TEAL, "ink": T.INK, "text": T.TEXT, "monogram": T.MONOGRAM}}
    if d.get("objects") or d.get("shot") or d.get("lighting") or d.get("script") == "concept3d":
        from .blender_presets import rig
        params["rig"] = rig(d, T.TEAL)          # camera + lighting presets + objects, resolved here (testable)
    files: dict[str, Path] = {"_common.py": HERE / "_common.py"}
    if d.get("blend"):
        blend = lesson.dir / d["blend"]
        if not blend.exists():
            raise FileNotFoundError(blend)
        main = {"kind": "blend", "path": f"scene/{blend.name}"}
        root = blend.parent
        extra = [lesson.dir / a for a in d.get("assets") or []]
        if not extra and root != lesson.dir:            # ship the .blend's folder (textures referenced as //...)
            extra = [root]
        files[main["path"]] = blend
        for a in extra:
            if a.is_dir():
                for f in sorted(a.rglob("*")):
                    if f.is_file() and f != blend:
                        rel = f.relative_to(root) if root in f.parents else Path(a.name) / f.relative_to(a)
                        files[f"scene/{rel.as_posix()}"] = f
            elif a.exists():
                files[f"scene/{a.relative_to(root).as_posix() if root in a.parents else a.name}"] = a
    else:
        script = d.get("script", "logo_sting")
        sp = lesson.dir / script if (lesson.dir / script).exists() else HERE / f"{Path(script).stem}.py"
        if not sp.exists():
            raise FileNotFoundError(sp)
        main = {"kind": "script", "path": "main.py"}
        files["main.py"] = sp
        for a in d.get("assets") or []:
            ap = lesson.dir / a
            if ap.is_dir():
                for f in sorted(ap.rglob("*")):
                    if f.is_file():
                        files[f"assets/{ap.name}/{f.relative_to(ap).as_posix()}"] = f
            elif ap.exists():
                files[f"assets/{ap.name}"] = ap
    key = sha("blender-job-v1", params, main, sorted((k, sha(v)) for k, v in files.items()))
    return {"params": params, "main": main, "files": files, "key": key}


def blender_args(job: dict, blender_bin: str, base: Path | None = None) -> list[str]:
    """Blender command line. `base` = job folder prefix: absolute locally (Blender resolves relative --python paths
    against $PWD, not the process cwd), empty for the remote shell which `cd`s into the job folder first."""
    m = job["main"]
    j = (lambda r: str(Path(base, *r.split("/")))) if base else (lambda r: r)
    if m["kind"] == "blend":
        return [blender_bin, "-b", j(m["path"]), "--python-exit-code", "1", "--python", j("_common.py"), "--", j("params.json")]
    return [blender_bin, "-b", "--factory-startup", "--python-exit-code", "1", "--python", j("main.py"),
            "--python", j("_common.py"), "--", j("params.json")]


def stage_job(job: dict, folder: Path, params_override: dict | None = None) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    for rel, src in job["files"].items():
        dst = folder / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    (folder / "params.json").write_text(json.dumps({**job["params"], **(params_override or {})}))
    (folder / "frames").mkdir(exist_ok=True)
    return folder


def frames_to_mp4(frames: Path, fps: int, out: Path) -> Path:
    if not any(frames.glob("f_*.png")):
        raise RuntimeError(f"Blender produced no frames in {frames}")
    run(["ffmpeg", "-y", "-v", "error", "-framerate", str(fps), "-i", frames / "f_%04d.png",
         "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", out])
    return out


# ------------------------------------------------------------------------------------------------ local
def render_local(job: dict, jobdir: Path, timeout: float = 6 * 3600, params_override: dict | None = None) -> Path:
    bl = binary()
    if not bl:
        raise RuntimeError("Blender not installed locally")
    stage_job(job, jobdir, params_override)
    jd = jobdir.resolve()
    r = run(blender_args(job, bl, jd), cwd=jd, timeout=timeout, env={**os.environ, "PATH": ENV["PATH"], "PWD": str(jd)})
    for line in (r.stdout or "").splitlines():
        if line.startswith("[evf]"):
            LOG.info("blender local: %s", line[6:])
    return jobdir / "frames"


# ------------------------------------------------------------------------------------------------ remote (Mac)
class Remote:
    """SSH/scp to the Mac Studio. Uses the system OpenSSH client (built into Windows 10/11, macOS, Linux)."""

    def __init__(self, rc: dict):
        self.rc = rc
        self.host, self.user = rc.get("host") or "", rc.get("user") or ""
        self.port = str(rc.get("port") or 22)
        self.blender = rc.get("blender") or "/Applications/Blender.app/Contents/MacOS/Blender"
        self.workdir = (rc.get("workdir") or "evf-remote-render").rstrip("/")
        self.timeout = int(rc.get("connect_timeout") or 5)
        self.ssh_bin = rc.get("ssh") or "ssh"
        self.scp_bin = rc.get("scp") or "scp"
        self.target = f"{self.user}@{self.host}" if self.user else self.host

    @property
    def configured(self) -> bool:
        return bool(self.host)

    def _opts(self) -> list[str]:
        o = ["-o", "BatchMode=yes", "-o", f"ConnectTimeout={self.timeout}", "-o", "StrictHostKeyChecking=accept-new"]
        if self.rc.get("identity"):
            o += ["-i", str(Path(self.rc["identity"]).expanduser())]
        return o

    def ssh(self, command: str, timeout: float | None = 60, check: bool = True) -> subprocess.CompletedProcess:
        return run([self.ssh_bin, "-p", self.port, *self._opts(), self.target, command], timeout=timeout, check=check)

    def put(self, local: Path, remote: str, timeout: float | None = 3600):
        return run([self.scp_bin, "-q", "-P", self.port, *self._opts(), local, f"{self.target}:{remote}"], timeout=timeout)

    def get(self, remote: str, local: Path, timeout: float | None = 3600):
        return run([self.scp_bin, "-q", "-P", self.port, *self._opts(), f"{self.target}:{remote}", local], timeout=timeout)

    def check(self) -> tuple[bool, str]:
        """(ok, detail): reachable with key auth and Blender present on the Mac."""
        if not self.configured:
            return False, "blender.remote.host not set"
        try:
            r = self.ssh(f"test -x {shlex.quote(self.blender)} && {shlex.quote(self.blender)} -b --factory-startup --version"
                         f" 2>/dev/null | head -n 1 || echo NO_BLENDER", timeout=self.timeout + 40, check=False)
        except Exception as e:                                  # timeout etc.
            return False, f"{self.target}: {str(e)[:160]}"
        if r.returncode:
            return False, f"{self.target}: ssh failed ({(r.stderr or r.stdout).strip()[:160]})"
        out = (r.stdout or "").strip()
        if "NO_BLENDER" in out or not out:
            return False, f"{self.target}: reachable, but Blender not found at {self.blender}"
        return True, f"{self.target}: {out.splitlines()[0]}"

    def render(self, job: dict, local_jobdir: Path, timeout: float = 6 * 3600) -> Path:
        rdir = f"{self.workdir}/{job['key']}"
        q = shlex.quote
        override = {}
        if self.rc.get("engine"):
            override["engine"] = self.rc["engine"]
        override.update({"metal": True, "device": "auto", "vram_gb": 0})       # Mac: Metal, unified memory
        with tempfile.TemporaryDirectory() as td:
            stage = stage_job(job, Path(td) / "job", override)
            tar = Path(td) / "job.tar"
            with tarfile.open(tar, "w") as tf:
                for p in sorted(stage.rglob("*")):
                    tf.add(p, arcname=p.relative_to(stage).as_posix(), recursive=False)
            done = self.ssh(f"test -f {q(rdir)}/frames.tar && echo HAVE || echo NEED", check=False).stdout or ""
            if "HAVE" not in done:                          # remote cache miss: upload + render
                self.ssh(f"mkdir -p {q(rdir)}")
                self.put(tar, f"{rdir}/job.tar")
                cmd = " ".join(q(a) for a in blender_args(job, self.blender))
                LOG.info("blender remote %s: rendering %s (%s)", self.target, job["key"], (override.get("engine") or job["params"]["engine"]))
                r = self.ssh(f"cd {q(rdir)} && tar xf job.tar && {cmd} > render.log 2>&1; rc=$?; "
                             f"if [ $rc -ne 0 ]; then tail -n 40 render.log; exit $rc; fi; "
                             f"grep '^\\[evf\\]' render.log; tar cf frames.tar frames", timeout=timeout, check=False)
                if r.returncode:
                    raise RuntimeError(f"remote Blender failed ({r.returncode}): {(r.stdout or r.stderr)[-1500:]}")
                for line in (r.stdout or "").splitlines():
                    if line.startswith("[evf]"):
                        LOG.info("blender remote: %s", line[6:])
            ftar = Path(td) / "frames.tar"
            self.get(f"{rdir}/frames.tar", ftar)
            frames = local_jobdir / "frames"
            if frames.exists():
                shutil.rmtree(frames)
            local_jobdir.mkdir(parents=True, exist_ok=True)
            with tarfile.open(ftar) as tf:
                for m in tf.getmembers():                  # only plain files under frames/ (no absolute/.. paths)
                    if m.isfile() and m.name.startswith("frames/") and ".." not in m.name:
                        try:
                            tf.extract(m, local_jobdir, filter="data")
                        except TypeError:                  # Python < 3.10.12 has no extraction filters
                            tf.extract(m, local_jobdir)
            if not self.rc.get("keep_remote"):
                self.ssh(f"rm -rf {q(rdir)}", check=False)
        return frames


def choose_backend(cfg: dict, scene=None) -> str:
    b = ((scene.data.get("backend") if scene is not None else None) or cfg["blender"].get("backend") or "local").lower()
    return b if b in ("local", "remote", "auto") else "local"


# ------------------------------------------------------------------------------------------------ entry
def render(lesson, scene, cfg, dur: float, out_dir: Path, W: int, H: int, fps: int,
           cache_dir: Path | None = None) -> Path | None:
    job = build_job(lesson, scene, cfg, dur, W, H, fps)
    out = out_dir / f"{scene.id}_blender.mp4"
    cache = (cache_dir / f"{job['key']}.mp4") if cache_dir else None
    if cache and cache.exists():
        shutil.copy2(cache, out)
        LOG.info("%s: blender cache hit %s", scene.id, job["key"])
        return out
    backend = choose_backend(cfg, scene)
    jobdir = out_dir / f"_{scene.id}_blender_job"
    if jobdir.exists():
        shutil.rmtree(jobdir)
    frames = None
    p = job["params"]
    if backend in ("remote", "auto"):
        rem = Remote(cfg["blender"].get("remote") or {})
        ok, why = rem.check() if rem.configured else (False, "blender.remote.host not set")
        if ok:
            try:
                LOG.info("%s: blender remote on %s %dx%d %d frames", scene.id, rem.target, W, H, p["frames"])
                frames = rem.render(job, jobdir)
            except Exception as e:
                LOG.warning("%s: remote Blender render failed (%s); falling back to local", scene.id, str(e)[:300])
        else:
            (LOG.warning if backend == "remote" else LOG.info)("%s: remote Blender unavailable (%s); rendering locally", scene.id, why)
    if frames is None:
        if not binary():
            LOG.warning("%s: Blender not installed; using placeholder card", scene.id)
            return None
        LOG.info("%s: blender local %dx%d %d frames (%s)", scene.id, W, H, p["frames"], p["engine"])
        try:
            frames = render_local(job, jobdir)
        except Exception as e:
            if str(p.get("device", "auto")).upper() == "CPU":
                raise
            # GPU out of memory / driver hiccup on the 4 GB laptop: same job on the CPU instead of failing the lesson
            LOG.warning("%s: Blender GPU render failed (%s); retrying on CPU", scene.id, str(e)[:200])
            shutil.rmtree(jobdir, ignore_errors=True)
            frames = render_local(job, jobdir, params_override={"device": "CPU"})
    frames_to_mp4(frames, fps, out)
    if cache:
        cache.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(out, cache)
    return out
