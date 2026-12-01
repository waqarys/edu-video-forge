"""Config cascade: repo studio.yaml  <-  course.yaml `defaults`  <-  lesson.yaml `config`  <-  CLI flags.

Target profiles (youtube / udemy) are merged in between so a course can say `target: udemy` and get
Udemy-compliant video/audio/length rules without repeating them.
"""
from __future__ import annotations

import copy
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]   # repo root (edu_video_forge/studio/config.py)


def deep_merge(base: dict, over: dict | None) -> dict:
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def load_yaml(path: Path) -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}


def base_config(path: Path | None = None) -> dict:
    return load_yaml(path or ROOT / "studio.yaml")


def resolve(base: dict, target: str, course_defaults: dict | None, lesson_cfg: dict | None,
            cli: dict | None = None) -> dict:
    prof = base.get("targets", {}).get(target, {})
    cfg = deep_merge(base, prof)
    cfg = deep_merge(cfg, course_defaults)
    cfg = deep_merge(cfg, lesson_cfg)
    cfg = deep_merge(cfg, cli)
    cfg["target"] = target
    cfg.setdefault("brand", "practical_guide")
    try:                                         # channel identity: brand profile <- studio.yaml/course/lesson
        from .visuals.theme import load_profile
        cfg["channel"] = {**load_profile(cfg["brand"])["channel"], **{k: v for k, v in (cfg.get("channel") or {}).items() if v}}
    except Exception:
        cfg.setdefault("channel", {})
    q = cfg["video"].get("quality", "1080p")
    cfg["video"]["width"], cfg["video"]["height"] = {"720p": (1280, 720), "1080p": (1920, 1080),
                                                     "1440p": (2560, 1440), "4k": (3840, 2160)}[q]
    return cfg
