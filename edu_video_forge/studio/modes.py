"""Production modes: manual (no AI at all), assist (AI only assembles YOUR assets), auto (existing pipeline).

Resolution (highest first): CLI `--mode` > lesson.yaml `mode:` > course.yaml `mode:` > studio.yaml `mode:` > auto.

manual  No LLM, no TTS, no network. You write the script, record your voice, bring slides, tablet drawings,
        hand-written Manim scenes and CapCut edits; evf assembles, times, captions, checks and packages.
        TTS only if you explicitly opt in (`allow_tts: true` in the lesson/course or `--allow-tts`).
assist  Same inputs, but the studio may use local Whisper to align your single-take recording, tighten timing,
        suggest scene splits and write captions/chapters/metadata from YOUR script. It never invents teaching
        content, and every machine-made piece is listed in export/ASSIST_REVIEW.md for you to approve.
auto    The existing pipeline, unchanged.
"""
from __future__ import annotations

import socket
from contextlib import contextmanager
from pathlib import Path

MODES = ("manual", "assist", "auto")


class ModeError(ValueError):
    pass


def _norm(v) -> str | None:
    if v is None:
        return None
    v = str(v).strip().lower()
    if v in ("creator", "creator-assisted", "assisted"):
        v = "assist"
    if v not in MODES:
        raise ModeError(f"mode must be one of {MODES}, got {v!r}")
    return v


def resolve_mode(lesson, cfg: dict | None = None, cli_mode: str | None = None) -> str:
    course_mode = lesson.course.meta.get("mode") if getattr(lesson, "course", None) else None
    for v in (cli_mode, lesson.meta.get("mode"), course_mode, (cfg or {}).get("mode")):
        m = _norm(v)
        if m:
            return m
    return "auto"


def allow_tts(lesson, cfg: dict | None = None, cli_allow: bool = False) -> bool:
    course = lesson.course.meta.get("allow_tts") if getattr(lesson, "course", None) else None
    return bool(cli_allow or lesson.meta.get("allow_tts") or course or (cfg or {}).get("allow_tts"))


def is_manual(cfg: dict | None) -> bool:
    return (cfg or {}).get("mode", "auto") == "manual"


def no_tts(cfg: dict | None) -> bool:
    """True when the voice stage must not synthesise anything (manual mode without explicit TTS opt-in)."""
    cfg = cfg or {}
    return cfg.get("mode") == "manual" and not cfg.get("allow_tts")


class NetworkBlocked(RuntimeError):
    pass


@contextmanager
def offline_guard(enabled: bool = True):
    """Refuse every outbound network connection while active (manual mode). Local files and subprocesses are fine."""
    if not enabled:
        yield
        return
    orig_connect = socket.socket.connect
    orig_connect_ex = socket.socket.connect_ex
    orig_create = socket.create_connection

    def guard(self, address, *a, **k):
        if self.family == getattr(socket, "AF_UNIX", None):
            return orig_connect(self, address, *a, **k)
        raise NetworkBlocked(f"manual mode is offline: blocked a network connection to {address!r}")

    def guard_ex(self, address, *a, **k):
        if self.family == getattr(socket, "AF_UNIX", None):
            return orig_connect_ex(self, address, *a, **k)
        raise NetworkBlocked(f"manual mode is offline: blocked a network connection to {address!r}")

    def guard_create(address, *a, **k):
        raise NetworkBlocked(f"manual mode is offline: blocked a network connection to {address!r}")

    socket.socket.connect = guard
    socket.socket.connect_ex = guard_ex
    socket.create_connection = guard_create
    try:
        yield
    finally:
        socket.socket.connect = orig_connect
        socket.socket.connect_ex = orig_connect_ex
        socket.create_connection = orig_create


# ------------------------------------------------------------------------------------------ provenance
SLIDE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
DRAW_EXT = {".png", ".jpg", ".jpeg", ".svg", ".webp"}
VIDEO_EXT = {".mp4", ".mov", ".mkv", ".webm", ".avi"}
AUDIO_EXT = {".wav", ".m4a", ".mp3", ".flac", ".aac", ".ogg", ".aiff", ".aif", ".mp4", ".mov", ".mkv"}


def _files(folder: Path, exts: set) -> list[Path]:
    if not folder.exists():
        return []
    return sorted(p for p in folder.rglob("*") if p.is_file() and p.suffix.lower() in exts)


def human_assets(lesson, work: Path | None = None, man: dict | None = None) -> dict:
    """Which human-made assets this lesson uses (for review + YPP credit)."""
    d = lesson.dir
    lines = (man or {}).get("lines", {})
    own_voice = sum(1 for v in lines.values() if v.get("source") in ("own", "camera", "pickup", "manual"))
    voice_files = _files(d / "voice", AUDIO_EXT) + _files(d / "recordings", AUDIO_EXT | VIDEO_EXT)
    slides = [s for s in lesson.scenes if s.type == "slides"]
    drawings = [s for s in lesson.scenes if s.type == "drawing"]
    custom = [s for s in lesson.scenes if s.type == "manim"]
    library = [s for s in lesson.scenes if s.type == "library"]
    captures = [s for s in lesson.scenes if s.type in ("capture", "ide", "colab", "jupyter")]
    camera = [s for s in lesson.scenes if s.type == "facecam" or s.camera != "off"]
    tablet = _files(d / "drawings", DRAW_EXT | VIDEO_EXT)
    slide_files = _files(d / "slides", SLIDE_EXT | {".pdf", ".pptx"})
    capcut = None
    if work:
        from .util import read_json
        capcut = read_json(Path(work) / "capcut_final.json")
    signoff = bool((lesson.meta.get("human") or {}).get("edit_signoff")) or bool(work and (Path(work) / "human_signoff.json").exists())
    return {
        "own_voice_lines": own_voice,
        "voice_files": [str(p.relative_to(d)) for p in voice_files],
        "slides_scenes": [s.id for s in slides],
        "slide_files": [str(p.relative_to(d)) for p in slide_files],
        "drawing_scenes": [s.id for s in drawings],
        "drawing_files": [str(p.relative_to(d)) for p in tablet],
        "custom_manim_scenes": [s.id for s in custom],
        "library_scenes": [s.id for s in library],
        "screen_captures": [s.id for s in captures],
        "camera_scenes": [s.id for s in camera],
        "capcut_final": (capcut or {}).get("file"),
        "edit_signoff": signoff,
    }


def provenance(lesson, cfg: dict, work: Path, man: dict | None = None) -> dict:
    mode = cfg.get("mode", "auto")
    assets = human_assets(lesson, work, man)
    ai = []
    lines = (man or {}).get("lines", {})
    tts = [k for k, v in lines.items() if v.get("source") == "tts"]
    if tts:
        ai.append({"piece": "tts narration", "lines": len(tts), "note": "synthetic voice"})
    if mode == "assist":
        ai += [{"piece": "captions", "note": "timed from your script and your recordings"},
               {"piece": "chapters + YouTube metadata", "note": "built from your scene titles and summary"},
               {"piece": "timing", "note": "scene lengths follow your narration"}]
        if (work / "assist_suggestions.json").exists():
            ai.append({"piece": "scene split suggestions", "note": "suggestions only, never applied automatically"})
    human_kinds = [k for k, v in (("own voice", assets["own_voice_lines"] or assets["voice_files"]),
                                  ("slides", assets["slides_scenes"]), ("tablet drawings", assets["drawing_scenes"]),
                                  ("hand-written Manim", assets["custom_manim_scenes"]),
                                  ("screen/pen recordings", assets["screen_captures"]),
                                  ("camera", assets["camera_scenes"]), ("CapCut edit", assets["capcut_final"]),
                                  ("edit sign-off", assets["edit_signoff"])) if v]
    return {"mode": mode, "allow_tts": bool(cfg.get("allow_tts")), "human_assets": assets,
            "human_kinds": human_kinds, "ai_pieces": ai}
