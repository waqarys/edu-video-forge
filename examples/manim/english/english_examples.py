"""Standalone examples for the english templates of the edu-video-forge Manim library.

Render one (from the repo root):
    uv run manim -qh examples/manim/english/english_examples.py PhonicsReveal
Low-resolution preview of the last frame:
    uv run manim -ql -s examples/manim/english/english_examples.py <ClassName>
OpenGL renderer:
    uv run manim --renderer opengl -qh examples/manim/english/english_examples.py PhonicsReveal

Change "params" on a class to use your own numbers, words or language, or pick a theme:
    params = {"title": "...", "theme": "chalkboard"}   # slate, chalkboard, notebook, sunshine, ocean, berry
"""
from edu_video_forge.manim_lib import LessonScene
from edu_video_forge.manim_lib.core import load_all

load_all()

class PhonicsReveal(LessonScene):
    template = "english.phonics_reveal"
    params = {}  # your own values here


class Blending(LessonScene):
    template = "english.blending"
    params = {}  # your own values here


class WordBuilding(LessonScene):
    template = "english.word_building"
    params = {}  # your own values here


class PartsOfSpeech(LessonScene):
    template = "english.parts_of_speech"
    params = {}  # your own values here


class TenseChange(LessonScene):
    template = "english.tense_change"
    params = {}  # your own values here


class VocabularyCard(LessonScene):
    template = "english.vocabulary_card"
    params = {}  # your own values here


class ReadingKaraoke(LessonScene):
    template = "english.reading_karaoke"
    params = {}  # your own values here
