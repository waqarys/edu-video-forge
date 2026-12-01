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
Also return the code files under a top-level key `files:` mapping path -> content (they will be written to code/)."""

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


def offline(outline: str, title: str, target: str) -> str:
    """No-LLM skeleton: headings/bullets of the outline become concept scenes with TODO narration."""
    pts = [re.sub(r"^[-*#\d.\s]+", "", l).strip() for l in outline.splitlines() if l.strip()]
    pts = [p for p in pts if p][:8] or [title]
    scenes = [{"type": "title", "title": title, "subtitle": "", "narration": [f"Welcome to The Practical Guide. Today: {title}."]},
              {"type": "agenda", "title": "What we'll cover", "items": pts[:5],
               "narration": ["Here is the plan."] + [f"{p}." for p in pts[:5]]}]
    for p in pts:
        scenes.append({"type": "concept", "title": p, "bullets": [f"TODO: key point about {p}"],
                       "narration": [f"TODO: explain {p} in two or three short sentences."]})
    if target == "udemy":
        scenes.append({"type": "quiz", "title": "Quick check", "question": "TODO question?", "options": ["A", "B", "C", "D"],
                       "answer": 0, "narration": ["Pause the video and pick an answer.", "The answer is A."]})
    scenes += [{"type": "recap", "title": "Recap", "points": pts[:4], "narration": ["Quick recap."]},
               {"type": "outro", "title": "Keep going", "next": "TODO next lesson",
                "narration": ["Subscribe to The Practical Guide, and see you in the next one."]}]
    return yaml.safe_dump({"id": slugify(title), "title": title, "summary": "", "tags": [], "scenes": scenes},
                          sort_keys=False, allow_unicode=True)


def gather_source(path: Path | None, limit: int = 60000) -> str:
    if not path:
        return ""
    path = Path(path)
    if path.is_file():
        if path.suffix == ".ipynb":
            nb = json.loads(path.read_text(encoding="utf-8"))
            return "\n\n".join("".join(c["source"]) for c in nb["cells"])[:limit]
        if path.suffix == ".pdf":
            import subprocess
            return subprocess.run(["pdftotext", str(path), "-"], capture_output=True, text=True).stdout[:limit]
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
          provider: str | None = None, model: str | None = None, dry_run: bool = False) -> Path:
    provider = provider or cfg["llm"]["provider"]
    model = model or cfg["llm"]["model"]
    target = cfg.get("target", "youtube")
    out_dir = Path(course_dir) / "lessons" / lesson_id
    example = (ROOT / "courses/dsa-java/lessons/two-sum/lesson.yaml").read_text(encoding="utf-8")
    sys_p, user_p = prompt(target, outline or title, gather_source(source), example)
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
