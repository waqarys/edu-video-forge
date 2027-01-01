"""Standalone examples for the social templates of the edu-video-forge Manim library.

Render one (from the repo root):
    uv run manim -qh examples/manim/social/social_examples.py Timeline
Low-resolution preview of the last frame:
    uv run manim -ql -s examples/manim/social/social_examples.py <ClassName>
OpenGL renderer:
    uv run manim --renderer opengl -qh examples/manim/social/social_examples.py Timeline

Change "params" on a class to use your own numbers, words or language, or pick a theme:
    params = {"title": "...", "theme": "chalkboard"}   # slate, chalkboard, notebook, sunshine, ocean, berry
"""
from edu_video_forge.manim_lib import LessonScene
from edu_video_forge.manim_lib.core import load_all

load_all()

class Timeline(LessonScene):
    template = "social.timeline"
    params = {}  # your own values here


class Compass(LessonScene):
    template = "social.compass"
    params = {}  # your own values here


class LatitudeLongitude(LessonScene):
    template = "social.latitude_longitude"
    params = {}  # your own values here


class SupplyDemand(LessonScene):
    template = "social.supply_demand"
    params = {}  # your own values here


class Flowchart(LessonScene):
    template = "social.flowchart"
    params = {}  # your own values here


class Binary(LessonScene):
    template = "social.binary"
    params = {}  # your own values here


class Sorting(LessonScene):
    template = "social.sorting"
    params = {}  # your own values here
