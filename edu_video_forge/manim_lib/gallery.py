"""Gallery: render a preview PNG (last frame) of every library template, plus an index.html contact sheet.

    evf manim gallery [--subject maths] [--theme notebook] [--out work/manim-gallery] [--quality 480p]
"""
from __future__ import annotations

import html
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ..studio.config import ROOT
from .core import load_all

SIZES = {"480p": (854, 480), "720p": (1280, 720), "1080p": (1920, 1080)}


def render_one(name: str, out: Path, theme: str = "auto", quality: str = "480p", params: dict | None = None,
               renderer: str = "cairo", seconds: float = 8.0, still: bool = True) -> tuple[bool, str]:
    W, H = SIZES.get(quality, SIZES["480p"])
    out.parent.mkdir(parents=True, exist_ok=True)
    spec = {"template": name, "params": params or {}, "duration": seconds, "fps": 15 if still else 30, "width": W,
            "height": H, "theme": theme, "lesson_id": name, "out": str(out), "renderer": renderer, "still": still}
    pj = out.with_suffix(".json")
    pj.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(ROOT), os.environ.get("PYTHONPATH", "")]).rstrip(os.pathsep),
           "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run([sys.executable, "-m", "edu_video_forge.manim_lib.render", str(pj)], capture_output=True,
                       text=True, env=env, encoding="utf-8", errors="replace")
    pj.unlink(missing_ok=True)
    if r.returncode or not out.exists():
        return False, (r.stderr or r.stdout or "")[-1500:]
    return True, ""


def gallery(out_dir: Path, subject: str | None = None, theme: str = "auto", quality: str = "480p",
            workers: int = 4, renderer: str = "cairo") -> dict:
    reg = load_all()
    names = [k for k, v in reg.items() if not subject or v["subject"] == subject
             or (subject in ("hindi", "marathi") and v["subject"] == "devanagari")]
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    results = {}

    def job(n):
        ok, err = render_one(n, out_dir / (n + ".png"), theme, quality, renderer=renderer)
        return n, ok, err

    with ThreadPoolExecutor(max(1, workers)) as ex:
        for n, ok, err in ex.map(job, names):
            results[n] = {"ok": ok, "error": err}
    write_index(out_dir, reg, results, theme)
    return results


def write_index(out_dir: Path, reg: dict, results: dict, theme: str) -> Path:
    by_sub: dict[str, list] = {}
    for n in results:
        by_sub.setdefault(reg[n]["subject"], []).append(n)
    parts = ["<!doctype html><meta charset='utf-8'><title>edu-video-forge Manim library gallery</title>",
             "<style>body{font-family:Inter,Arial,sans-serif;background:#111;color:#eee;margin:24px}"
             ".g{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:16px}"
             "figure{margin:0;background:#1c1c1c;padding:8px;border-radius:8px}img{width:100%;border-radius:4px}"
             "figcaption{font-size:14px;margin-top:6px}code{color:#7dd3fc}</style>",
             f"<h1>Manim library gallery <small>(theme: {html.escape(theme)})</small></h1>"]
    for sub, names in by_sub.items():
        parts.append(f"<h2>{html.escape(sub)}</h2><div class='g'>")
        for n in names:
            ok = results[n]["ok"]
            img = f"<img src='{html.escape(n)}.png'>" if ok else "<p style='color:#f87171'>render failed</p>"
            parts.append(f"<figure>{img}<figcaption><code>{html.escape(n)}</code><br>{html.escape(reg[n]['desc'])}"
                         f"</figcaption></figure>")
        parts.append("</div>")
    p = out_dir / "index.html"
    p.write_text("\n".join(parts), encoding="utf-8")
    return p
