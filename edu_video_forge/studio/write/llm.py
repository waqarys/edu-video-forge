"""LLM script drafting: outline / source material (a book chapter, notes, a repo you own) -> lesson.yaml.

Providers (pluggable, keys from env): anthropic (ANTHROPIC_API_KEY), openai (OPENAI_API_KEY),
openrouter (OPENROUTER_API_KEY), ollama (local, no key), offline (deterministic skeleton from the outline, no LLM).
The draft is validated with the real spec loader; one automatic repair round if it does not parse.
"""
from __future__ import annotations

import json
import os
import re
import urllib.request
from pathlib import Path

import yaml

from ..config import ROOT
from ..spec import SCENE_TYPES, SpecError, load_lesson, slugify
from ..util import LOG

SYSTEM = """You write narration + scene specs for programming-education videos on the YouTube channel The_Practical_Guide
and its Udemy courses. Output ONLY a YAML document for one lesson, no prose, no code fences.

Schema: id, title, summary, tags[], language, scenes[]. Each scene: type (one of {types}), title, narration (list of
short spoken sentences, one per line; each line is one animation beat), plus type fields:
  title: kicker, title, subtitle            agenda: items[] (narration = 1 intro line + 1 line per item)
  concept: bullets[], formula (LaTeX, optional), callout, diagram[] (optional flow boxes)
  dsa: structure (array|linked_list|tree|graph|dp_table) + data (array/list/tree/nodes+edges/rows+cols) + steps[]
       (ops: pointer{{name:i}}, highlight[], vars{{}}, map_put[k,v], map_hit, found[], note) or algorithm (two_sum_hashmap|bfs|fib_dp)
  code: file (path under code/), focus: [[start,end], ...] one range per narration line after the first
  terminal: cwd, commands[]   ide: file   colab|jupyter: cells[] (python)   recap: points[]
  quiz: question, options[4], answer (index), explanation     broll: headline, source, date, points[]
  outro: next   blender: script|blend|clip   capture: (screen recording slot)
Rules: spoken English, short sentences (<= 22 words), no markdown in narration, say symbols as words when spoken.
Target {target}: {pacing}. Never invent program output: terminal/ide/notebook output is produced by really running code.
Also return the code files under a top-level key `files:` mapping path -> content (they will be written to code/).
Mix scene types. Do not stack concept slides. Use title, agenda, one concept, then code or terminal or jupyter, then quiz, recap, outro.
A terminal or notebook command must finish in under 90 seconds. Never emit a multi-epoch train or --steps above 200.
Long training belongs in a capture scene of a run you already finished. Add say: on any narration line that speaks an acronym
(BPE, GPT, LoRA, RAG, API) unless the course pronunciation map already covers it. Set stage: study on teaching scenes.
Mark one scene worked_example: true. Adapt the source. Do not copy its sentences."""

PACING = {"youtube": "skim — 4-10 minutes, 1 idea per scene, energetic, intro <= 20 s, end with outro",
          "udemy": "in-depth lecture — 8-20 minutes, explain why, edge cases, complexity, a quiz scene near the end"}


def prompt(target: str, outline: str, source: str, example: str) -> tuple[str, str]:
    sys = SYSTEM.format(types=", ".join(SCENE_TYPES), target=target, pacing=PACING[target])
    user = f"Example lesson (style reference):\n{example}\n\nOutline for the new lesson:\n{outline}\n"
    if source:
        user += f"\nSource material (the author's own; adapt, explain, do not copy verbatim):\n{source[:60000]}\n"
    return sys, user


def call(provider: str, model: str, sys: str, user: str, max_tokens: int = 8000) -> str:
    if provider == "anthropic":
        req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=json.dumps({
            "model": model, "max_tokens": max_tokens, "system": sys, "messages": [{"role": "user", "content": user}]}).encode(),
            headers={"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01", "content-type": "application/json"})
        with urllib.request.urlopen(req, timeout=600) as r:
            return "".join(b.get("text", "") for b in json.loads(r.read())["content"])
    if provider in ("openai", "openrouter", "ollama"):
        url = {"openai": "https://api.openai.com/v1/chat/completions", "openrouter": "https://openrouter.ai/api/v1/chat/completions",
               "ollama": os.environ.get("OLLAMA_URL", "http://localhost:11434") + "/v1/chat/completions"}[provider]
        key = {"openai": os.environ.get("OPENAI_API_KEY"), "openrouter": os.environ.get("OPENROUTER_API_KEY"), "ollama": "ollama"}[provider]
        req = urllib.request.Request(url, data=json.dumps({"model": model, "max_tokens": max_tokens, "messages": [
            {"role": "system", "content": sys}, {"role": "user", "content": user}]}).encode(),
            headers={"Authorization": f"Bearer {key}", "content-type": "application/json"})
        with urllib.request.urlopen(req, timeout=600) as r:
            return json.loads(r.read())["choices"][0]["message"]["content"]
    raise ValueError(f"unknown provider {provider}")


def _outline_points(outline: str, title: str) -> list[str]:
    pts = []
    for line in outline.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        s = re.sub(r"^[-*+\d.)\s]+", "", s).strip()
        if s and not s.lower().startswith("todo"):
            pts.append(s)
    return (pts or [title])[:5]


def offline(outline: str, title: str, target: str) -> str:
    """Mixed-scene scaffold: one idea, a real one-minute demo, a quiz. Not a stack of TODO slides.

    The draft is a starting point. Replace the narration with your own explanation before you record.
    """
    pts = _outline_points(outline, title)
    focus = pts[0]
    kind = sum(map(ord, title)) % 3
    demo = "print('smoke ok')\nprint(6 * 7)\n"
    doc: dict = {
        "id": slugify(title),
        "title": title,
        "summary": f"One idea from this lecture: {focus}",
        "tags": [],
        "hook": f"By the end you can explain {focus[0].lower() + focus[1:]} and run the short demo.",
        "thumbnail": {"text": title[:42], "highlight": title.split()[0][:18]},
        "shorts": [{"title": f"{title[:48]} #shorts", "scene": "s03", "playlist": "none"}],
        "scenes": [
            {"type": "title", "title": title, "subtitle": "The Practical Guide",
             "narration": [f"Welcome to The Practical Guide. Today: {title}.",
                           "One idea, then a short run you can see."]},
            {"type": "agenda", "title": "What we'll cover", "items": pts[:4],
             "narration": ["Here is the plan."] + [f"{p}." for p in pts[:4]]},
            {"type": "concept", "stage": "study", "title": focus, "bullets": pts[:3],
             "callout": "Say this in your own words before you record.",
             "narration": [f"The idea to land is: {focus}.",
                           "We will look at one small example, then run it."]},
        ],
    }
    if kind == 0:
        doc["files"] = {"demo.py": demo}
        doc["scenes"].append({
            "type": "code", "stage": "study", "worked_example": True, "title": "demo.py", "file": "code/demo.py",
            "focus": [[1, 2]],
            "narration": ["This file is the whole demo.", "It prints a check, then six times seven."],
        })
        doc["scenes"].append({
            "type": "terminal", "title": "Run it", "cwd": "code", "timeout": 30,
            "commands": [{"run": "python demo.py"}],
            "narration": ["Now we run it. This stays under a minute. A full training run does not belong in this lecture."],
        })
    elif kind == 1:
        doc["scenes"].append({
            "type": "jupyter", "stage": "study", "worked_example": True, "title": "A one-cell check",
            "cells": ["print('smoke ok')", "print(6 * 7)"],
            "timeout": 60,
            "narration": ["Two cells, executed for real.", "The second cell prints forty two."],
        })
    else:
        doc["scenes"].append({
            "type": "terminal", "stage": "study", "worked_example": True, "title": "Smoke run", "cwd": "code",
            "timeout": 30, "commands": [{"run": "python -c \"print(6*7)\""}],
            "narration": ["One short command. Six times seven.", "Epoch-long training stays out of prep. Record that run, then drop the capture in."],
        })
    answer = focus if len(focus) < 80 else focus[:77] + "..."
    doc["scenes"] += [
        {"type": "quiz", "title": "Quick check",
         "question": f"What is the focus of {title}?",
         "options": [answer, "A full multi-epoch training run inside this lecture",
                     "Reading the source page aloud", "Skipping the demo"],
         "answer": 0,
         "explanation": "One idea, in your own words, plus a short real run.",
         "narration": ["Pause and pick an answer.", f"The focus is: {answer}."]},
        {"type": "recap", "title": "Recap", "points": pts[:3],
         "narration": ["Quick recap."] + [f"Remember: {p}." for p in pts[:2]]},
        {"type": "outro", "title": "Keep going", "next": "the next lecture",
         "narration": ["Subscribe to The Practical Guide, and see you in the next one."]},
    ]
    return yaml.safe_dump(doc, sort_keys=False, allow_unicode=True)


def parse_pages(spec: str, n_pages: int) -> list[int]:
    """1-based inclusive ranges: '108-137' or '93-107,108-120'."""
    out: list[int] = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            start, end = int(a), int(b)
        else:
            start = end = int(part)
        if start > end:
            start, end = end, start
        out.extend(p for p in range(start, end + 1) if 1 <= p <= n_pages)
    return out


def _pdf_text(path: Path, pages: str | None, limit: int) -> str:
    """Text of a PDF you own. pypdf when it is installed, otherwise poppler's pdftotext."""
    try:
        from pypdf import PdfReader
        reader = PdfReader(str(path))
        wanted = parse_pages(pages, len(reader.pages)) if pages else range(1, len(reader.pages) + 1)
        chunks = []
        for n in wanted:
            chunks.append(reader.pages[n - 1].extract_text() or "")
            if sum(map(len, chunks)) >= limit:
                break
        text = "\n\n".join(chunks).strip()
        if text:
            return text[:limit]
    except ImportError:
        pass
    except Exception as e:
        LOG.warning("pypdf could not read %s (%s); trying pdftotext", path, e)
    import subprocess
    cmd = ["pdftotext", "-layout"]
    if pages and re.fullmatch(r"\d+\s*-\s*\d+", pages.strip()):
        a, b = re.split(r"\s*-\s*", pages.strip())
        cmd += ["-f", a, "-l", b]
    cmd += [str(path), "-"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise SystemExit(f"could not read {path}: {e}. Install pypdf (`uv add pypdf`) or poppler (pdftotext).") from e
    if r.returncode != 0 or not (r.stdout or "").strip():
        raise SystemExit(f"could not read {path}. Install pypdf (`uv add pypdf`) or poppler (pdftotext). {r.stderr[-300:]}")
    return r.stdout[:limit]


def gather_source(path: Path | None, limit: int = 60000, pages: str | None = None) -> str:
    if not path:
        return ""
    path = Path(path)
    if path.is_file():
        if path.suffix == ".ipynb":
            nb = json.loads(path.read_text(encoding="utf-8"))
            return "\n\n".join("".join(c["source"]) for c in nb["cells"])[:limit]
        if path.suffix.lower() == ".pdf":
            return _pdf_text(path, pages, limit)
        return path.read_text(errors="ignore")[:limit]
    out = []
    for p in sorted(path.rglob("*")):
        if p.is_file() and p.suffix in (".md", ".py", ".java", ".ipynb", ".txt", ".rst") and ".git" not in p.parts:
            out.append(f"### {p.relative_to(path)}\n{gather_source(p, 12000)}")
            if sum(map(len, out)) > limit:
                break
    return "\n\n".join(out)[:limit]


def strip_fences(s: str) -> str:
    m = re.search(r"```(?:ya?ml)?\n(.*?)```", s, re.S)
    return m.group(1) if m else s


def draft(course_dir: Path, lesson_id: str, title: str, outline: str, source: Path | None, cfg: dict,
          provider: str | None = None, model: str | None = None, dry_run: bool = False,
          pages: str | None = None) -> Path:
    provider = provider or cfg["llm"]["provider"]
    model = model or cfg["llm"]["model"]
    target = cfg.get("target", "youtube")
    out_dir = Path(course_dir) / "lessons" / lesson_id
    example = (ROOT / "courses/dsa-java/lessons/two-sum/lesson.yaml").read_text(encoding="utf-8")
    sys_p, user_p = prompt(target, outline or title, gather_source(source, pages=pages), example)
    if dry_run:
        print(sys_p, "\n\n---\n\n", user_p[:4000])
        return out_dir
    if provider == "offline":
        text = offline(outline or title, title, target)
    else:
        text = strip_fences(call(provider, model, sys_p, user_p, cfg["llm"].get("max_tokens", 8000)))
    out_dir.mkdir(parents=True, exist_ok=True)
    for attempt in range(2):
        try:
            doc = yaml.safe_load(text)
            files = doc.pop("files", {}) or {}
            doc["id"] = lesson_id
            doc.setdefault("title", title)
            (out_dir / "lesson.yaml").write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=110))
            for rel, content in files.items():
                p = out_dir / "code" / Path(rel).name if not str(rel).startswith("code/") else out_dir / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content)
            load_lesson(out_dir)
            LOG.info("draft written: %s (%s/%s)", out_dir / "lesson.yaml", provider, model)
            return out_dir / "lesson.yaml"
        except (yaml.YAMLError, SpecError, AttributeError) as e:
            if attempt or provider == "offline":
                raise
            LOG.warning("draft did not validate (%s); asking for a repair", e)
            text = strip_fences(call(provider, model, sys_p, user_p + f"\n\nYour previous YAML failed validation: {e}\n"
                                     f"Previous output:\n{text}\nReturn the corrected YAML only.", cfg["llm"].get("max_tokens", 8000)))
    return out_dir / "lesson.yaml"
