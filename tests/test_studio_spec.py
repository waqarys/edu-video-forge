from pathlib import Path

import pytest
import yaml

from edu_video_forge.studio.config import ROOT, base_config, resolve
from edu_video_forge.studio.spec import SpecError, load_course, load_lesson

SAMPLE = ROOT / "courses/dsa-java/lessons/two-sum"


def test_sample_lesson_parses_with_course_context():
    l = load_lesson(SAMPLE)
    assert l.id == "two-sum" and l.course.id == "dsa-java"
    assert l.module == "m01-arrays-hashing"
    assert l.target == "youtube" and l.voice == "tts"
    types = [s.type for s in l.scenes]
    for t in ("title", "agenda", "concept", "dsa", "code", "terminal", "recap", "outro"):
        assert t in types
    ids = [ln.id for ln in l.lines]
    assert len(ids) == len(set(ids)) and ids[0].endswith("_L01")


@pytest.mark.parametrize("course", ["dsa-java", "llm-from-scratch", "agentic-ai"])
def test_example_courses_parse(course):
    c = load_course(ROOT / "courses" / course)
    assert c.title and c.modules
    assert c.target in ("youtube", "udemy") and c.voice in ("tts", "own", "camera")


def _write(tmp: Path, lesson: dict, course: dict | None = None) -> Path:
    if course:
        (tmp / "course.yaml").write_text(yaml.safe_dump(course))
    d = tmp / "lessons" / lesson.get("id", "x")
    d.mkdir(parents=True)
    (d / "lesson.yaml").write_text(yaml.safe_dump(lesson))
    return d


def test_voice_mode_cascade_course_lesson_scene_line(tmp_path):
    course = {"title": "C", "target": "udemy", "voice": "own", "modules": [{"title": "M", "lessons": ["x"]}]}
    lesson = {"id": "x", "title": "L", "scenes": [
        {"type": "title", "narration": ["a", "b"]},
        {"type": "concept", "voice": "tts", "narration": ["c", {"text": "d", "voice": "own"}]},
        {"type": "facecam", "voice": "camera", "narration": ["e"]},
        {"type": "code", "voice": "camera", "narration": ["f"]}]}
    l = load_lesson(_write(tmp_path, lesson, course))
    assert l.target == "udemy" and l.voice == "own"
    assert [x.voice for x in l.lines] == ["own", "own", "tts", "own", "camera", "camera"]
    assert l.scenes[2].camera == "full" and l.scenes[3].camera == "pip" and l.scenes[0].camera == "off"


def test_narration_string_is_split_into_sentences(tmp_path):
    l = load_lesson(_write(tmp_path, {"id": "x", "title": "L", "scenes": [
        {"type": "concept", "narration": "First idea here. Second one! Third? Yes."}]}))
    assert [x.text for x in l.lines] == ["First idea here.", "Second one!", "Third?", "Yes."]


@pytest.mark.parametrize("bad,msg", [
    ({"id": "x", "title": "L", "scenes": [{"type": "nope"}]}, "type"),
    ({"id": "x", "title": "L", "scenes": []}, "no scenes"),
    ({"id": "x", "scenes": [{"type": "title"}]}, "title"),
    ({"id": "x", "title": "L", "voice": "robot", "scenes": [{"type": "title"}]}, "voice"),
    ({"id": "x", "title": "L", "scenes": [{"type": "title", "id": "a"}, {"type": "recap", "id": "a"}]}, "duplicate"),
    ({"id": "x", "title": "L", "scenes": [{"type": "title", "camera": "fisheye"}]}, "camera"),
])
def test_invalid_specs_raise(tmp_path, bad, msg):
    with pytest.raises(SpecError, match=msg):
        load_lesson(_write(tmp_path, bad))


def test_target_profiles_merge():
    base = base_config()
    yt = resolve(base, "youtube", {}, {}, None)
    ud = resolve(base, "udemy", {"video": {"fps": 24}}, {"audio": {"music": "none"}}, {"video": {"quality": "4k"}})
    assert yt["pacing"] == "skim" and ud["pacing"] == "in-depth"
    assert ud["audio"]["sample_rate"] == 48000 and ud["udemy"]["min_lectures"] == 5
    assert ud["video"]["fps"] == 24 and ud["audio"]["music"] == "none"
    assert (ud["video"]["width"], ud["video"]["height"]) == (3840, 2160)
    assert (yt["video"]["width"], yt["video"]["height"]) == (1920, 1080)
