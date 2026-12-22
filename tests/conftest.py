"""Shared fixtures: tiny on-disk courses/lessons for the YPP, engine and human-in-the-loop tests."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from edu_video_forge.studio.config import base_config, resolve
from edu_video_forge.studio.spec import load_course, load_lesson


def varied_scenes(tag: str = "a") -> list[dict]:
    """A lesson that should pass every guardrail: human hook, mixed engines, Study -> Revise -> Practice."""
    return [
        {"id": "s01", "type": "facecam", "title": "Hook", "voice": "camera",
         "narration": [f"Have you ever wondered how {tag} rainbows form after rain?"]},
        {"type": "title", "title": f"Rainbows {tag}"},
        {"type": "webgl", "title": "Light in 3D", "preset": "orbit",
         "narration": [f"Light from the sun travels in straight lines toward the {tag} raindrops in the sky."]},
        {"type": "concept", "title": "Bending light", "bullets": ["Light bends", "Colours split"],
         "narration": [f"When light enters a {tag} drop it bends and each colour bends a different amount."]},
        {"type": "shader", "title": "Waves", "preset": "interference",
         "narration": [f"Waves can add up or cancel out, which you can see in this {tag} pattern."]},
        {"type": "dsa", "title": "Worked example", "structure": "array", "array": [1, 2, 3], "algorithm": "bfs",
         "nodes": ["A", "B"], "edges": [["A", "B"]], "start": "A",
         "narration": [f"Let's work through one example step by step for case {tag}."]},
        {"type": "recap", "title": "Recap", "points": ["Light bends", "Colours split"],
         "narration": [f"Let's revise the two big ideas about {tag} light."]},
        {"type": "quiz", "title": "Quiz", "question": f"Why do we see a rainbow {tag}?", "options": ["Bending", "Magic"], "answer": 0,
         "narration": ["Pause and choose. The answer is bending of light."]},
        {"type": "outro", "title": "Bye", "narration": ["Try the worksheet and see you next time."]},
    ]


@pytest.fixture
def make_course(tmp_path):
    """make_course({lesson_id: lesson_dict}, course_extra={}) -> (course, {id: lesson}, cfg)."""
    def _make(lessons: dict, course_extra: dict | None = None, files: dict | None = None):
        root = tmp_path / "courses" / "demo"
        (root / "lessons").mkdir(parents=True, exist_ok=True)
        course = {"id": "demo", "title": "Demo Science", "target": "youtube", "voice": "tts",
                  "modules": [{"id": "m01", "title": "Module", "lessons": list(lessons)}], **(course_extra or {})}
        (root / "course.yaml").write_text(yaml.safe_dump(course, sort_keys=False), encoding="utf-8")
        for lid, d in lessons.items():
            ld = root / "lessons" / lid
            ld.mkdir(parents=True, exist_ok=True)
            (ld / "lesson.yaml").write_text(yaml.safe_dump({"id": lid, **d}, sort_keys=False, allow_unicode=True), encoding="utf-8")
        for rel, content in (files or {}).items():
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
        c = load_course(root)
        ls = {lid: load_lesson(root / "lessons" / lid, c) for lid in lessons}
        cfg = resolve(base_config(), "youtube", None, None)
        return c, ls, cfg
    return _make


@pytest.fixture
def cfg():
    return resolve(base_config(), "youtube", None, None)


def write_json(p: Path, d) -> Path:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d), encoding="utf-8")
    return p
