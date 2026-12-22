"""Visual engines: registry/fallback rules, the variety mixer, ModernGL shaders, Three.js pages + capture, Blender
camera/lighting presets, GPU->CPU Blender retry and the Manim OpenGL->Cairo retry."""
import json
import os
import py_compile
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from conftest import varied_scenes
from edu_video_forge.studio import plan as P
from edu_video_forge.studio.spec import SCENE_TYPES
from edu_video_forge.studio.util import duration
from edu_video_forge.studio.visuals import blender, blender_presets, engines, mixer, render, shader, webgl

HERE = Path(render.__file__).parent


def sc(type_, **data):
    return SimpleNamespace(type=type_, data=data, camera="off", lines=[], id="x")


def test_scene_types_include_gpu_engines():
    assert {"webgl", "shader"} <= set(SCENE_TYPES)
    assert P.MIN_SCENE["webgl"] >= 6 and P.MIN_SCENE["shader"] >= 6


def test_engine_for_type_and_route():
    assert engines.engine_for(sc("webgl")) == "webgl"
    assert engines.engine_for(sc("shader")) == "shader"
    assert engines.engine_for(sc("facecam")) == "camera"
    assert engines.engine_for(sc("ide")) == "screen"
    assert engines.engine_for(sc("concept")) == "manim"
    assert engines.engine_for(sc("concept", renderer="opengl")) == "manim-gl"
    assert engines.engine_for(sc("terminal", capture=True)) == "screen"
    assert engines.engine_for(sc("webgl"), "webgl->manim") == "manim"
    assert engines.engine_for(sc("blender"), "clip") == "blender"
    assert engines.engine_for(sc("concept"), "manim-gl") == "manim-gl"


def test_manim_renderer_choice():
    assert engines.manim_renderer({}, {}) == "cairo"
    assert engines.manim_renderer({}, {"renderer": "opengl"}, gl_ok=True) == "opengl"
    assert engines.manim_renderer({}, {"renderer": "opengl"}, gl_ok=False) == "cairo"
    assert engines.manim_renderer({"visuals": {"manim_renderer": "auto"}}, {}, gl_ok=True) == "opengl"
    assert engines.manim_renderer({"visuals": {"manim_renderer": "opengl"}}, {"renderer": "cairo"}, gl_ok=True) == "cairo"


def test_probe_and_hardware_notes():
    pr = engines.probe()
    assert set(pr) == set(engines.ENGINES)
    assert all({"ok", "detail"} <= set(v) for v in pr.values())
    assert pr["manim"]["ok"]
    rtx = engines.hardware_notes({"name": "NVIDIA GeForce RTX 3050 Laptop GPU"}, mac=False)
    assert any("RTX 3050" in n and "NVENC" in n for n in rtx)
    assert any("Apple Silicon" in n for n in engines.hardware_notes(None, mac=True))
    assert "software rasteriser" in engines.hardware_notes(None, mac=False)[0]


def seg(i, eng, typ, start, dur, cam=None):
    return {"id": f"s{i}", "type": typ, "engine": eng, "camera": cam, "human": eng in engines.HUMAN or bool(cam),
            "start": start, "duration": dur}


def test_mixer_stats_and_interrupts():
    flat = [seg(i, "manim", "concept", i * 60.0, 60.0) for i in range(5)]
    st = mixer.stats(flat)
    assert st["engines"] == ["manim"] and st["longest_engine_run"] == 5 and st["max_gap_s"] == 300.0
    ins = [i for i in mixer.interrupts(flat) if i["kind"] == "insert"]
    assert len(ins) == 3 and {i["engine"] for i in ins} >= {"camera", "webgl"}
    assert all(0 < i["t"] < 300 for i in ins)
    tips = mixer.suggestions(flat)
    assert any("only manim" in t for t in tips) and any("human" in t for t in tips)
    mixed = [seg(0, "camera", "facecam", 0, 20), seg(1, "manim", "title", 20, 30), seg(2, "webgl", "webgl", 50, 40),
             seg(3, "shader", "shader", 90, 40), seg(4, "manim", "quiz", 130, 30)]
    st = mixer.stats(mixed)
    assert st["switches"] == 4 and st["max_gap_s"] <= 90 and st["human_share"] == round(20 / 160, 3)
    assert not [i for i in mixer.interrupts(mixed) if i["kind"] == "insert"]
    assert mixer.suggestions(mixed) == []


def test_mixer_timeline_estimates_and_report(make_course):
    c, ls, cfg = make_course({"one": {"title": "One", "scenes": varied_scenes()}})
    segs = mixer.timeline(ls["one"])
    assert [s["engine"] for s in segs][:3] == ["camera", "manim", "webgl"]
    assert segs[0]["human"] and all(b["start"] >= a["start"] for a, b in zip(segs, segs[1:]))
    plan = P.build(ls["one"], cfg)
    segs2 = mixer.timeline(ls["one"], plan, {"s03": {"route": "webgl->manim"}})
    assert segs2[2]["engine"] == "manim" and segs2[0]["start"] == plan["scenes"][0]["start"]
    rep = mixer.report(ls["one"], segs, cfg)
    assert "Three.js / WebGL" in rep and "human" in rep


# ------------------------------------------------------------------ OpenGL shader engine
def test_shader_source_and_uniform_packing():
    for p in shader.PRESETS:
        src = shader.fragment_source(p)
        assert src.startswith("#version 330") and "vec3 shade(" in src and "void main()" in src
    with pytest.raises(ValueError):
        shader.fragment_source("nope")
    with pytest.raises(ValueError):
        shader.fragment_source("custom", "void f() {}")
    assert "shade(" in shader.fragment_source("custom", "vec3 shade(vec2 uv, float t) { return vec3(uv, t); }")
    u = shader.uniforms("interference", {"sources": [[0, 0], [0.1, 0], [0.2, 0]]})
    assert u["u_n"] == 3 and len(u["u_p"]) == 8 and u["u_k"][0] == pytest.approx(0.09)
    f = shader.uniforms("field", None)
    assert f["u_n"] == 2 and f["u_p"][1][2] == -1.0
    assert shader.uniforms("mandelbrot", None)["u_k"][0] == pytest.approx(0.35)
    assert shader.hex_rgb("#FF0000") == (1.0, 0.0, 0.0)


@pytest.mark.skipif(not engines.gl_context()[0], reason="no OpenGL 3.3 context on this machine")
@pytest.mark.parametrize("preset", sorted(shader.PRESETS))
def test_shader_renders_exact_length(tmp_path, preset):
    out = shader.render({"preset": preset}, 0.5, 24, 128, 72, tmp_path / f"{preset}.mp4", {"accent": "#2EE8D0"})
    assert out.exists() and duration(out) == pytest.approx(0.5, abs=0.05)


@pytest.mark.skipif(not engines.gl_context()[0], reason="no OpenGL 3.3 context on this machine")
def test_shader_custom_glsl_file_and_supersample(tmp_path):
    g = tmp_path / "my.frag"
    g.write_text("vec3 shade(vec2 uv, float t) { return vec3(0.5 + 0.5 * sin(uv.x * 10.0 + t), 0.2, 0.4); }")
    out = shader.render({"glsl": "my.frag"}, 0.25, 24, 64, 36, tmp_path / "c.mp4", lesson_dir=tmp_path, supersample=2)
    assert duration(out) == pytest.approx(0.25, abs=0.05)


def test_shader_without_moderngl_is_unavailable(monkeypatch):
    monkeypatch.setitem(sys.modules, "moderngl", None)
    with pytest.raises(engines.EngineUnavailable):
        shader._context()


# ------------------------------------------------------------------ WebGL engine
def test_webgl_page_is_self_contained_and_safe():
    h = webgl.page({"preset": "bars", "params": {"values": [1, 2]}, "caption": "</script><b>x", "view": {"distance": 20}},
                   "Bars & </script>", {"accent": "#123456"}, 1280, 720, 7.5, "Kicker")
    assert h.count("</script>") == 3 and "&lt;/script&gt;" in h
    assert webgl.THREE_URL in h
    cfg = json.loads(h.split('type="application/json">')[1].split("</script>")[0].replace("<\\/", "</"))
    assert cfg["preset"] == "bars" and cfg["params"]["values"] == [1, 2] and cfg["params"]["grow"] == 0.4
    assert cfg["camera"]["distance"] == 20 and cfg["width"] == 1280 and cfg["duration"] == 7.5
    assert cfg["colors"]["accent"] == "#123456" and cfg["colors"]["ink"] == "#070C18"
    assert "window.EVF" in h and "preserveDrawingBuffer" in h and "OrbitControls" in h
    h2 = webgl.page({"preset": "orbit"}, "T", {}, three_url="./three.module.js")
    assert "./three.module.js" in h2
    with pytest.raises(ValueError):
        webgl.config({"preset": "nope"}, "t", {}, 1, 1, 1)
    assert webgl.config({"script": "webgl/x.js"}, "t", {}, 1, 1, 1)["script"] == "./x.js"


def test_webgl_write_page_for_obs(make_course, tmp_path):
    c, ls, cfg = make_course({"one": {"title": "One", "scenes": [
        {"id": "w1", "type": "webgl", "script": "webgl/custom.js", "narration": ["hi there"]}]}},
        files={"lessons/one/webgl/custom.js": "export default () => (t) => {};"})
    lesson = ls["one"]
    p = webgl.write_page(lesson, lesson.scenes[0], cfg, tmp_path / "live", 5.0, {})
    assert p.name == "w1.html" and (tmp_path / "live" / "custom.js").exists()
    assert '"preset": "custom"' in p.read_text()


def test_webgl_capture_without_playwright(monkeypatch, tmp_path):
    monkeypatch.setitem(sys.modules, "playwright", None)
    monkeypatch.setitem(sys.modules, "playwright.sync_api", None)
    with pytest.raises(engines.EngineUnavailable):
        webgl.capture(tmp_path / "x.html", 1, 10, 64, 36, tmp_path / "o.mp4")
    assert "--use-angle=swiftshader" in webgl.chromium_args("software")
    assert "--use-angle=swiftshader" not in webgl.chromium_args("auto")


@pytest.mark.skipif(not os.environ.get("EVF_TEST_WEBGL"), reason="set EVF_TEST_WEBGL=1 (needs Playwright Chromium + network for three.js)")
@pytest.mark.parametrize("preset", ["orbit", "molecule", "surface", "bars", "vectors"])
def test_webgl_capture_real(tmp_path, preset):
    h = tmp_path / "p.html"
    h.write_text(webgl.page({"preset": preset}, preset, {}, 320, 180, 1.0), encoding="utf-8")
    out = webgl.capture(h, 1.0, 10, 320, 180, tmp_path / "o.mp4", gpu="software", timeout_ms=30000)
    assert duration(out) == pytest.approx(1.0, abs=0.15)


# ------------------------------------------------------------------ Blender presets + fallbacks
def test_blender_camera_and_lighting_presets():
    r = blender_presets.camera_rig("orbit")
    d0 = (r["start"][0] ** 2 + r["start"][1] ** 2) ** 0.5
    assert d0 == pytest.approx(9.0, abs=1e-3) and r["start"][2] == 3.5 and r["path"] == "arc"
    assert blender_presets.camera_rig("dolly")["path"] == "line"
    t = blender_presets.camera_rig("closeup", target=(1, 2, 3))
    assert t["target"] == (1.0, 2.0, 3.0) and t["start"][2] == pytest.approx(4.2)
    assert blender_presets.camera_rig("orbit", overrides={"lens": 85})["lens"] == 85.0
    with pytest.raises(ValueError):
        blender_presets.camera_rig("drone")
    L = blender_presets.lighting("neon", "#ABCDEF", 2.0)
    assert L["lights"][0]["color"] == "#ABCDEF" and L["lights"][0]["energy"] == 1400
    with pytest.raises(ValueError):
        blender_presets.lighting("disco")
    with pytest.raises(ValueError):
        blender_presets.objects([{"shape": "teapot"}])
    rig = blender_presets.rig({"shot": "turntable", "lighting": "soft", "objects": [{"shape": "torus", "spin": 1}], "floor": False})
    assert rig["camera"]["preset"] == "turntable" and rig["lighting"]["preset"] == "soft" and rig["floor"] is False
    assert rig["objects"][0]["shape"] == "torus" and rig["objects"][0]["appear"] == 0.0


def test_concept3d_script_compiles_and_job_carries_rig(make_course):
    py_compile.compile(str(HERE / "blender_scripts" / "concept3d.py"), doraise=True)
    c, ls, cfg = make_course({"one": {"title": "One", "scenes": [
        {"type": "blender", "script": "concept3d", "shot": "dolly", "lighting": "dramatic", "seconds": 2,
         "objects": [{"shape": "sphere", "label": "Earth"}]}]}})
    lesson = ls["one"]
    job = blender.build_job(lesson, lesson.scenes[0], cfg, 2.0, 640, 360, 24)
    assert job["main"]["kind"] == "script" and job["files"]["main.py"].name == "concept3d.py"
    assert job["params"]["rig"]["camera"]["preset"] == "dolly" and job["params"]["rig"]["objects"][0]["label"] == "Earth"
    plain = blender.build_job(lesson, SimpleNamespace(id="s", type="blender", title="Logo", data={"script": "logo_sting"}),
                              cfg, 2.0, 640, 360, 24)
    assert "rig" not in plain["params"]


def test_blender_gpu_failure_retries_on_cpu(make_course, tmp_path, monkeypatch):
    c, ls, cfg = make_course({"one": {"title": "One", "scenes": [
        {"type": "blender", "script": "concept3d", "seconds": 1, "objects": [{"shape": "cube"}]}]}})
    lesson = ls["one"]
    calls = []

    def fake_local(job, jobdir, timeout=0, params_override=None):
        calls.append(params_override)
        if not params_override:
            raise RuntimeError("CUDA error: out of memory")
        return jobdir / "frames"

    monkeypatch.setattr(blender, "binary", lambda: "/usr/bin/blender")
    monkeypatch.setattr(blender, "render_local", fake_local)
    monkeypatch.setattr(blender, "frames_to_mp4", lambda frames, fps, out: out)
    out = blender.render(lesson, lesson.scenes[0], cfg, 1.0, tmp_path, 64, 36, 24)
    assert calls == [None, {"device": "CPU"}] and out.name.endswith("_blender.mp4")


def test_render_routes_new_engines(make_course):
    c, ls, cfg = make_course({"one": {"title": "One", "scenes": varied_scenes()}})
    lesson = ls["one"]
    routes = [render.route_for(lesson, s) for s in lesson.scenes]
    assert routes[2] == "webgl" and routes[4] == "shader" and routes[3] == "manim"
    assert set(render.brand_colors()) == {"ink", "accent", "text", "muted", "soft", "line"}


def test_manim_opengl_failure_falls_back_to_cairo(make_course, tmp_path, monkeypatch):
    c, ls, cfg = make_course({"one": {"title": "One", "scenes": [
        {"type": "concept", "renderer": "opengl", "bullets": ["a"], "narration": ["hello world"]}]}})
    lesson = ls["one"]
    plan = P.build(lesson, cfg)
    monkeypatch.setattr(render.engines, "manim_renderer", lambda cfg, data=None: "opengl")
    seen = []

    def runner(pj):
        p = json.loads(Path(pj).read_text())
        seen.append(p["renderer"])
        return subprocess.CompletedProcess([], 1 if p["renderer"] == "opengl" else 0, "", "GLError")

    out = tmp_path / "v.mp4"
    route = render.run_manim(lesson, lesson.scenes[0], plan["scenes"][0], cfg, out, {}, tmp_path, "manim", runner)
    assert seen == ["opengl", "cairo"] and route == "manim"
    seen.clear()

    def ok(pj):
        seen.append(json.loads(Path(pj).read_text())["renderer"])
        return subprocess.CompletedProcess([], 0, "", "")

    assert render.run_manim(lesson, lesson.scenes[0], plan["scenes"][0], cfg, out, {}, tmp_path, "manim", ok) == "manim-gl"
    monkeypatch.setattr(render.engines, "manim_renderer", lambda cfg, data=None: "cairo")
    with pytest.raises(RuntimeError):
        render.run_manim(lesson, lesson.scenes[0], plan["scenes"][0], cfg, out, {}, tmp_path, "manim",
                         lambda pj: subprocess.CompletedProcess([], 1, "", "boom"))
