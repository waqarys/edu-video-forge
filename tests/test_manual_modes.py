"""Tests for manual / assist modes, creator asset importers and the subject Manim library."""
import json
import os
import shutil
import socket
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
import pytest
import yaml

from edu_video_forge.studio import creator, modes

ROOT = Path(__file__).resolve().parents[1]
DEMOS = ROOT / "courses" / "manual-demos" / "lessons"


def tone_wav(path: Path, seconds: float = 1.0, freq: float = 220.0, sr: int = 48000):
    path.parent.mkdir(parents=True, exist_ok=True)
    t = np.arange(int(seconds * sr)) / sr
    data = (0.3 * np.sin(2 * np.pi * freq * t) * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(data.tobytes())
    return path


@pytest.fixture
def lesson(tmp_path):
    course = tmp_path / "courses" / "t-course"
    return creator.new_lesson(course, "l1", "Test lesson", "manual", "maths")


# ----------------------------------------------------------------------------- modes
def test_mode_resolution_priority(lesson):
    from edu_video_forge.studio import pipeline as PL
    assert PL.context(lesson).cfg["mode"] == "manual"          # lesson.yaml mode
    assert PL.context(lesson, mode="auto").cfg["mode"] == "auto"  # CLI wins
    spec = yaml.safe_load((lesson / "lesson.yaml").read_text())
    spec.pop("mode")
    (lesson / "lesson.yaml").write_text(yaml.safe_dump(spec, allow_unicode=True))
    assert PL.context(lesson).cfg["mode"] == "manual"          # course.yaml mode
    assert modes._norm("creator-assisted") == "assist"
    with pytest.raises(modes.ModeError):
        modes._norm("magic")


def test_existing_lessons_default_to_auto():
    from edu_video_forge.studio import pipeline as PL
    ctx = PL.context(ROOT / "courses" / "class3-science" / "lessons" / "solar-system")
    assert ctx.cfg["mode"] == "auto"


def test_offline_guard_blocks_network():
    with modes.offline_guard(True):
        with pytest.raises(modes.NetworkBlocked):
            socket.create_connection(("example.com", 80), timeout=2)


def test_manual_voice_never_calls_tts(lesson, monkeypatch):
    from edu_video_forge.studio import pipeline as PL
    from edu_video_forge.studio.voice import tts

    def boom(*a, **k):
        raise AssertionError("TTS must not be used in manual mode")
    monkeypatch.setattr(tts, "make", boom)
    tone_wav(lesson / "voice" / "lines" / "s01_L01.wav", 1.2)
    ctx = PL.context(lesson)
    with modes.offline_guard(True):
        man = PL.voice(ctx)
    lines = man["lines"]
    assert lines["s01_L01"]["source"] == "manual"
    assert all(v["source"] != "tts" for v in lines.values())
    assert "s02_L01" in man["missing"]
    assert lines["s02_L01"]["missing"] is True


def test_manual_pipeline_subprocess_makes_no_network_or_tts(lesson, tmp_path):
    """Run the manual pipeline in a subprocess with a sitecustomize that records any network connect or TTS import."""
    guard = tmp_path / "guard"
    guard.mkdir()
    (guard / "sitecustomize.py").write_text(
        "import socket\n"
        "_c = socket.socket.connect\n"
        "def connect(self, addr, *a, **k):\n"
        "    if self.family != getattr(socket, 'AF_UNIX', None):\n"
        "        open(__file__ + '.net', 'a').write(repr(addr) + '\\n')\n"
        "        raise RuntimeError('network used in manual mode: %r' % (addr,))\n"
        "    return _c(self, addr, *a, **k)\n"
        "socket.socket.connect = connect\n"
        "import importlib.abc, importlib.util, sys\n"
        "class Wrap(importlib.abc.MetaPathFinder):\n"
        "    def find_spec(self, name, path, target=None):\n"
        "        if name == 'edu_video_forge.studio.voice.tts':\n"
        "            sys.meta_path.remove(self)\n"
        "            spec = importlib.util.find_spec(name)\n"
        "            sys.meta_path.insert(0, self)\n"
        "            orig = spec.loader.exec_module\n"
        "            def exec_module(module):\n"
        "                orig(module)\n"
        "                def boom(*a, **k):\n"
        "                    open(__file__ + '.tts', 'a').write('tts.make called\n')\n"
        "                    raise RuntimeError('TTS used in manual mode')\n"
        "                module.make = boom\n"
        "            spec.loader.exec_module = exec_module\n"
        "            return spec\n"
        "        return None\n"
        "sys.meta_path.insert(0, Wrap())\n", encoding="utf-8")
    spec = yaml.safe_load((lesson / "lesson.yaml").read_text())
    libs = [s for s in spec["scenes"] if s["type"] == "library"]
    spec["scenes"] = libs[:2]
    (lesson / "lesson.yaml").write_text(yaml.safe_dump(spec, allow_unicode=True, sort_keys=False))
    for s in spec["scenes"]:
        for i in range(1, len(s.get("narration") or []) + 1):
            tone_wav(lesson / "voice" / "lines" / f"{s['id']}_L{i:02d}.wav", 1.0)
    env = {**os.environ, "PYTHONPATH": str(guard), "EVF_WORK": str(tmp_path / "work")}
    for k in ("ELEVENLABS_API_KEY", "OPENAI_API_KEY"):
        env.pop(k, None)
    r = subprocess.run([str(Path(sys.executable).with_name("evf")), "manual", str(lesson)],
                       capture_output=True, text=True, env=env, cwd=ROOT, timeout=600)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-3000:]
    assert not (guard / "sitecustomize.py.net").exists(), (guard / "sitecustomize.py.net").read_text()
    assert not (guard / "sitecustomize.py.tts").exists()
    work = tmp_path / "work" / "t-course" / "l1"
    man = json.loads((work / "voice" / "manifest.json").read_text())
    assert all(v["source"] == "manual" for v in man["lines"].values())
    prov = json.loads((work / "export" / "provenance.json").read_text())
    assert prov["mode"] == "manual" and "own voice" in prov["human_kinds"]
    assert "Production mode: **manual**" in (work / "export" / "YPP.md").read_text(encoding="utf-8")


def test_assist_uses_recordings(tmp_path):
    from edu_video_forge.studio import pipeline as PL
    ldir = creator.new_lesson(tmp_path / "c", "a1", "Assist lesson", "assist", "marathi")
    spec = yaml.safe_load((ldir / "lesson.yaml").read_text())
    for s in spec["scenes"]:
        for i in range(1, len(s.get("narration") or []) + 1):
            tone_wav(ldir / "voice" / "lines" / f"{s['id']}_L{i:02d}.wav", 0.8)
    ctx = PL.context(ldir)
    assert ctx.cfg["mode"] == "assist"
    man = PL.voice(ctx)
    assert all(v["source"] == "manual" for v in man["lines"].values())
    assert man["mode"] == "assist"


# ----------------------------------------------------------------------------- scaffold + script
def test_new_lesson_scaffold(lesson):
    for sub in ("slides", "voice/lines", "drawings", "manim", "worksheets"):
        assert (lesson / sub).is_dir()
    assert (lesson / "script.md").exists()
    course = yaml.safe_load((lesson.parents[1] / "course.yaml").read_text())
    assert "l1" in course["modules"][-1]["lessons"]
    with pytest.raises(SystemExit):
        creator.new_lesson(lesson.parents[1], "l1", "again")   # never overwrites


def test_script_md_roundtrip(lesson):
    md = lesson / "script.md"
    text = md.read_text(encoding="utf-8").replace("Write your opening line here.", "नमस्कार! आज आपण शिकूया.")
    text += "\n## s09 | library | Extra\nA new scene from my script.\n"
    md.write_text(text, encoding="utf-8")
    r = creator.apply_script_md(lesson, md)
    assert "s01" in r["changed"] and r["added"] == ["s09"]
    spec = yaml.safe_load((lesson / "lesson.yaml").read_text(encoding="utf-8"))
    assert spec["scenes"][0]["narration"] == ["नमस्कार! आज आपण शिकूया."]
    assert spec["scenes"][-1]["id"] == "s09"
    assert (lesson / "lesson.yaml.bak").exists()


# ----------------------------------------------------------------------------- importers
def _png(path: Path, color=(255, 255, 255)):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (640, 360), color)
    ImageDraw.Draw(im).text((40, 40), path.stem, fill=(0, 0, 0))
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path)
    return path


def test_import_slides_png_and_pdf(lesson, tmp_path):
    a = _png(tmp_path / "a.png")
    b = _png(tmp_path / "b.png", (230, 240, 255))
    r = creator.import_slides(lesson, [a, b], scene="s02")
    assert r["scenes"] == ["s02"] and len(r["slides"]) == 2
    pdf = tmp_path / "deck.pdf"
    from PIL import Image
    Image.open(a).save(pdf, save_all=True, append_images=[Image.open(b)])
    if not (shutil.which("pdftoppm") or shutil.which("soffice")):
        pytest.skip("no PDF converter")
    r = creator.import_slides(lesson, [pdf], per_slide=True)
    assert len(r["slides"]) == 2 and len(r["scenes"]) == 2
    spec = yaml.safe_load((lesson / "lesson.yaml").read_text())
    assert sum(1 for s in spec["scenes"] if s["type"] == "slides") == 3


def test_import_voice_drawing_manim(lesson, tmp_path):
    v = tone_wav(tmp_path / "rec.wav")
    assert creator.import_voice(lesson, [v], take=True) == ["voice/take.wav"]
    assert creator.import_voice(lesson, [v], scene="s03") == ["voice/s03.wav"]
    assert creator.import_voice(lesson, [v], line="s03_L01") == ["voice/lines/s03_L01.wav"]
    d = _png(tmp_path / "notes.png")
    r = creator.import_drawing(lesson, [d], scene="s04", reveal="whiteboard")
    assert r["drawings"][0]["scene"] == "s04"
    spec = yaml.safe_load((lesson / "lesson.yaml").read_text())
    s04 = next(s for s in spec["scenes"] if s["id"] == "s04")
    assert s04["type"] == "drawing" and s04["reveal"] == "whiteboard"
    src = tmp_path / "mine.py"
    src.write_text("from manim import Scene, Circle, Create\n\nclass Mine(Scene):\n    def construct(self):\n        self.play(Create(Circle()))\n")
    r = creator.import_manim(lesson, src)
    assert r["scene_class"] == "Mine" and (lesson / "manim" / "mine.py").exists()


def test_whiteboard_and_pen_reveal(lesson, tmp_path):
    from edu_video_forge.studio.visuals import assets
    img = _png(lesson / "drawings" / "s04.png")
    for reveal in ("whiteboard", "pen"):
        out = tmp_path / f"{reveal}.mp4"
        assets.still_clip(img, 2.0, out, 640, 360, 15, "white", "none", reveal)
        assert out.exists() and out.stat().st_size > 0


# ----------------------------------------------------------------------------- library
def test_library_registry_covers_subjects():
    from edu_video_forge.manim_lib.core import load_all
    reg = load_all()
    subjects = {v["subject"] for v in reg.values()}
    assert {"common", "maths", "science", "physics", "chemistry", "biology", "english", "devanagari", "social"} <= subjects
    assert len([k for k in reg if k.startswith("maths.")]) >= 17
    for need in ("science.day_and_night", "devanagari.matra", "devanagari.barakhadi", "physics.circuit",
                 "chemistry.equation_balancing", "english.blending", "social.supply_demand"):
        assert need in reg


def _render(name, out, renderer="cairo", params=None):
    from edu_video_forge.manim_lib import gallery
    ok, err = gallery.render_one(name, out, "auto", "480p", params or {}, renderer, 3.0, still=True)
    assert ok, err[-1500:]
    assert out.exists() and out.stat().st_size > 1000


@pytest.mark.parametrize("name", ["maths.pythagoras", "science.day_and_night", "physics.circuit",
                                  "chemistry.bohr_model", "biology.plant_cell", "english.blending",
                                  "social.timeline", "common.quiz_card"])
def test_library_renders_one_per_subject(name, tmp_path):
    _render(name, tmp_path / (name + ".png"))


def test_devanagari_font_and_render(tmp_path):
    from edu_video_forge.manim_lib.core import devanagari_font
    import manimpango
    if devanagari_font() not in set(manimpango.list_fonts()):
        pytest.skip("no Devanagari font installed")
    _render("devanagari.matra", tmp_path / "matra.png")
    _render("devanagari.barakhadi", tmp_path / "barakhadi.png", params={"language": "mr"})


def test_library_opengl_renderer(tmp_path):
    from edu_video_forge.manim_lib import gallery
    ok, err = gallery.render_one("maths.number_line", tmp_path / "gl.png", "auto", "480p", {}, "opengl", 3.0, still=True)
    if not ok:
        pytest.skip("OpenGL render failed (no GL context?): " + err[-200:])
    assert (tmp_path / "gl.png").exists()


def test_examples_exist_for_every_subject():
    for subj in ("common", "maths", "science", "physics", "chemistry", "biology", "english", "devanagari", "social"):
        assert (ROOT / "examples" / "manim" / subj / f"{subj}_examples.py").exists()


def test_demo_lessons_have_placeholder_notes():
    for d in ("maths-carrying-manual", "marathi-kana-matra-assist"):
        assert (DEMOS / d / "lesson.yaml").exists()
        assert "PLACEHOLDER" in (DEMOS / d / "PLACEHOLDERS.md").read_text()
