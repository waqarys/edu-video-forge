import json
import xml.dom.minidom
from pathlib import Path

from edu_video_forge.studio.config import ROOT, base_config, resolve
from edu_video_forge.studio.package import course_export, fcpxml, obs
from edu_video_forge.studio.plan import build
from edu_video_forge.studio.render.captions import MAX_CHARS, chunks, cues
from edu_video_forge.studio.scaffold import parse_toc
from edu_video_forge.studio.spec import load_course, load_lesson
from edu_video_forge.studio.visuals.capture import piecewise, smooth_keys
from edu_video_forge.studio.visuals.codeexec import long_run_reason, run_cells, run_commands
from edu_video_forge.studio.visuals.manim_scenes import generate_steps, layered_layout
from edu_video_forge.studio.voice import align, tts

SAMPLE = ROOT / "courses/dsa-java/lessons/two-sum"


def test_two_sum_steps_end_with_found_pair():
    st = generate_steps({"algorithm": "two_sum_hashmap", "array": [2, 7, 11, 15], "target": 9})
    assert st[-1]["found"] == [0, 1]
    assert any(s.get("map_put") == [2, 0] for s in st)
    st = generate_steps({"algorithm": "two_sum_hashmap", "array": [3, 2, 4], "target": 6})
    assert st[-1]["found"] == [1, 2]


def test_bfs_and_fib_generators():
    st = generate_steps({"algorithm": "bfs", "nodes": list("ABCD"), "edges": [["A", "B"], ["A", "C"], ["B", "D"]], "start": "A"})
    done = [s["done"][0] for s in st if "done" in s]
    assert done == ["A", "B", "C", "D"]
    fib = generate_steps({"algorithm": "fib_dp", "n": 6})
    assert fib[-1]["fill"][0][2] == 8


def test_layered_layout_puts_bfs_levels_on_rows():
    pos = layered_layout(list("ABCDE"), [("A", "B"), ("A", "C"), ("B", "D"), ("C", "E")], "A", 8, 2, -2)
    assert pos["A"][1] > pos["B"][1] == pos["C"][1] > pos["D"][1] == pos["E"][1]


def test_captions_chunk_and_cover_lines():
    assert all(len(c) <= MAX_CHARS * 2 for c in chunks("word " * 80))
    l = load_lesson(SAMPLE)
    cfg = resolve(base_config(), l.target, {}, {}, None)
    pl = build(l, cfg, {ln.id: 3.0 for ln in l.lines})
    cs = cues(pl)
    assert cs[0]["start"] == pl["lines"][0]["start"]
    assert all(a["end"] <= b["start"] + 1e-6 for a, b in zip(cs, cs[1:]))


def test_long_training_is_skipped_and_smoke_is_not():
    assert long_run_reason("python train.py --steps 60") is None
    assert long_run_reason("python train.py --epochs 15")
    assert "5000" in long_run_reason("python train.py --steps 5000")
    skipped = run_commands(["python train.py --epochs 15"], Path("."))
    assert skipped[0]["skipped_long_run"] and skipped[0]["code"] == 0


def test_command_timeout_is_honored(tmp_path):
    from edu_video_forge.studio.util import which
    tool = next((n for n in ("python", "python3") if which(n)), None)
    assert tool, "need python on PATH to check the command timeout"
    (tmp_path / "sleep_once.py").write_text("import time\ntime.sleep(3)\n", encoding="utf-8")
    r = run_commands([{"run": f"{tool} sleep_once.py", "timeout": 1}], tmp_path)
    assert r[0]["code"] == 124, r[0]


def test_real_execution_terminal_and_cells(tmp_path):
    (tmp_path / "hello.py").write_text("print('hi', 6*7)")
    r = run_commands(["python3 hello.py", {"run": "definitely-not-a-tool --x", "expected_output": "ok"}], tmp_path)
    assert r[0]["output"] == "hi 42" and r[0]["code"] == 0
    assert r[1]["simulated"] and r[1]["output"] == "ok"
    cells = run_cells(["x = 20", "print(x + 1)", "raise ValueError('boom')"], tmp_path)
    assert cells[1]["output"] == "21" and "ValueError" in cells[2]["output"]


def test_speakable_and_alignment_helpers():
    assert "order n squared" in tts.speakable("Brute force is O(n²).")
    words = [{"w": w, "start": i * 0.5, "end": i * 0.5 + 0.4} for i, w in enumerate("hello there we use a hash map".split())]
    m = align.match_lines(words, ["Hello there.", "We use a HashMap."])
    assert m[0]["start"] == 0 and m[1] is not None
    assert align.wer("one two three", "one two three") == 0


def test_zoom_expression_is_piecewise():
    e = piecewise(smooth_keys([{"t": 2, "z": 2.0, "x": 0.3, "y": 0.6}]), "z")
    assert e.startswith("if(lt(t,") and "2.0" in e


def test_pronunciation_and_offline_scaffold_and_youtube_cut(tmp_path):
    import yaml
    from edu_video_forge.studio.package.course_export import youtube_lesson_ids
    from edu_video_forge.studio.voice.tts import apply_pronunciation
    from edu_video_forge.studio.write.llm import offline, parse_pages

    assert apply_pronunciation("Train a GPT-2 with BPE.", {"GPT-2": "G P T two", "BPE": "B P E"}) == "Train a G P T two with B P E."
    assert parse_pages("8-10,12", 20) == [8, 9, 10, 12]
    assert parse_pages("5-3", 10) == [3, 4, 5]

    shapes = set()
    for title in ["Alpha lecture", "Beta lecture", "Gamma lecture", "Delta lecture", "Epsilon lecture"]:
        doc = yaml.safe_load(offline("- A causal mask stops the future\n- Run a one minute demo\n", title, "udemy"))
        files = doc.pop("files", None)
        d = tmp_path / title
        d.mkdir()
        (d / "lesson.yaml").write_text(yaml.safe_dump(doc), encoding="utf-8")
        lesson = load_lesson(d)
        types = [s.type for s in lesson.scenes]
        shapes.add(tuple(types))
        assert types[0] == "title" and "quiz" in types and "recap" in types
        assert any(t in ("code", "terminal", "jupyter") for t in types)
        assert sum(t == "concept" for t in types) == 1
        if files:
            assert "demo.py" in files
    assert len(shapes) == 3

    course = load_course(ROOT / "courses/llm-from-scratch")
    assert course.meta["source"].endswith("FirstLLM.pdf")
    yt = youtube_lesson_ids(course)
    assert "03-02-tokenizer" in yt and "01-02-words-as-vectors" not in yt
    cfg = resolve(base_config(), course.target, course.defaults, {}, None)
    assert cfg["ypp"]["gate"] == "strict"
    assert cfg["pronunciation"]["LoRA"] == "LOR uh"
    promo = load_lesson(course.dir / "lessons/promo", course)
    tok = load_lesson(course.dir / "lessons/03-02-tokenizer", course)
    assert tok.voice == "own" and any(s.type == "terminal" for s in tok.scenes)
    part = next(m for m in course.modules if tok.id in m.lessons)
    course_export.build(course, [(course.modules[0], promo, None), (part, tok, None)], cfg, tmp_path / "export")
    playlist = json.loads((tmp_path / "export" / "youtube_playlist.json").read_text(encoding="utf-8"))
    assert [i["lesson"] for i in playlist["items"]] == ["promo", "03-02-tokenizer"]
    assert "01-01-what-is-ai" in (tmp_path / "export" / "udemy_curriculum.csv").read_text(encoding="utf-8")
    assert (tmp_path / "export" / "youtube_cut.md").exists()


def test_toc_parse():
    mods = parse_toc("# Basics\n- Tokens\n- Embeddings\n## Attention\n1. Self-attention\n")
    assert [m["title"] for m in mods] == ["Basics", "Attention"] and mods[0]["lessons"] == ["Tokens", "Embeddings"]


def test_fcpxml_and_obs_are_well_formed(tmp_path):
    l = load_lesson(SAMPLE)
    cfg = resolve(base_config(), l.target, {}, {}, None)
    pl = build(l, cfg, {ln.id: 2.0 for ln in l.lines})
    files = {s["id"]: tmp_path / f"{s['id']}.mp4" for s in pl["scenes"]}
    x = fcpxml.build("t", 30, 1920, 1080, pl, files, {"voice": tmp_path / "v.wav"}, cues(pl), [{"t": 0, "title": "Intro"}])
    dom = xml.dom.minidom.parseString(x)
    assert len(dom.getElementsByTagName("asset-clip")) >= len(pl["scenes"])
    o = obs.write(tmp_path / "obs.json", tmp_path / "t.txt", tmp_path / "t.html")
    doc = json.loads(o.read_text())
    assert "Screen + Face PiP" in [s["name"] for s in doc["scene_order"]]


def test_course_export_lists_planned_lectures(tmp_path):
    c = load_course(ROOT / "courses/dsa-java")
    l = load_lesson(SAMPLE, c)
    items = [(c.modules[0], l, None)]
    cfg = resolve(base_config(), "udemy", {}, {}, None)
    c.target = "udemy"
    res = course_export.build(c, items, cfg, tmp_path)
    csv = (tmp_path / "udemy_curriculum.csv").read_text()
    assert "Two Sum" in csv and res["checks"]          # not enough minutes/lectures yet -> readiness warnings
    assert (tmp_path / "resources" / "dsa-java-two-sum-code.zip").exists()
