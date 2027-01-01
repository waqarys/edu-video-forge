"""Course -> module (playlist / Udemy section) -> lesson (video / lecture) -> scene -> narration line.

Files:
  courses/<course>/course.yaml                 course + modules + defaults (target, voice mode, config)
  courses/<course>/lessons/<lesson>/lesson.yaml   scenes; code/, captures/, clips/, voice/, recordings/ beside it
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from .config import load_yaml

VOICE_MODES = ("tts", "own", "camera")
TARGETS = ("youtube", "udemy")
SCENE_TYPES = ("title", "agenda", "concept", "dsa", "code", "terminal", "ide", "colab", "jupyter", "capture",
               "blender", "broll", "recap", "quiz", "outro", "facecam", "webgl", "shader",
               "slides", "drawing", "manim", "library")
CAMERA_LAYOUTS = ("off", "pip", "full", "side")


class SpecError(ValueError):
    pass


@dataclass
class Line:
    id: str
    text: str
    voice: str            # resolved voice mode for this line
    scene: str
    index: int            # 1-based within scene
    say: str | None = None  # optional pronunciation override for TTS


@dataclass
class Scene:
    id: str
    type: str
    title: str
    data: dict
    lines: list[Line]
    voice: str
    camera: str = "off"
    transition: str | None = None
    chapter: str | None = None

    @property
    def text(self) -> str:
        return " ".join(l.text for l in self.lines)


@dataclass
class Lesson:
    id: str
    title: str
    dir: Path
    course: "Course | None"
    module: str | None
    target: str
    voice: str
    scenes: list[Scene]
    meta: dict = field(default_factory=dict)
    config: dict = field(default_factory=dict)

    @property
    def lines(self) -> list[Line]:
        return [l for s in self.scenes for l in s.lines]

    @property
    def slug(self) -> str:
        return f"{self.course.id}__{self.id}" if self.course else self.id


@dataclass
class Module:
    id: str
    title: str
    lessons: list[str]
    description: str = ""


@dataclass
class Course:
    id: str
    title: str
    dir: Path
    target: str
    voice: str
    modules: list[Module]
    meta: dict
    defaults: dict

    def lesson_dirs(self) -> list[tuple[Module, Path]]:
        return [(m, self.dir / "lessons" / l) for m in self.modules for l in m.lessons]


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def _check(cond, msg):
    if not cond:
        raise SpecError(msg)


def load_course(path: Path) -> Course:
    path = Path(path)
    f = path / "course.yaml" if path.is_dir() else path
    d = load_yaml(f)
    _check("title" in d, f"{f}: course needs a title")
    target = d.get("target", "youtube")
    _check(target in TARGETS, f"{f}: target must be one of {TARGETS}")
    voice = d.get("voice", "tts")
    _check(voice in VOICE_MODES, f"{f}: voice must be one of {VOICE_MODES}")
    mods = []
    for i, m in enumerate(d.get("modules") or [], 1):
        _check("title" in m, f"{f}: module #{i} needs a title")
        mods.append(Module(id=m.get("id") or f"m{i:02d}-{slugify(m['title'])}", title=m["title"],
                           lessons=[str(x) for x in (m.get("lessons") or [])], description=m.get("description", "")))
    meta = {k: v for k, v in d.items() if k not in ("modules", "defaults")}
    return Course(id=d.get("id") or f.parent.name, title=d["title"], dir=f.parent, target=target, voice=voice,
                  modules=mods, meta=meta, defaults=d.get("defaults") or {})


def find_course(lesson_dir: Path) -> Course | None:
    for p in [lesson_dir, *lesson_dir.parents]:
        if (p / "course.yaml").exists():
            return load_course(p)
    return None


def _norm_lines(raw, scene_id: str, scene_voice: str) -> list[Line]:
    if raw is None:
        return []
    if isinstance(raw, str):
        raw = [s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'`])", raw.strip()) if s]
    out = []
    for k, item in enumerate(raw, 1):
        if isinstance(item, str):
            text, voice, say = item, scene_voice, None
        else:
            _check("text" in item, f"scene {scene_id}: narration line #{k} needs text")
            text, voice, say = item["text"], item.get("voice", scene_voice), item.get("say")
        _check(voice in VOICE_MODES, f"scene {scene_id} line {k}: voice must be one of {VOICE_MODES}")
        out.append(Line(id=f"{scene_id}_L{k:02d}", text=" ".join(str(text).split()), voice=voice, scene=scene_id,
                        index=k, say=say))
    return out


def load_lesson(path: Path, course: Course | None = None, module: str | None = None) -> Lesson:
    path = Path(path)
    f = path / "lesson.yaml" if path.is_dir() else path
    _check(f.exists(), f"lesson spec not found: {f}")
    d = load_yaml(f)
    course = course or find_course(f.parent)
    _check("title" in d, f"{f}: lesson needs a title")
    target = d.get("target") or (course.target if course else "youtube")
    _check(target in TARGETS, f"{f}: target must be one of {TARGETS}")
    voice = d.get("voice") or (course.voice if course else "tts")
    _check(voice in VOICE_MODES, f"{f}: voice must be one of {VOICE_MODES}")
    if module is None and course:
        module = next((m.id for m in course.modules if f.parent.name in m.lessons), None)
    scenes, seen = [], set()
    for i, s in enumerate(d.get("scenes") or [], 1):
        _check(isinstance(s, dict) and "type" in s, f"{f}: scene #{i} needs a type")
        _check(s["type"] in SCENE_TYPES, f"{f}: scene #{i} type '{s['type']}' not in {SCENE_TYPES}")
        sid = s.get("id") or f"s{i:02d}"
        _check(sid not in seen, f"{f}: duplicate scene id {sid}")
        seen.add(sid)
        sv = s.get("voice", voice)
        _check(sv in VOICE_MODES, f"{f}: scene {sid} voice must be one of {VOICE_MODES}")
        cam = s.get("camera", "pip" if sv == "camera" and s["type"] != "facecam" else ("full" if s["type"] == "facecam" else "off"))
        _check(cam in CAMERA_LAYOUTS, f"{f}: scene {sid} camera must be one of {CAMERA_LAYOUTS}")
        data = {k: v for k, v in s.items() if k not in ("id", "type", "narration", "voice", "camera", "transition", "chapter")}
        title = s.get("title") or s.get("heading") or s["type"].title()
        scenes.append(Scene(id=sid, type=s["type"], title=str(title), data=data,
                            lines=_norm_lines(s.get("narration"), sid, sv), voice=sv, camera=cam,
                            transition=s.get("transition"), chapter=s.get("chapter")))
    _check(scenes, f"{f}: lesson has no scenes")
    meta = {k: v for k, v in d.items() if k not in ("scenes", "config")}
    return Lesson(id=d.get("id") or f.parent.name, title=d["title"], dir=f.parent, course=course, module=module,
                  target=target, voice=voice, scenes=scenes, meta=meta, config=d.get("config") or {})


def voice_modes_used(lesson: Lesson) -> set[str]:
    return {l.voice for l in lesson.lines}
