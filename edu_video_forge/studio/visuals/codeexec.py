"""Run the lesson's real code so terminal / IDE / notebook scenes show true output (never typed-in fakes).

Each scene's commands run in a throw-away copy of its working folder. Results are cached by the hash of the
commands + every file in that folder, so `evf visuals` is idempotent. If a toolchain is missing on this
machine (e.g. no JDK) the scene's `expected_output` is used and the result is flagged `simulated`.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from ..util import ENV, LOG, sha, which

IS_WIN = os.name == "nt"
RUNNERS = {"java": lambda f: f"javac {f} && java {Path(f).stem}",
           "python": (lambda f: f"python {f}") if IS_WIN else (lambda f: f"python3 {f}"),
           "kotlin": lambda f: f"kotlinc {f} -include-runtime -d app.jar && java -jar app.jar",
           "js": lambda f: f"node {f}", "go": lambda f: f"go run {f}",
           "cpp": (lambda f: f"g++ -O2 {f} -o app.exe && app.exe") if IS_WIN else (lambda f: f"c++ -O2 {f} -o app && ./app")}
WINDOWS_STYLES = ("powershell", "wt", "cmd")


def default_style() -> str:
    import platform
    return "powershell" if IS_WIN else ("zsh" if platform.system() == "Darwin" else "bash")


def resolve_style(style: str | None) -> str:
    s = (style or "auto").lower().replace("windows-terminal", "wt").replace("windows_terminal", "wt").replace("pwsh", "powershell")
    return default_style() if s in ("auto", "") else s


def not_found(tool: str, style: str) -> str:
    """The message the chosen shell prints for a missing command (keeps simulated output believable)."""
    if style in ("powershell", "wt"):
        return (f"{tool} : The term '{tool}' is not recognized as the name of a cmdlet, function, script file, or "
                f"operable program.")
    if style == "cmd":
        return f"'{tool}' is not recognized as an internal or external command,\noperable program or batch file."
    if style == "zsh":
        return f"zsh: command not found: {tool}"
    return f"bash: {tool}: command not found"


def shell_argv(cmd: str) -> list[str]:
    """How to actually execute a lesson command on this machine. Windows: cmd.exe (understands `&&` on every
    Windows, unlike Windows PowerShell 5.1); elsewhere bash. The *displayed* shell style is independent."""
    if IS_WIN:
        return [os.environ.get("COMSPEC", "cmd.exe"), "/d", "/s", "/c", cmd]
    return ["bash", "-c", cmd]
EXT_LANG = {".java": "java", ".py": "python", ".kt": "kotlin", ".js": "javascript", ".go": "go", ".cpp": "cpp",
            ".c": "c", ".rs": "rust", ".ts": "typescript", ".sh": "bash"}


def lang_of(path: str, default: str = "text") -> str:
    return EXT_LANG.get(Path(path).suffix, default)


# Prep runs the lesson's commands for real. A full pretrain (many epochs, or thousands of steps) does not
# belong there: the default budget is a smoke run. Longer work is a screen capture of a run you already finished.
_LONG_EPOCH = re.compile(r"--epochs?(?:=|\s+)\d+|num_train_epochs\b|n_epochs\b", re.I)
_LONG_STEPS = re.compile(r"--steps?(?:=|\s+)(\d+)", re.I)
SMOKE_STEPS = 200
MAX_AUTO_TIMEOUT = 600


def long_run_reason(cmd: str) -> str | None:
    """Why this command must not run inside prep, or None when it is a short smoke."""
    if _LONG_EPOCH.search(cmd):
        return ("full epoch training is not run inside prep. Use a short smoke (--steps 60) or record the finished "
                "run as captures/<scene>.mkv. Set allow_long_run: true only when you intend to wait.")
    m = _LONG_STEPS.search(cmd)
    if m and int(m.group(1)) > SMOKE_STEPS:
        return (f"{m.group(1)} steps is past the {SMOKE_STEPS}-step smoke limit. Use --steps 60, or record the "
                "finished run as captures/<scene>.mkv.")
    return None


def bounded_timeout(spec: dict, default: int) -> int:
    """Per-command timeout. Without allow_long_run the cap is 10 minutes, enough for a tiny smoke."""
    raw = int(spec.get("timeout") or default)
    if spec.get("allow_long_run"):
        return max(1, raw)
    return max(1, min(raw, MAX_AUTO_TIMEOUT))


def _folder_hash(folder: Path) -> str:
    if not folder.exists():
        return "none"
    return sha(*[(str(p.relative_to(folder)), p) for p in sorted(folder.rglob("*")) if p.is_file()])


def run_commands(cmds: list, folder: Path, timeout: int = 90, style: str | None = None,
                 allow_long_run: bool = False) -> list[dict]:
    style = resolve_style(style)
    out = []
    with tempfile.TemporaryDirectory() as d:
        wd = Path(d) / "w"
        if folder.exists():
            shutil.copytree(folder, wd)
        else:
            wd.mkdir()
        for c in cmds:
            spec = c if isinstance(c, dict) else {"run": c}
            cmd = spec["run"]
            show = spec.get("show", cmd)
            spec_allow = bool(spec.get("allow_long_run", allow_long_run))
            if not spec_allow and (reason := long_run_reason(cmd)):
                out.append({"cmd": show, "output": "Skipped: " + reason, "code": 0,
                            "simulated": True, "skipped_long_run": True})
                continue
            cmd_timeout = bounded_timeout({**spec, "allow_long_run": spec_allow}, timeout)
            tool = cmd.split()[0]
            if not which(tool) and spec.get("expected_output") is None:
                out.append({"cmd": show, "output": not_found(tool, style), "code": 127 if style not in WINDOWS_STYLES else 1,
                            "simulated": True})
                continue
            if not which(tool):
                out.append({"cmd": show, "output": spec["expected_output"], "code": 0, "simulated": True})
                continue
            try:
                r = subprocess.run(shell_argv(cmd), cwd=wd, capture_output=True, text=True, timeout=cmd_timeout, env=ENV,
                                   encoding="utf-8", errors="replace")
                txt = (r.stdout + r.stderr).rstrip("\n")
                out.append({"cmd": show, "output": txt, "code": r.returncode})
            except subprocess.TimeoutExpired:
                out.append({"cmd": show, "output": "(timed out)", "code": 124})
    return out


def run_cells(cells: list[str], folder: Path, python: str | None = None, timeout: int = 180,
              allow_long_run: bool = False) -> list[dict]:
    """Execute notebook cells in one interpreter (state carries over); capture each cell's stdout/stderr."""
    mark = "\x1e<<CELL>>\x1e"
    prog = "import sys, io, contextlib, traceback\nG={}\n"
    for c in cells:
        prog += ("buf=io.StringIO()\nwith contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):\n"
                 f"    try:\n        exec(compile({c!r}, '<cell>', 'exec'), G)\n"
                 "    except Exception:\n        traceback.print_exc(limit=1)\n"
                 f"sys.__stdout__.write(buf.getvalue() + {mark!r})\n")
    with tempfile.TemporaryDirectory() as d:
        wd = Path(d) / "w"
        shutil.copytree(folder, wd) if folder.exists() else wd.mkdir()
        cell_timeout = bounded_timeout({"timeout": timeout, "allow_long_run": allow_long_run}, 180)
        r = subprocess.run([python or sys.executable, "-c", prog], cwd=wd, capture_output=True, text=True,
                           timeout=cell_timeout, encoding="utf-8", errors="replace",
                           env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    parts = r.stdout.split(mark)
    return [{"code": c, "output": (parts[i] if i < len(parts) else r.stderr).rstrip("\n")} for i, c in enumerate(cells)]


def notebook_cells(path: Path) -> list[str]:
    nb = json.loads(path.read_text(encoding="utf-8"))
    return ["".join(c["source"]) for c in nb.get("cells", []) if c.get("cell_type") == "code"]


def scene_exec(lesson, scene, cache_dir: Path, style: str | None = None) -> dict:
    d = scene.data
    style = resolve_style(d.get("style") or style)
    folder = lesson.dir / d.get("cwd", "code")
    t = scene.type
    allow = bool(d.get("allow_long_run"))
    base_timeout = int(d.get("timeout") or (180 if t in ("colab", "jupyter") else 90))
    if t == "terminal":
        payload = {"commands": d.get("commands") or [], "style": style, "timeout": base_timeout,
                   "allow_long_run": allow}
    elif t == "ide":
        f = d.get("file") or (lesson.meta.get("code") or {}).get("main")
        if not f:
            return {}
        folder = (lesson.dir / f).parent
        run = d.get("run") or RUNNERS.get(lang_of(f), (lambda x: f"type {x}") if IS_WIN else (lambda x: f"cat {x}"))(Path(f).name)
        payload = {"commands": [{"run": run, **({"expected_output": d["expected_output"]} if "expected_output" in d else {})}],
                   "style": style, "timeout": base_timeout, "allow_long_run": allow}
    elif t in ("colab", "jupyter"):
        cells = d.get("cells") or (notebook_cells(lesson.dir / d["notebook"]) if d.get("notebook") else [])
        payload = {"cells": cells, "timeout": base_timeout, "allow_long_run": allow}
    else:
        return {}
    key = sha(t, payload, _folder_hash(folder), os.name)
    cf = cache_dir / f"exec_{scene.id}_{key}.json"
    if cf.exists():
        return json.loads(cf.read_text(encoding="utf-8"))
    if "commands" in payload:
        res = {"commands": run_commands(payload["commands"], folder, timeout=payload.get("timeout", 90), style=style,
                                        allow_long_run=bool(payload.get("allow_long_run"))), "style": style}
    else:
        res = {"cells": run_cells(payload["cells"], folder, timeout=int(payload.get("timeout") or 180),
                                  allow_long_run=bool(payload.get("allow_long_run")))}
    cache_dir.mkdir(parents=True, exist_ok=True)
    cf.write_text(json.dumps(res, indent=1), encoding="utf-8")
    for c in res.get("commands", []):
        LOG.info("exec %s: $ %s -> exit %s%s", scene.id, c["cmd"], c["code"], " (simulated)" if c.get("simulated") else "")
    return res
