"""Human-in-the-loop upgrades: OBS presets, human-hook teleprompter, CapCut retention markers, reach pack."""
import csv
import json

import numpy as np
import soundfile as sf

from conftest import varied_scenes
from edu_video_forge.studio import layout
from edu_video_forge.studio import plan as P
from edu_video_forge.studio.package import edit, hooks, obs, reach, retention

NEW_SCENES = ["Human Hook (full-screen, 15-30 s)", "PiP Webcam + Canvas", "Live WebGL + Face PiP",
              "Split-Screen Worked Example", "Human Outro + Worksheet CTA"]
BT = chr(96)


def lesson_dict(**kw):
    d = {"title": "Rainbows: how light bends", "summary": "Why rainbows form.", "hook": "Why is the sky blue but rainbows colourful?",
         "worksheet": "worksheets/w.md", "tags": ["rainbow", "light", "class 3 science", "extra"],
         "thumbnail": {"text": "Rainbow Secret Revealed Today Now"}, "grade": "Class 3", "board": "ICSE",
         "scenes": varied_scenes()}
    d.update(kw)
    return d


def test_obs_presets_keep_old_scenes_and_add_human_layouts(tmp_path):
    page = tmp_path / "s04.html"
    doc = json.loads(obs.write(tmp_path / "c.json", tmp_path / "t.txt", tmp_path / "t.html", 1920, 1080, os_name="windows",
                               canvas_file=tmp_path / "lesson.mp4", webgl_page=page).read_text())
    order = [s["name"] for s in doc["scene_order"]]
    assert order[0] == "Face + Teleprompter (camera mode)" and "Screen + Face PiP" in order
    assert all(n in order for n in NEW_SCENES)
    src = {s["name"]: s for s in doc["sources"]}
    assert src["Live WebGL (Browser Source)"]["id"] == "browser_source"
    assert src["Live WebGL (Browser Source)"]["settings"]["local_file"] == str(page)
    assert src["Lesson canvas (rendered clip)"]["id"] == "ffmpeg_source"
    assert src["Hook prompts (text)"]["settings"]["file"] == str(tmp_path / "hooks.txt")
    assert src["Worksheet CTA (text)"]["settings"]["file"] == str(tmp_path / "cta.txt")
    pip = next(i for i in src["PiP Webcam + Canvas"]["settings"]["items"] if i["name"] == "Face cam")
    fx, fy, fw, fh = layout.pip_geometry(1920, 1080)["face"]
    assert (pip["pos"]["x"], pip["pos"]["y"], pip["bounds"]["x"]) == (fx, fy, fw)
    canvas = next(i for i in src["Live WebGL + Face PiP"]["settings"]["items"] if i["name"] != "Face cam")
    assert not layout.overlaps((canvas["pos"]["x"], canvas["pos"]["y"], canvas["bounds"]["x"], canvas["bounds"]["y"]), (fx, fy, fw, fh))
    split = src["Split-Screen Worked Example"]["settings"]["items"]
    assert split[0]["bounds"]["x"] + split[1]["bounds"]["x"] == 1920
    mac = json.loads(obs.write(tmp_path / "m.json", tmp_path / "t.txt", tmp_path / "t.html", os_name="mac").read_text())
    msrc = {s["name"]: s for s in mac["sources"]}
    assert msrc["Hook prompts (text)"]["settings"]["text_file"].endswith("hooks.txt")
    assert msrc["Live WebGL (Browser Source)"]["settings"]["url"]


def test_hooks_plan_intro_popins_outro(make_course, tmp_path, cfg):
    c, ls, _ = make_course({"one": lesson_dict()})
    lesson = ls["one"]
    h = hooks.build(lesson, P.build(lesson, cfg), cfg)
    i = h["intro"]
    assert i["lines"][0] == "Why is the sky blue but rainbows colourful?"
    assert 10 <= i["seconds"] <= 35 and i["scene"].startswith("Human Hook")
    assert "quiz" in " ".join(i["lines"]).lower() and "worksheet" in " ".join(i["lines"]).lower()
    assert h["pop_ins"] and h["pop_ins"][0]["scene"] == "PiP Webcam + Canvas"
    assert any("worksheet" in x.lower() for x in h["outro"]["lines"]) and h["outro"]["cta"].startswith("Free worksheet")
    out = hooks.write(lesson, None, tmp_path / "rec", cfg)
    md = (tmp_path / "rec" / "human_hooks.md").read_text(encoding="utf-8")
    assert "Human Hook" in md and f"{BT}recordings/hook.mov{BT}" in md and chr(167) not in md
    assert (tmp_path / "rec" / "hooks.txt").read_text(encoding="utf-8").startswith("—— HOOK")
    assert (tmp_path / "rec" / "cta.txt").exists() and out["intro"]["lines"]


def test_hook_draft_without_agenda_or_hook(make_course, cfg):
    c, ls, _ = make_course({"one": {"title": "Fractions: halves", "scenes": [
        {"type": "concept", "title": "Halves", "bullets": ["a"], "narration": ["Half means two equal parts."]}]}})
    h = hooks.build(ls["one"], None, cfg)
    assert h["intro"]["lines"][0].startswith("Ever wondered about Fractions") and h["intro"]["seconds"] >= 5
    assert h["outro"]["cta"] == "Next lesson in the playlist"


def plan_of(*scenes):
    out, t = [], 0.0
    for i, (typ, dur, chapter) in enumerate(scenes):
        out.append({"id": f"s{i + 1:02d}", "type": typ, "start": t, "duration": dur, "chapter": chapter, "title": chapter})
        t += dur
    return {"total": t, "scenes": out}


def test_hook_check():
    slow = plan_of(("blender", 6, "Intro"), ("title", 6, "Intro"), ("agenda", 8, "Plan"), ("concept", 60, "Idea"))
    assert not retention.hook_check(slow)["ok"] and "trim" in retention.hook_check(slow)["note"]
    face = plan_of(("facecam", 20, "Hook"), ("title", 6, "Intro"))
    assert retention.hook_check(face)["ok"] and retention.hook_check(face)["face_in_hook"]
    fast = plan_of(("title", 4, "Intro"), ("concept", 60, "Idea"))
    assert retention.hook_check(fast)["ok"]


def test_retention_markers_and_files(make_course, tmp_path, cfg):
    scenes = [{"type": "title", "title": "T"},
              {"type": "concept", "title": "Long idea", "bullets": ["a"], "narration": ["word " * 600]},
              {"type": "quiz", "title": "Quiz", "question": "q?", "options": ["a", "b"], "answer": 0, "narration": ["Pick one."]},
              {"type": "blender", "title": "3D", "seconds": 5},
              {"type": "outro", "title": "Bye", "narration": ["Bye now."]}]
    c, ls, _ = make_course({"one": {"title": "Long", "scenes": scenes}})
    lesson = ls["one"]
    plan = P.build(lesson, cfg)
    chs = P.chapters(plan)
    ms = retention.markers(lesson, plan, chs, cfg)
    kinds = [m["kind"] for m in ms]
    assert kinds[0] == "hook" and {"chapter", "insert", "quiz", "cta", "broll"} <= set(kinds)
    assert all(b["t"] >= a["t"] for a, b in zip(ms, ms[1:]))
    ch_t = {m["t"] for m in ms if m["kind"] == "chapter"}
    assert not any(m["kind"] == "switch" and m["t"] in ch_t for m in ms)
    ins = [m for m in ms if m["kind"] == "insert"]
    assert len(ins) >= 2 and all(m["label"].startswith("INSERT") for m in ins)
    res = retention.write(lesson, plan, chs, tmp_path / "edit", cfg)
    rows = list(csv.reader(open(tmp_path / "edit" / "capcut" / "markers.csv", encoding="utf-8")))
    assert rows[0] == ["timecode", "seconds", "kind", "label", "note", "sfx"] and len(rows) == len(ms) + 1
    srt = (tmp_path / "edit" / "capcut" / "markers.srt").read_text(encoding="utf-8")
    assert srt.count("-->") == len(ms) and "[HOOK 0-15s]" in srt
    assert "10-minute CapCut" in (tmp_path / "edit" / "capcut" / "RETENTION.md").read_text(encoding="utf-8")
    pre = json.loads((tmp_path / "edit" / "capcut" / "export_presets.json").read_text())
    assert pre["shorts_vertical"]["resolution"] == "1080x1920" and pre["youtube_1080p60"]["fps"] == 60
    assert json.loads((tmp_path / "edit" / "retention.json").read_text())["counts"] == res["counts"]


def test_reach_titles_description_thumbnail_shorts(make_course, cfg):
    les = {"one": lesson_dict(format="complete-chapter", keyword="rainbow science"),
           "two": lesson_dict(title="Shadows: light and dark", thumbnail={"text": "Shadow Trick"})}
    c, ls, _ = make_course(les, {"playlist_url": "https://youtube.com/playlist?list=X"})
    one = ls["one"]
    plan = P.build(one, cfg)
    chs = P.chapters(plan)
    ts = reach.titles(one)
    assert len(ts) == 3 and all(len(t) <= 70 for t in ts)
    assert ts[0].startswith("Rainbows") and "Complete Chapter" in ts[0] and "Class 3 ICSE" in ts[0]
    assert ts[1].startswith("Rainbow science")
    d = reach.description(one, chs, {"channel": {"youtube_url": "https://youtube.com/@x"}})
    assert d.startswith("Why rainbows form.") and "Free practice worksheet" in d and "0:00 " in d
    assert "list=X" in d and "sub_confirmation=1" in d
    assert d.strip().splitlines()[-1].count("#") == 3
    b1 = reach.thumbnail_brief(one, list(ls.values()))
    b2 = reach.thumbnail_brief(ls["two"], list(ls.values()))
    assert b1["text"] == "Rainbow Secret Revealed Today" and b1["layout"] != b2["layout"] and b1["palette"] != b2["palette"]
    sh = reach.shorts_plan(one, plan)
    assert 1 <= len(sh) <= 2 and all(s["playlist"] == "none" and s["seconds"] <= 55 for s in sh)
    assert sh[0]["type"] == "quiz" or any(s["type"] in ("webgl", "shader", "dsa") for s in sh)


def test_reach_write(make_course, tmp_path, cfg):
    c, ls, _ = make_course({"one": lesson_dict()})
    one = ls["one"]
    plan = P.build(one, cfg)
    r = reach.write(one, plan, P.chapters(plan), cfg, tmp_path / "export")
    md = (tmp_path / "export" / "reach.md").read_text(encoding="utf-8")
    assert "Title options" in md and "Thumbnail brief" in md and BT * 3 in md and "not in the course playlist" in md
    assert json.loads((tmp_path / "export" / "reach.json").read_text())["titles"] == r["titles"]


def test_edit_package_includes_retention_and_obs_presets(make_course, tmp_path, cfg):
    c, ls, _ = make_course({"one": lesson_dict()}, files={"lessons/one/recording/webgl/s03.html": "<html></html>"})
    lesson = ls["one"]
    plan = P.build(lesson, cfg)
    vis = {}
    for s in plan["scenes"]:
        f = tmp_path / "vis" / f"{s['id']}.mp4"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(b"\x00")
        vis[s["id"]] = {"path": str(f), "route": "webgl" if s["type"] == "webgl" else "manim"}
    voice = tmp_path / "voice.wav"
    sf.write(voice, np.zeros(int(plan["total"] * 48000) + 10, dtype="float32"), 48000)
    ed = edit.build(lesson, cfg, plan, vis, {"stems": {"voice": voice}}, P.chapters(plan), tmp_path / "export", tmp_path / "work")
    assert (ed / "capcut" / "markers.csv").exists() and (ed / "capcut" / "RETENTION.md").exists()
    assert (ed / "retention.json").exists() and "RETENTION.md" in (ed / "README.txt").read_text(encoding="utf-8")
    doc = json.loads((ed / "obs" / "edu-video-forge.json").read_text())
    assert all(n in [s["name"] for s in doc["scene_order"]] for n in NEW_SCENES)
    live = next(s for s in doc["sources"] if s["name"] == "Live WebGL (Browser Source)")
    assert live["settings"]["local_file"].endswith("s03.html")
