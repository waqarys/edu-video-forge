"""Windows-port / new-feature tests for the course studio (run anywhere; Windows bits are simulated)."""
import json
import os
import stat
import sys
import textwrap
from pathlib import Path

import pytest

from edu_video_forge.studio import gpu, layout
from edu_video_forge.studio.config import ROOT, base_config, resolve
from edu_video_forge.studio.package import edl, obs
from edu_video_forge.studio.render import assemble
from edu_video_forge.studio.spec import load_lesson
from edu_video_forge.studio.visuals import blender, capture, codeexec, theme
from edu_video_forge.studio.visuals.manim_scenes import terminal_look

SAMPLE = ROOT / "courses/dsa-java/lessons/two-sum"


def cfg_for(**over):
    c = resolve(base_config(), "youtube", None, None, over or None)
    return c


# ------------------------------------------------------------------ encoders
def test_nvenc_preferred_when_it_works(monkeypatch):
    monkeypatch.setattr(assemble, "encoders", lambda: {"libx264", "h264_nvenc", "hevc_nvenc"})
    monkeypatch.setattr(assemble, "_WORKS", {"h264_nvenc": True, "hevc_nvenc": True})
    c = cfg_for()
    assert assemble.pick_encoder(c) == "h264_nvenc"
    args = assemble.video_codec_args(c)
    assert args[:2] == ["-c:v", "h264_nvenc"] and "-cq" in args and "p5" in args
    c["video"]["codec"] = "hevc"
    assert assemble.video_codec_args(c)[:2] == ["-c:v", "hevc_nvenc"] and "hvc1" in assemble.video_codec_args(c)


def test_nvenc_listed_but_unusable_falls_back_to_x264(monkeypatch):
    monkeypatch.setattr(assemble, "encoders", lambda: {"libx264", "h264_nvenc"})
    monkeypatch.setattr(assemble, "_WORKS", {"h264_nvenc": False})
    c = cfg_for()
    assert assemble.pick_encoder(c) == "libx264"
    assert assemble.video_codec_args(c)[:2] == ["-c:v", "libx264"]
    c["video"]["encoder"] = "software"
    assert assemble.pick_encoder(c) == "libx264"


def test_4k_scales_hw_bitrate(monkeypatch):
    monkeypatch.setattr(assemble, "encoders", lambda: {"h264_nvenc"})
    monkeypatch.setattr(assemble, "_WORKS", {"h264_nvenc": True})
    c = cfg_for(video={"quality": "4k"})
    a = assemble.video_codec_args(c)
    assert a[a.index("-b:v") + 1] == "48M"


# ------------------------------------------------------------------ terminal / code execution
def test_terminal_styles_and_messages():
    assert codeexec.resolve_style("Windows-Terminal") == "wt"
    assert codeexec.resolve_style("pwsh") == "powershell"
    assert codeexec.resolve_style("auto") in ("powershell", "zsh", "bash")
    assert "is not recognized as the name of a cmdlet" in codeexec.not_found("javac", "powershell")
    assert "is not recognized as an internal or external command" in codeexec.not_found("javac", "cmd")
    assert codeexec.not_found("javac", "zsh") == "zsh: command not found: javac"


def test_shell_argv_uses_cmd_on_windows(monkeypatch):
    monkeypatch.setattr(codeexec, "IS_WIN", True)
    monkeypatch.setenv("COMSPEC", r"C:\Windows\System32\cmd.exe")
    argv = codeexec.shell_argv("javac TwoSum.java && java TwoSum")
    assert argv[0].endswith("cmd.exe") and argv[-1] == "javac TwoSum.java && java TwoSum"
    monkeypatch.setattr(codeexec, "IS_WIN", False)
    assert codeexec.shell_argv("ls")[:2] == ["bash", "-c"]


def test_simulated_output_uses_style_message(tmp_path):
    res = codeexec.run_commands(["definitely-not-a-tool-xyz --v"], tmp_path, style="powershell")
    assert res[0]["simulated"] and "is not recognized" in res[0]["output"]


def test_terminal_look_prompts():
    p = {"lesson_id": "two-sum", "terminal": {"style": "powershell", "user": "you", "host": "laptop"}}
    assert terminal_look(p, "code")["prompt"] == "PS C:\\Users\\you\\two-sum\\code>"
    p["terminal"]["style"] = "wt"
    lk = terminal_look(p, "code")
    assert lk["windows"] and lk["tabs"] == ["PowerShell"]
    p["terminal"]["style"] = "cmd"
    assert terminal_look(p, "code")["prompt"] == "C:\\Users\\you\\two-sum\\code>"
    p["terminal"]["style"] = "bash"
    assert terminal_look(p, "code")["prompt"] == "you@laptop:~/two-sum/code$"


# ------------------------------------------------------------------ face-cam PiP reserved corner
@pytest.mark.parametrize("W,H", [(1280, 720), (1920, 1080), (2560, 1440), (3840, 2160)])
def test_pip_face_never_overlaps_scene(W, H):
    g = layout.pip_geometry(W, H, {"pip_reserve": True})
    bx, by, bw, bh = g["face"]
    b = g["border"]
    assert not layout.overlaps(g["scene"], (bx - b, by - b, bw + 2 * b, bh + 2 * b))
    assert bx + bw + b <= W and by + bh + b <= H
    assert bw >= W * 0.18                       # still a usable face size


def test_pip_extreme_settings_still_clear():
    g = layout.pip_geometry(1920, 1080, {"pip_reserve": True, "pip_scale": 0.9, "pip_width": 0.3})
    assert not layout.overlaps(g["scene"], g["face"])


def test_watermark_skips_camera_scenes():
    plan = {"total": 40, "scenes": [
        {"id": "s01", "type": "title", "start": 0, "duration": 5, "pad": 0.4},
        {"id": "s02", "type": "concept", "start": 5, "duration": 10, "pad": 0.4},
        {"id": "s03", "type": "code", "start": 15, "duration": 10, "pad": 0.4},
        {"id": "s04", "type": "recap", "start": 25, "duration": 10, "pad": 0.4},
        {"id": "s05", "type": "outro", "start": 35, "duration": 5, "pad": 0}]}
    wins = assemble.watermark_windows(plan, {"s03": {}})
    assert wins == [(5, 15), (25.4, 35)]
    assert assemble.watermark_windows(plan, {}) == [(5, 35)]


def test_obs_collection_matches_pip_rect_and_uses_windows_sources(tmp_path):
    p = obs.write(tmp_path / "c.json", tmp_path / "t.txt", tmp_path / "t.html", 1920, 1080, os_name="windows")
    doc = json.loads(p.read_text())
    kinds = {s["name"]: s["id"] for s in doc["sources"]}
    assert kinds["Face cam"] == "dshow_input" and kinds["Mic"] == "wasapi_input_capture"
    assert kinds["Display"] == "monitor_capture" and kinds["Terminal window"] == "window_capture"
    pip = next(s for s in doc["sources"] if s["name"] == "Screen + Face PiP")
    face = next(i for i in pip["settings"]["items"] if i["name"] == "Face cam")
    fx, fy, fw, fh = layout.pip_geometry(1920, 1080)["face"]
    assert (face["pos"]["x"], face["pos"]["y"], face["bounds"]["x"]) == (fx, fy, fw)
    mac = json.loads(obs.write(tmp_path / "m.json", tmp_path / "t.txt", tmp_path / "t.html", os_name="mac").read_text())
    assert any(s["id"] == "macos-avcapture" for s in mac["sources"])


# ------------------------------------------------------------------ cursor ring after zoom
def test_cursor_identity_without_zoom():
    cmds = capture.cursor_commands([{"t": 1.0, "x": 960, "y": 540}], a=0, speed=1, dur=5, src_wh=(1920, 1080),
                                   box=(0, 0, 1920, 1080), keys=None, ring=38)
    assert cmds[0].startswith("1.00 ") and "x 922" in cmds[0] and "y 502" in cmds[0]


def test_cursor_follows_zoom_and_pan():
    # zoom 2x on the top-left quadrant centre (0.25, 0.25) from t=0: a cursor at (480, 270) source px is exactly
    # the focus centre, so after zoom it must sit at the centre of the box, not where it was un-zoomed.
    keys = [{"t": 0, "z": 2.0, "x": 0.25, "y": 0.25}]
    cmds = capture.cursor_commands([{"t": 2.0, "x": 480, "y": 270}], 0, 1, 5, (1920, 1080), (96, 54, 1728, 972), keys, ring=38)
    last = cmds[-1]
    x = int(last.split("x ")[1].split(",")[0]); y = int(last.split("y ")[1].rstrip(";"))
    assert abs(x - (96 + 864 - 38)) <= 2 and abs(y - (54 + 486 - 38)) <= 2
    # a point outside the zoomed view is parked off-screen
    off = capture.cursor_commands([{"t": 2.0, "x": 1800, "y": 1000}], 0, 1, 5, (1920, 1080), (0, 0, 1920, 1080), keys)
    assert "x -500" in off[-1]


def test_cursor_respects_letterbox_and_speed():
    # 4:3 capture in a 16:9 box is pillarboxed; speed 2x halves the time
    cmds = capture.cursor_commands([{"t": 4.0, "x": 0, "y": 0}], 0, 2.0, 5, (1440, 1080), (0, 0, 1920, 1080), None, ring=0)
    assert cmds[0].startswith("2.00 ") and "x 240" in cmds[0] and "y 0" in cmds[0]


def test_eval_piecewise_matches_holds():
    ks = capture.smooth_keys([{"t": 2, "z": 2.0, "x": 0.3, "y": 0.3}])
    assert capture.eval_piecewise(ks, "z", 0.5) == 1.0
    assert capture.eval_piecewise(ks, "z", 3.0) == 2.0
    assert 1.0 < capture.eval_piecewise(ks, "z", 1.8) < 2.0


# ------------------------------------------------------------------ edit package
def test_edl_cmx3600_events():
    plan = {"total": 12.0, "scenes": [{"id": "s01", "start": 0, "duration": 5.0}, {"id": "s02", "start": 5.0, "duration": 7.0}]}
    t = edl.build("Two Sum", 30, plan, {"s01": "01_s01_title.mp4", "s02": "02_s02_code.mp4"},
                  {"s01": "01_s01_voice.wav"}, {"music": "music.wav"})
    lines = t.splitlines()
    assert lines[0] == "TITLE: Two Sum" and lines[1] == "FCM: NON-DROP FRAME"
    assert "001  AX       V     C        00:00:00:00 00:00:05:00 01:00:00:00 01:00:05:00" in t
    assert "002  AX       V     C        00:00:00:00 00:00:07:00 01:00:05:00 01:00:12:00" in t
    assert "* FROM CLIP NAME: 02_s02_code.mp4" in t and "A2" in t
    assert edl.tc(1.5, 30) == "00:00:01:15"


# ------------------------------------------------------------------ brand profiles
def test_brand_profiles_switch_tokens_and_channel():
    assert {"practical_guide", "classic"} <= set(theme.available())
    theme.apply("classic")
    try:
        assert theme.TEAL == "#58A6FF" and theme.INK == "#0D1117" and theme.MONOGRAM == "EVF"
        assert os.environ["EVF_BRAND"] == "classic"
    finally:
        theme.apply("practical_guide")
    assert theme.TEAL == "#2EE8D0" and theme.WATERMARK.exists()
    c = cfg_for()
    assert c["brand"] == "practical_guide" and c["channel"]["youtube_handle"] == "@The_Practical_Guide"
    c2 = resolve(base_config(), "youtube", {"brand": "classic"}, None)
    assert c2["channel"]["name"] == "EduVideoForge"
    with pytest.raises(ValueError):
        theme.load_profile("nope")


def test_lesson_brand_cli_override():
    from edu_video_forge.studio import pipeline as PL
    ctx = PL.context(SAMPLE, brand="classic")
    try:
        assert ctx.cfg["brand"] == "classic" and theme.NAME == "classic"
    finally:
        theme.apply("practical_guide")


# ------------------------------------------------------------------ GPU policy
def test_asr_device_policy(monkeypatch):
    gpu.ct2_cuda.cache_clear()
    monkeypatch.setattr(gpu, "ct2_cuda", lambda: 1)
    monkeypatch.setattr(gpu, "vram_gb", lambda default=0: 4.0)
    assert gpu.asr_device({"asr": {"model": "small.en"}}) == ("cuda", "float16")
    assert gpu.asr_device({"asr": {"model": "large-v3-turbo"}}) == ("cuda", "int8_float16")
    monkeypatch.setattr(gpu, "ct2_cuda", lambda: 0)
    assert gpu.asr_device({"asr": {}}) == ("cpu", "int8")
    assert gpu.asr_device({"asr": {"device": "cuda", "compute_type": "int8"}}) == ("cuda", "int8")


# ------------------------------------------------------------------ .env parsing
def test_env_inline_comments_are_not_values(tmp_path, monkeypatch):
    from edu_video_forge.studio import cli
    (tmp_path / ".env").write_text("ELEVENLABS_VOICE_ID=          # your clone id\nA_KEY=abc # note\nB_KEY='x # y'\n#C=1\n")
    for k in ("ELEVENLABS_VOICE_ID", "A_KEY", "B_KEY", "C"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(cli, "ROOT", tmp_path / "nowhere")
    cli.load_env()
    assert "ELEVENLABS_VOICE_ID" not in os.environ
    assert os.environ["A_KEY"] == "abc" and os.environ["B_KEY"] == "x # y" and "C" not in os.environ


# ------------------------------------------------------------------ CLI routing (legacy `generate` untouched)
def test_cli_routes_studio_commands_and_keeps_generate(capsys):
    from edu_video_forge import __main__ as M
    with pytest.raises(SystemExit) as e:
        M.main(["brands"])
    assert e.value.code == 0 and "practical_guide" in capsys.readouterr().out
    with pytest.raises(SystemExit) as e:
        M.main(["generate", "--help"])
    assert e.value.code == 0 and "Generate video from script" in capsys.readouterr().out


# ------------------------------------------------------------------ Blender jobs + remote backend
def _cfg_blender(remote: dict | None = None, backend="remote"):
    c = cfg_for()
    c["blender"]["backend"] = backend
    if remote is not None:
        c["blender"]["remote"] = {**c["blender"]["remote"], **remote}
    return c


def test_blender_job_is_relative_and_stable():
    lesson = load_lesson(SAMPLE)
    sc = next(s for s in lesson.scenes if s.type == "blender")
    c = cfg_for()
    j1 = blender.build_job(lesson, sc, c, 3.0, 640, 360, 24)
    j2 = blender.build_job(lesson, sc, c, 3.0, 640, 360, 24)
    assert j1["key"] == j2["key"] and j1["params"]["out"] == "frames/f_"
    assert set(j1["files"]) == {"_common.py", "main.py"} and j1["params"]["vram_gb"] == 4
    assert j1["params"]["brand"]["accent"] == "#2EE8D0"
    j3 = blender.build_job(lesson, sc, c, 4.0, 640, 360, 24)
    assert j3["key"] != j1["key"]
    args = blender.blender_args(j1, "blender", Path("/abs/job"))
    assert str(Path("/abs/job/main.py")) in args and args[-1] == str(Path("/abs/job/params.json"))


def _shims(tmp: Path) -> dict:
    """Fake ssh / scp / blender that operate on a local 'remote home', to exercise the real protocol."""
    home = tmp / "remote_home"
    home.mkdir()
    py = sys.executable
    ssh = tmp / "fake_ssh"
    ssh.write_text(textwrap.dedent(f"""\
        #!{py}
        import os, subprocess, sys
        if os.environ.get("FAKE_DOWN"):
            sys.stderr.write("ssh: connect to host mac port 22: Connection timed out\\n"); sys.exit(255)
        cmd = sys.argv[-1]
        sys.exit(subprocess.run(["bash", "-c", cmd], cwd={str(home)!r}).returncode)
        """))
    scp = tmp / "fake_scp"
    scp.write_text(textwrap.dedent(f"""\
        #!{py}
        import shutil, sys, os
        src, dst = sys.argv[-2], sys.argv[-1]
        m = lambda p: os.path.join({str(home)!r}, p.split(":", 1)[1]) if ":" in p and not p[1:3] == ":\\\\" else p
        shutil.copy(m(src), m(dst))
        """))
    bl = tmp / "fake_blender"
    bl.write_text(textwrap.dedent(f"""\
        #!{py}
        import json, os, sys, zlib, struct
        if "--version" in sys.argv:
            print("Blender 4.2.3 LTS (fake)"); sys.exit(0)
        p = json.load(open(sys.argv[sys.argv.index("--") + 1]))
        os.makedirs("frames", exist_ok=True)
        def png(path):
            raw = b"\\x00\\x00\\x00\\x00"
            def chunk(t, d): return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
            open(path, "wb").write(b"\\x89PNG\\r\\n\\x1a\\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
                                   + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
        for i in range(1, p["frames"] + 1):
            png(os.path.join("frames", "f_%04d.png" % i))
        print("[evf] fake engine", p["engine"], "metal", p["metal"])
        """))
    for f in (ssh, scp, bl):
        f.chmod(f.stat().st_mode | stat.S_IEXEC)
    return {"home": home, "ssh": str(ssh), "scp": str(scp), "blender": str(bl)}


@pytest.mark.skipif(os.name == "nt", reason="uses bash-based fake ssh")
def test_remote_render_roundtrip_and_cache(tmp_path, monkeypatch):
    sh = _shims(tmp_path)
    rc = {"host": "mac-studio.local", "user": "you", "ssh": sh["ssh"], "scp": sh["scp"], "blender": sh["blender"],
          "workdir": "evf-remote-render", "engine": "CYCLES"}
    c = _cfg_blender(rc)
    r = blender.Remote(c["blender"]["remote"])
    ok, det = r.check()
    assert ok and "Blender 4.2.3" in det
    lesson = load_lesson(SAMPLE)
    sc = next(s for s in lesson.scenes if s.type == "blender")
    monkeypatch.setattr(blender, "binary", lambda: None)          # prove it did not render locally
    out = blender.render(lesson, sc, c, 0.5, tmp_path / "vis", 64, 36, 10, cache_dir=tmp_path / "cache")
    assert out and out.exists() and (tmp_path / "vis" / "_s01_blender_job" / "frames" / "f_0005.png").exists()
    assert list((tmp_path / "cache").glob("*.mp4"))
    assert not (sh["home"] / "evf-remote-render").exists() or not any((sh["home"] / "evf-remote-render").iterdir())
    # second render: cache hit, no ssh at all
    monkeypatch.setenv("FAKE_DOWN", "1")
    out.unlink()
    out2 = blender.render(lesson, sc, c, 0.5, tmp_path / "vis", 64, 36, 10, cache_dir=tmp_path / "cache")
    assert out2.exists()


@pytest.mark.skipif(os.name == "nt", reason="uses bash-based fake ssh")
def test_remote_unreachable_falls_back_to_local(tmp_path, monkeypatch):
    sh = _shims(tmp_path)
    monkeypatch.setenv("FAKE_DOWN", "1")
    c = _cfg_blender({"host": "mac-studio.local", "user": "you", "ssh": sh["ssh"], "scp": sh["scp"], "blender": sh["blender"]})
    ok, det = blender.Remote(c["blender"]["remote"]).check()
    assert not ok and "ssh failed" in det
    lesson = load_lesson(SAMPLE)
    sc = next(s for s in lesson.scenes if s.type == "blender")
    called = {}

    def fake_local(job, jobdir, timeout=0):
        called["yes"] = True
        (jobdir / "frames").mkdir(parents=True, exist_ok=True)
        import shutil as _sh
        os.environ.pop("FAKE_DOWN", None)
        return jobdir / "frames"
    monkeypatch.setattr(blender, "binary", lambda: "/usr/bin/blender")
    monkeypatch.setattr(blender, "render_local", fake_local)
    monkeypatch.setattr(blender, "frames_to_mp4", lambda frames, fps, out: out.write_bytes(b"x") or out)
    out = blender.render(lesson, sc, c, 0.5, tmp_path / "vis", 64, 36, 10)
    assert called and out.exists()


def test_backend_choice():
    c = cfg_for()
    assert blender.choose_backend(c) == "local"
    c["blender"]["backend"] = "AUTO"
    assert blender.choose_backend(c) == "auto"
    c["blender"]["backend"] = "weird"
    assert blender.choose_backend(c) == "local"


# ------------------------------------------------------------------ ffmpeg smoke: PiP composite + cursor-after-zoom
@pytest.mark.skipif(not __import__("shutil").which("ffmpeg"), reason="ffmpeg not installed")
def test_ffmpeg_pip_and_cursor_graphs_run(tmp_path):
    from types import SimpleNamespace
    from edu_video_forge.studio.util import duration, run
    W, H, fps = 320, 180, 10
    run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"color=c=white:s={W}x{H}:d=2:r={fps}", tmp_path / "scene.mp4"])
    run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=320x180:d=3:r=10", tmp_path / "face.mp4"])
    seg = {"file": str(tmp_path / "face.mp4"), "src_start": 0, "src_end": 2, "offset": 0, "layout": "pip"}
    out = assemble.composite_camera(tmp_path / "scene.mp4", seg, 2.0, tmp_path / "pip.mp4", W, H, fps, {"pip_reserve": True})
    assert abs(duration(out) - 2.0) < 0.2
    # the reserved margin to the right of the scene (above the face) stays background, not white scene pixels
    g = layout.pip_geometry(W, H)
    sx, sy, sw, sh = g["scene"]
    px = run(["ffmpeg", "-v", "error", "-ss", "1", "-i", out, "-frames:v", "1", "-vf",
              f"crop=1:1:{sx + sw + 4}:{sy + 4},format=gray", "-f", "rawvideo", "-"]).stdout
    assert px and ord(px[0]) < 80
    cap = tmp_path / "s05.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=640x360:d=3:r=10", cap])
    (tmp_path / "s05.cursor.json").write_text(json.dumps([{"t": t / 10, "x": 200, "y": 150} for t in range(30)]))
    sc = SimpleNamespace(id="s05", data={"zoom": [{"t": 0.5, "z": 1.8, "x": 0.3, "y": 0.4}]})
    o2 = capture.process(cap, sc, 2.0, tmp_path / "cap.mp4", W, H, fps)
    assert abs(duration(o2) - 2.0) < 0.2 and (tmp_path / "_s05" / "cursor.cmd").read_text().strip()
