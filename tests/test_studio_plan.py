from edu_video_forge.studio import plan as P
from edu_video_forge.studio.config import ROOT, base_config, resolve
from edu_video_forge.studio.spec import load_lesson

SAMPLE = ROOT / "courses/dsa-java/lessons/two-sum"


def setup():
    l = load_lesson(SAMPLE)
    return l, resolve(base_config(), l.target, l.course.defaults, l.config, None)


def test_estimated_plan_is_contiguous_and_marks_estimates():
    l, cfg = setup()
    pl = P.build(l, cfg)
    assert pl["estimated"]
    t = 0.0
    for s in pl["scenes"]:
        assert abs(s["start"] - t) < 1e-6
        t += s["duration"]
    assert abs(pl["total"] - t) < 1e-3
    assert pl["scenes"][-1]["transition"] == "none" and pl["scenes"][-1]["pad"] == 0
    assert all(s["pad"] > 0 for s in pl["scenes"][:-1])


def test_real_durations_drive_beats_and_line_times():
    l, cfg = setup()
    secs = {ln.id: 2.0 for ln in l.lines}
    pl = P.build(l, cfg, secs)
    assert not pl["estimated"]
    v = cfg["voice"]
    agenda = next(s for s in pl["scenes"] if s["type"] == "agenda")
    assert [round(b["t"], 3) for b in agenda["beats"]] == [round(v["lead_in"] + k * (2.0 + v["gap"]), 3) for k in range(5)]
    for ln in pl["lines"]:
        sc = next(s for s in pl["scenes"] if s["id"] == ln["scene"])
        assert sc["start"] <= ln["start"] < ln["end"] <= sc["start"] + sc["duration"]


def test_minimums_seconds_and_youtube_endscreen():
    l, cfg = setup()
    pl = P.build(l, cfg, {ln.id: 0.5 for ln in l.lines})
    by = {s["type"]: s for s in pl["scenes"]}
    assert by["outro"]["duration"] >= 12.0          # room for YouTube end-screen elements
    assert by["title"]["duration"] >= 5.0
    assert abs(by["blender"]["duration"] - 3.0) < 1e-6   # `seconds: 3`, no narration


def test_camera_gaps_butt_join_lines():
    l, cfg = setup()
    ids = [ln.id for ln in l.scenes[2].lines]   # agenda
    pl = P.build(l, cfg, {i: 1.0 for i in ids}, line_gaps={i: 0.0 for i in ids})
    b = next(s for s in pl["scenes"] if s["id"] == l.scenes[2].id)["beats"]
    assert all(abs(b[k + 1]["t"] - (b[k]["t"] + 1.0)) < 1e-6 for k in range(len(b) - 1))


def test_chapters_valid_for_youtube():
    l, cfg = setup()
    pl = P.build(l, cfg, {ln.id: 3.0 for ln in l.lines})
    ch = P.chapters(pl)
    assert ch[0]["t"] == 0 and len(ch) >= 3
    assert all(b["t"] - a["t"] >= 10 for a, b in zip(ch, ch[1:]))


def test_progress_fractions_monotonic():
    l, cfg = setup()
    pl = P.build(l, cfg)
    ps = [s["progress"] for s in pl["scenes"]]
    assert ps[0][0] == 0 and abs(ps[-1][1] - 1) < 1e-3
    assert all(a[1] <= b[0] + 1e-4 for a, b in zip(ps, ps[1:]))
