"""Standalone examples for the science templates of the edu-video-forge Manim library.

Render one (from the repo root):
    uv run manim -qh examples/manim/science/science_examples.py PlantParts
Low-resolution preview of the last frame:
    uv run manim -ql -s examples/manim/science/science_examples.py <ClassName>
OpenGL renderer:
    uv run manim --renderer opengl -qh examples/manim/science/science_examples.py PlantParts

Change "params" on a class to use your own numbers, words or language, or pick a theme:
    params = {"title": "...", "theme": "chalkboard"}   # slate, chalkboard, notebook, sunshine, ocean, berry
"""
from edu_video_forge.manim_lib import LessonScene
from edu_video_forge.manim_lib.core import load_all

load_all()

class PlantParts(LessonScene):
    template = "science.plant_parts"
    params = {}  # your own values here


class BodySystems(LessonScene):
    template = "science.body_systems"
    params = {}  # your own values here


class LifeCycle(LessonScene):
    template = "science.life_cycle"
    params = {}  # your own values here


class WaterCycle(LessonScene):
    template = "science.water_cycle"
    params = {}  # your own values here


class StatesOfMatter(LessonScene):
    template = "science.states_of_matter"
    params = {}  # your own values here


class FoodChain(LessonScene):
    template = "science.food_chain"
    params = {}  # your own values here


class SolarSystem(LessonScene):
    template = "science.solar_system"
    params = {}  # your own values here


class DayAndNight(LessonScene):
    template = "science.day_and_night"
    params = {}  # your own values here
