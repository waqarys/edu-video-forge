"""The Sector Atlas semiconductors playlist parses against the studio schema and its assets/script.md are in sync."""
import subprocess
import sys
from pathlib import Path

import pytest

from edu_video_forge.studio.config import ROOT
from edu_video_forge.studio.spec import SCENE_TYPES, load_course, load_lesson

COURSE = ROOT / "courses/sector-atlas-semiconductors"
LESSON = COURSE / "lessons/01-01-semiconductors-overview"


def test_course_plan_and_branding():
    c = load_course(COURSE)
    assert c.target == "youtube" and c.voice == "tts" and c.meta["brand"] == "practical_guide"
    assert c.title == "Sector Atlas Practical Guides: Semiconductors & Compute"
    ids = [l for m in c.modules for l in m.lessons]
    assert len(ids) == len(set(ids)) >= 10 and ids[0] == LESSON.name
    for lid in ids:                                        # every planned lesson has at least an outline
        assert (COURSE / "lessons" / lid / "outline.md").exists(), lid


def test_lesson_one_parses_and_is_the_right_size():
    l = load_lesson(LESSON)
    assert l.course.id == "sector-atlas-semiconductors" and l.voice == "tts"
    assert {s.type for s in l.scenes} <= set(SCENE_TYPES)
    assert {"title", "agenda", "concept", "broll", "quiz", "recap", "outro"} <= {s.type for s in l.scenes}
    words = sum(len(x.text.split()) for x in l.lines)
    assert 1500 <= words <= 2200                           # about 10-14 min at 150 wpm
    assert all(s.lines for s in l.scenes)
    ids = [x.id for x in l.lines]
    assert len(ids) == len(set(ids))


def test_broll_stills_exist_and_are_1080p():
    from PIL import Image
    l = load_lesson(LESSON)
    stills = [c for s in l.scenes if s.type == "broll" for c in s.data["clips"]]
    assert len(stills) >= 8
    for rel in stills:
        p = LESSON / rel
        assert p.exists(), rel
        assert Image.open(p).size == (1920, 1080), rel


def test_concept_steps_have_narration_beats():
    """Concept scenes put each bullet / callout / diagram node on its own narration line; need enough lines."""
    l = load_lesson(LESSON)
    for s in l.scenes:
        if s.type == "concept":
            steps = len(s.data.get("bullets") or []) + bool(s.data.get("callout")) + len(s.data.get("diagram") or [])
            assert len(s.lines) >= steps, f"{s.id}: {steps} steps but {len(s.lines)} lines"


def test_script_md_is_generated_from_lesson_yaml():
    r = subprocess.run([sys.executable, str(ROOT / "scripts/lesson_to_script_md.py"), str(LESSON), "--check"])
    assert r.returncode == 0, "script.md is stale: run scripts/lesson_to_script_md.py"
    text = (LESSON / "script.md").read_text(encoding="utf-8")
    assert "## Scene: broll" in text and "**Narration:**" in text and "**Content:**" in text
