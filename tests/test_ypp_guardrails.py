"""YPP safety audit (review/ypp.py): every guardrail, the review merge, course batch checks and the CLI."""
import json

import pytest

from conftest import varied_scenes, write_json
from edu_video_forge.studio.review import ypp


def good_lesson(tag="a", **extra):
    d = {"title": f"Rainbows {tag}: how light bends", "summary": "Why rainbows form.",
         "human": {"hook": "recordings/hook.mov"}, "worksheet": "worksheets/w.md",
         "thumbnail": {"text": f"Rainbow secret {tag}"}, "scenes": varied_scenes(tag)}
    d.update(extra)
    return d


def files_for(*ids):
    out = {}
    for i in ids:
        out[f"lessons/{i}/recordings/hook.mov"] = "x"
        out[f"lessons/{i}/worksheets/w.md"] = "# worksheet"
    return out


def codes(r, level=None):
    return {i["code"] for i in r["items"] if level is None or i["level"] == level}


def approved_work(tmp_path, name="w"):
    w = tmp_path / name
    write_json(w / "approved.json", {"at": "now"})
    return w


def test_pronunciation_map_satisfies_acronym_check(make_course, tmp_path):
    lesson = good_lesson("alpha")
    lesson["scenes"] = [dict(s) for s in lesson["scenes"]]
    lesson["scenes"][2] = {**lesson["scenes"][2], "narration": ["BPE splits a word into pieces the GPT can store."]}
    c, ls, cfg = make_course({"one": lesson}, files=files_for("one"))
    bare = ypp.audit(ls["one"], cfg, work=approved_work(tmp_path))
    assert "ypp_pronounce" in codes(bare)
    covered = ypp.audit(ls["one"], {**cfg, "pronunciation": {"BPE": "B P E", "GPT": "G P T"}}, work=approved_work(tmp_path, "w2"))
    assert "ypp_pronounce" not in codes(covered)


def test_varied_human_lesson_passes(make_course, tmp_path):
    c, ls, cfg = make_course({"one": good_lesson("alpha")}, files=files_for("one"))
    r = ypp.audit(ls["one"], cfg, work=approved_work(tmp_path))
    assert r["status"] == "pass", r["items"]
    assert not codes(r, "error") and not codes(r, "warn")
    assert r["signals"]["human"]["obs_hook"] is True
    assert {"webgl", "shader", "camera", "manim"} <= set(r["signals"]["visual"]["engines"])
    assert r["signals"]["teaching"]["stages"] == ["practice", "revise", "study"]
    assert r["score"] == 100


def test_no_human_presence_warns_and_errors_for_flagship(make_course, tmp_path):
    scenes = [s for s in varied_scenes() if s["type"] != "facecam"]
    c, ls, cfg = make_course({"one": {"title": "T", "scenes": scenes},
                              "two": {"title": "F", "format": "complete-chapter", "scenes": scenes}})
    assert "ypp_human" in codes(ypp.audit(ls["one"], cfg), "warn")
    assert "ypp_human" in codes(ypp.audit(ls["two"], cfg), "error")
    cfg2 = {**cfg, "ypp": {**cfg["ypp"], "require_human": "always"}}
    assert "ypp_human" in codes(ypp.audit(ls["one"], cfg2), "error")


def test_signoff_counts_as_human_presence(make_course, tmp_path):
    scenes = [s for s in varied_scenes() if s["type"] != "facecam"]
    c, ls, cfg = make_course({"one": {"title": "T", "format": "flagship", "scenes": scenes}})
    work = tmp_path / "work"
    p = ypp.signoff(work, "10-min CapCut pass", "Waqar")
    assert json.loads(p.read_text())["by"] == "Waqar"
    r = ypp.audit(ls["one"], cfg, work=work)
    assert "ypp_human" not in codes(r) and r["signals"]["human"]["edit_signoff"]


def test_single_template_lesson_flags_engine_and_layout(make_course):
    scenes = [{"type": "concept", "title": f"Point {i}", "bullets": ["x"],
               "narration": [f"This is point number {i} with plenty of words to make the scene long enough for the check " * 4]}
              for i in range(8)]
    c, ls, cfg = make_course({"flat": {"title": "Flat", "scenes": scenes}})
    r = ypp.audit(ls["flat"], cfg)
    w = codes(r, "warn")
    assert {"ypp_engines", "ypp_engine_run", "ypp_layout_run", "ypp_structure"} <= w
    assert r["suggestions"]


def test_template_repeat_across_series(make_course):
    les = {f"l{i}": good_lesson(f"x{i}" * (i + 1)) for i in range(3)}
    c, ls, cfg = make_course(les)
    r = ypp.audit(ls["l0"], cfg, siblings=list(ls.values()))
    assert "ypp_template_repeat" in codes(r, "warn")
    cr = ypp.audit_course(c, cfg)
    assert any(i["code"] == "ypp_series_template" for i in cr["series"])


def test_near_duplicate_and_similar_scripts(make_course):
    a = good_lesson("same")
    b = good_lesson("same", title="Rainbows again")
    c_ = good_lesson("other")
    for s in c_["scenes"]:
        s["narration"] = [f"Completely different words about volcano number {k} erupting lava and ash today."
                          for k in range(2)] if s.get("narration") else None
        if s["narration"] is None:
            s.pop("narration")
    c, ls, cfg = make_course({"a": a, "b": b, "c": c_})
    r = ypp.audit(ls["a"], cfg, siblings=list(ls.values()))
    assert "ypp_near_duplicate" in codes(r, "error")
    assert r["signals"]["teaching"]["max_similarity"]["to"] == "b"
    r2 = ypp.audit(ls["c"], cfg, siblings=[ls["a"]])
    assert "ypp_near_duplicate" not in codes(r2)
    assert ypp.jaccard(ypp.shingles("a b c d"), ypp.shingles("a b c d")) == 1.0
    assert ypp.jaccard(set(), {1}) == 0.0


def test_quiz_reuse_and_repetitive_lines(make_course):
    a, b = good_lesson("p"), good_lesson("q")
    b["scenes"][7]["question"] = a["scenes"][7]["question"]
    rep = good_lesson("r")
    rep["scenes"][3]["narration"] = ["Same line again."] * 8
    c, ls, cfg = make_course({"a": a, "b": b, "r": rep})
    assert "ypp_quiz_reuse" in codes(ypp.audit(ls["b"], cfg, siblings=[ls["a"]]), "warn")
    assert "ypp_repetitive" in codes(ypp.audit(ls["r"], cfg), "warn")


def test_audio_checks(make_course, tmp_path):
    d = good_lesson("a")
    d["scenes"][3]["narration"] = ["The CPU and the GPU both use RAM."]
    c, ls, cfg = make_course({"one": d}, files=files_for("one"))
    man = {"lines": {"s01_L01": {"placeholder": True, "source": "tts"}}}
    review = {"items": [{"code": "no_audio", "level": "error", "msg": "no audio stream"},
                        {"code": "low_match", "level": "warn", "msg": "s03_L01 matched 50%"}]}
    r = ypp.audit(ls["one"], cfg, man=man, review=review)
    assert {"ypp_audio_placeholder", "ypp_audio_missing"} <= codes(r, "error")
    assert {"ypp_audio_unclear", "ypp_tts_unreviewed"} <= codes(r, "warn")
    assert "ypp_pronounce" in codes(r, "info")
    assert {"CPU", "GPU", "RAM"} <= set(r["signals"]["audio"]["acronyms_without_say"])
    assert r["status"] == "fail"


def test_pacing_week_and_day_bursts(make_course):
    les = {f"v{i}": good_lesson(f"t{i}" * (i + 1)) for i in range(7)}
    sched = {f"v{i}": "2027-01-04" if i < 3 else f"2027-01-0{4 + i - 2}" for i in range(7)}   # Mon x3, Tue..Fri
    c, ls, cfg = make_course(les, {"release": {"schedule": sched}})
    r = ypp.audit(ls["v0"], cfg, siblings=list(ls.values()))
    assert {"ypp_burst_week", "ypp_burst_day"} <= codes(r, "warn")
    assert r["signals"]["pacing"]["publish_at"] == "2027-01-04"
    cr = ypp.audit_course(c, cfg)
    sc = {i["code"]: i["level"] for i in cr["series"]}
    assert sc["ypp_burst_week"] == "error" and sc["ypp_burst_day"] == "error"
    assert cr["status"] == "fail"
    import datetime as dt
    ok = ypp.pacing_items([("a", dt.date(2027, 1, 4)), ("b", dt.date(2027, 1, 6)), ("c", dt.date(2027, 1, 8))], ypp.conf(cfg))
    assert ok == []


def test_unscheduled_lesson_gets_schedule_hint(make_course):
    c, ls, cfg = make_course({"one": good_lesson()})
    assert "ypp_schedule" in codes(ypp.audit(ls["one"], cfg), "info")
    c, ls, cfg = make_course({"one": good_lesson(publish_at="2027-02-01")})
    assert ypp.publish_date(ls["one"]).isoformat() == "2027-02-01"


def test_shorts_rules(make_course):
    shorts = [{"title": f"s{i}"} for i in range(3)]
    c, ls, cfg = make_course({"one": good_lesson(shorts=shorts),
                              "two": good_lesson("b", shorts=[{"title": "pl", "playlist": "Demo Science"}]),
                              "three": good_lesson("c", shorts=[{"title": "ok", "playlist": "none"}])})
    assert "ypp_shorts_count" in codes(ypp.audit(ls["one"], cfg), "warn")
    assert "ypp_short_in_playlist" in codes(ypp.audit(ls["two"], cfg), "error")
    r3 = ypp.audit(ls["three"], cfg)
    assert not {"ypp_shorts_count", "ypp_short_in_playlist"} & codes(r3)


def test_flagship_packaging(make_course):
    plan = {"total": 300.0, "scenes": [{"id": "s01", "start": 0.0, "duration": 300.0, "chapter": "Intro", "type": "concept"}]}
    c, ls, cfg = make_course({"f": good_lesson(format="sample-paper", worksheet="missing.pdf"),
                              "g": good_lesson("g", thumbnail={"text": "Rainbow secret a"})})
    r = ypp.audit(ls["f"], cfg, plan=plan, siblings=list(ls.values()))
    w = codes(r, "warn")
    assert {"ypp_flagship_length", "ypp_chapters", "ypp_worksheet_missing", "ypp_thumbnail_dup"} <= w
    assert r["signals"]["flagship"] is True and r["signals"]["package"]["minutes"] == 5.0
    assert ypp.is_flagship(ls["f"], ypp.conf(cfg)) and not ypp.is_flagship(ls["g"], ypp.conf(cfg))


def test_url_worksheet_and_missing_thumbnail(make_course):
    d = good_lesson(worksheet="https://example.com/w.pdf")
    d.pop("thumbnail")
    c, ls, cfg = make_course({"one": d})
    r = ypp.audit(ls["one"], cfg)
    assert "ypp_thumbnail" in codes(r, "warn") and r["signals"]["package"]["worksheets"] == 1


@pytest.mark.parametrize("mascot,lang,bad", [("Mithu", "en", True), ("mithu", "mr", False), ("mithu", "hi", False),
                                             ("Bella", "en", False), ("bella the bunny", "mr", True), ("Ollie", "en", False)])
def test_mascot_rule(make_course, mascot, lang, bad):
    c, ls, cfg = make_course({"one": good_lesson(mascot=mascot, spoken_language=lang)})
    r = ypp.audit(ls["one"], cfg)
    assert ("ypp_mascot" in codes(r, "error")) is bad
    assert r["signals"]["mascot"]["language"] == lang


def test_course_level_mascot_and_language(make_course):
    c, ls, cfg = make_course({"one": good_lesson()}, {"mascot": "mithu", "spoken_language": "en"})
    assert "ypp_mascot" in codes(ypp.audit(ls["one"], cfg), "error")


def test_merge_into_review_respects_gate(make_course):
    yr = {"status": "fail", "score": 70, "gate": "warn", "items": [{"level": "error", "code": "ypp_mascot", "msg": "x"}]}
    rev = ypp.merge_into_review({"status": "pass", "items": []}, yr)
    assert rev["status"] == "warn" and rev["items"][0]["code"] == "ypp_gate" and rev["ypp"]["score"] == 70
    rev = ypp.merge_into_review({"status": "pass", "items": []}, {**yr, "gate": "strict"})
    assert rev["status"] == "fail" and rev["items"][0]["level"] == "error"
    rev = ypp.merge_into_review({"status": "pass", "items": []}, {**yr, "status": "pass", "items": []})
    assert rev["status"] == "pass" and not rev["items"]


def test_markdown_reports(make_course, tmp_path):
    c, ls, cfg = make_course({"one": good_lesson(), "two": good_lesson("b")})
    r = ypp.audit(ls["one"], cfg)
    p = ypp.write(r, tmp_path / "out")
    md = p.read_text(encoding="utf-8")
    assert "YPP safety audit" in md and "Pre-publish checklist" in md and "Mithu only for Hindi/Marathi" in md
    assert json.loads((tmp_path / "out" / "ypp.json").read_text())["lesson"] == "one"
    cmd = ypp.course_markdown(ypp.audit_course(c, cfg))
    assert "| one |" in cmd and "| two |" in cmd


def test_cli_ypp_mix_engines_and_course(make_course, tmp_path, monkeypatch, capsys):
    from edu_video_forge.studio import cli
    from edu_video_forge.studio import pipeline as PL
    monkeypatch.setattr(PL, "WORK", tmp_path / "work")
    c, ls, cfg = make_course({"one": good_lesson(mascot="mithu", spoken_language="en")}, files=files_for("one"))
    ld = c.dir / "lessons" / "one"
    assert cli.main(["ypp", str(ld)]) == 1                     # mascot error
    out = capsys.readouterr().out
    assert "ypp_mascot" in out and (tmp_path / "work" / "demo" / "one" / "export" / "YPP.md").exists()
    assert cli.main(["ypp", str(ld), "--signoff", "cut + pop-ins", "--by", "W", "--json"]) == 1
    assert (tmp_path / "work" / "demo" / "one" / "human_signoff.json").exists()
    assert cli.main(["mix", str(ld)]) == 0
    assert "Three.js / WebGL" in capsys.readouterr().out
    assert cli.main(["course", "ypp", str(c.dir)]) == 1
    assert (tmp_path / "work" / "demo" / "_course_export" / "YPP_COURSE.md").exists()
    assert cli.main(["engines"]) == 0
    assert "manim" in capsys.readouterr().out
