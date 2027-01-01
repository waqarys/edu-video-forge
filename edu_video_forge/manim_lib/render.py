"""Render one library template (called by the lesson pipeline, the gallery and `evf manim preview`).

    python -m edu_video_forge.manim_lib.render params.json

params.json: {"template": "maths.number_line", "params": {...}, "duration": 8, "fps": 30, "width": 1920,
              "height": 1080, "theme": "auto", "lesson_id": "...", "out": "clip.mp4" | "frame.png",
              "renderer": "cairo" | "opengl", "still": false}
The params file path is passed to the scene through EVF_LIB_PARAMS.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from manim import config

from .core import LessonScene, resolve


def render(spec: dict) -> Path:
    out = Path(spec["out"])
    os.environ["EVF_LIB_PARAMS"] = str(Path(spec["_params_file"]).resolve()) if spec.get("_params_file") else ""
    config.pixel_width, config.pixel_height = int(spec.get("width", 1920)), int(spec.get("height", 1080))
    config.frame_rate = int(spec.get("fps", 30))
    config.media_dir = str(out.parent / f"_manim_lib_{out.stem}")
    config.output_file = out.stem
    config.disable_caching = True
    config.verbosity = "ERROR"
    config.progress_bar = "none"
    still = bool(spec.get("still")) or out.suffix.lower() == ".png"
    config.write_to_movie = not still
    config.save_last_frame = still
    if spec.get("renderer") == "opengl":
        config.renderer = "opengl"
        config.preview = False
    resolve(spec["template"])
    scene = LessonScene()
    scene.render()
    produced = Path(scene.renderer.file_writer.image_file_path if still
                    else scene.renderer.file_writer.movie_file_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    produced.replace(out)
    return out


def main(argv=None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    pf = Path(argv[0])
    spec = json.loads(pf.read_text(encoding="utf-8"))
    spec["_params_file"] = str(pf)
    render(spec)
    return 0


if __name__ == "__main__":
    sys.exit(main())
