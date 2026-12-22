"""OBS Studio scene collection (Scene Collection > Import) for recording own-voice, camera and screen captures.

Device/window IDs are left blank: pick camera, mic, display and windows once after import; OBS remembers them.
Recording files go to the lesson folders the pipeline reads: recordings/ (camera), voice/ (own), captures/ (screen).

Human-in-the-loop presets (YPP: real human presence; retention: faces + pattern interrupts):
  Human Hook (full-screen, 15-30 s)   face cam full frame + hook prompts (recording/hooks.txt) at the top
  PiP Webcam + Canvas                 the rendered lesson / Manim / Blender clip as a looping media canvas + face PiP
  Live WebGL + Face PiP               the lesson's Three.js page as a Browser Source (right-click > Interact) + face PiP
  Split-Screen Worked Example         screen/whiteboard left 2/3, face right 1/3 (solve a problem live)
  Human Outro + Worksheet CTA         face cam + worksheet call-to-action lower third (recording/cta.txt)
"""
from __future__ import annotations

import json
import platform as _platform
from pathlib import Path

from ..layout import pip_geometry

# Source kinds per OS. Windows: DirectShow webcam, Display/Window Capture, WASAPI audio. macOS: AVFoundation +
# ScreenCaptureKit + CoreAudio. Linux: V4L2 + PipeWire/XSHM + PulseAudio.
KINDS = {
    "windows": {"cam": "dshow_input", "display": ("monitor_capture", {"capture_cursor": True}),
                "window": "window_capture", "mic": "wasapi_input_capture", "desktop": "wasapi_output_capture",
                "intellij": {"window": "IntelliJ IDEA:SunAwtFrame:idea64.exe", "capture_cursor": True},
                "browser": {"window": ":Chrome_WidgetWin_1:chrome.exe", "capture_cursor": True},
                "terminal": {"window": ":CASCADIA_HOSTING_WINDOW_CLASS:WindowsTerminal.exe", "capture_cursor": True},
                "text": "text_gdiplus_v3"},
    "mac": {"cam": "macos-avcapture", "display": ("screen_capture", {"type": 0, "show_cursor": True}),
            "window": "screen_capture", "mic": "coreaudio_input_capture", "desktop": "coreaudio_output_capture",
            "intellij": {"type": 1, "application": "com.jetbrains.intellij"}, "browser": {"type": 1},
            "terminal": {"type": 1, "application": "com.apple.Terminal"}, "text": "text_ft2_source_v2"},
    "linux": {"cam": "v4l2_input", "display": ("xshm_input", {"show_cursor": True}), "window": "xcomposite_input",
              "mic": "pulse_input_capture", "desktop": "pulse_output_capture", "intellij": {}, "browser": {},
              "terminal": {}, "text": "text_ft2_source_v2"},
}


def host_os() -> str:
    s = _platform.system()
    return "windows" if s == "Windows" else ("mac" if s == "Darwin" else "linux")


def _src(name, kind, settings=None):
    return {"name": name, "id": kind, "versioned_id": kind, "settings": settings or {}, "enabled": True,
            "mixers": 255, "volume": 1.0, "flags": 0, "filters": [], "uuid": ""}


def _item(name, x, y, w, h, i):
    return {"name": name, "source_uuid": "", "visible": True, "locked": False, "id": i, "pos": {"x": x, "y": y},
            "bounds": {"x": w, "y": h}, "bounds_type": 2, "bounds_align": 0, "align": 5, "rot": 0.0,
            "scale": {"x": 1.0, "y": 1.0}, "crop_left": 0, "crop_right": 0, "crop_top": 0, "crop_bottom": 0}


def _text(k, os_name, path: Path, W: int, size: int = 48, color: int | None = None) -> dict:
    s = ({"read_from_file": True, "file": str(path), "font": {"face": "Inter", "size": size},
          "extents": True, "extents_cx": int(W * 0.9), "extents_wrap": True} if os_name == "windows" else
         {"from_file": True, "text_file": str(path), "font": {"face": "Inter", "size": size}, "word_wrap": True})
    if color is not None:
        s["color" if os_name == "windows" else "color1"] = color
    return s


def write(out: Path, teleprompter_txt: Path, teleprompter_html: Path, W: int = 1920, H: int = 1080,
          os_name: str | None = None, cam: dict | None = None, canvas_file: Path | None = None,
          webgl_page: Path | None = None, hooks_txt: Path | None = None, cta_txt: Path | None = None) -> Path:
    """canvas_file: rendered lesson/scene clip for the PiP canvas; webgl_page: Three.js page for the live Browser Source;
    hooks_txt / cta_txt: hook prompts and outro CTA text (default: beside the teleprompter, written by `evf prep`)."""
    os_name = os_name or host_os()
    k = KINDS[os_name]
    geo = pip_geometry(W, H, cam)
    px, py, pw, ph = geo["face"]                         # matches the pipeline's PiP rect (reserved corner)
    mic_filters = [{"name": "Noise Suppression", "id": "noise_suppress_filter_v2", "settings": {"method": "rnnoise"}},
                   {"name": "Compressor", "id": "compressor_filter", "settings": {"ratio": 3.0, "threshold": -20.0}}]
    text_settings = ({"read_from_file": True, "file": str(teleprompter_txt), "font": {"face": "Inter", "size": 48},
                      "extents": True, "extents_cx": int(W * 0.9), "extents_wrap": True} if os_name == "windows" else
                     {"from_file": True, "text_file": str(teleprompter_txt), "font": {"face": "Inter", "size": 48},
                      "word_wrap": True})
    sources = [
        _src("Face cam", k["cam"]),
        _src("Display", k["display"][0], dict(k["display"][1])),
        _src("IntelliJ IDEA window", k["window"], dict(k["intellij"])),
        _src("Browser window (Colab / Jupyter)", k["window"], dict(k["browser"])),
        _src("Terminal window", k["window"], dict(k["terminal"])),
        _src("Teleprompter (text)", k["text"], text_settings),
        _src("Teleprompter (scrolling)", "browser_source", {"is_local_file": True, "local_file": str(teleprompter_html),
                                                             "width": 1280, "height": 1080}),
    ]
    rec = Path(teleprompter_txt).parent
    hooks_txt = Path(hooks_txt or rec / "hooks.txt")
    cta_txt = Path(cta_txt or rec / "cta.txt")
    sources += [
        _src("Hook prompts (text)", k["text"], _text(k, os_name, hooks_txt, W, 40)),
        _src("Worksheet CTA (text)", k["text"], _text(k, os_name, cta_txt, W, 56, 0xFFD0E82E)),
        _src("Lesson canvas (rendered clip)", "ffmpeg_source", {"is_local_file": True, "local_file": str(canvas_file or ""),
                                                                 "looping": True, "restart_on_activate": True,
                                                                 "close_when_inactive": True}),
        _src("Live WebGL (Browser Source)", "browser_source", {"is_local_file": bool(webgl_page), "local_file": str(webgl_page or ""),
                                                               "url": "" if webgl_page else "https://threejs.org/examples/",
                                                               "width": W, "height": H, "fps_custom": True, "fps": 60,
                                                               "reroute_audio": False, "shutdown": False}),
    ]
    mic = _src("Mic", k["mic"])
    mic["filters"] = mic_filters
    sources.append(mic)
    sx, sy, sw, sh = geo["scene"] or (0, 0, W, H)
    scenes = {
        "Face + Teleprompter (camera mode)": [("Face cam", 0, 0, W, H), ("Teleprompter (text)", int(W * 0.05), int(H * 0.04), int(W * 0.9), int(H * 0.25))],
        "Face only (full-face segments)": [("Face cam", 0, 0, W, H)],
        "Screen + Face PiP": [("Display", 0, 0, W, H), ("Face cam", px, py, pw, ph)],
        "IntelliJ capture": [("IntelliJ IDEA window", 0, 0, W, H)],
        "Colab / Jupyter capture": [("Browser window (Colab / Jupyter)", 0, 0, W, H)],
        "Terminal capture": [("Terminal window", 0, 0, W, H)],
        "Own voice (audio only) + Teleprompter": [("Teleprompter (scrolling)", 0, 0, W, H)],
        # human-in-the-loop presets (docs/HUMAN_IN_THE_LOOP.md)
        "Human Hook (full-screen, 15-30 s)": [("Face cam", 0, 0, W, H), ("Hook prompts (text)", int(W * 0.05), int(H * 0.03), int(W * 0.9), int(H * 0.18))],
        "PiP Webcam + Canvas": [("Lesson canvas (rendered clip)", sx, sy, sw, sh), ("Face cam", px, py, pw, ph)],
        "Live WebGL + Face PiP": [("Live WebGL (Browser Source)", sx, sy, sw, sh), ("Face cam", px, py, pw, ph)],
        "Split-Screen Worked Example": [("Display", 0, 0, int(W * 2 / 3), H), ("Face cam", int(W * 2 / 3), int(H * 0.25), W - int(W * 2 / 3), int(H * 0.5))],
        "Human Outro + Worksheet CTA": [("Face cam", 0, 0, W, H), ("Worksheet CTA (text)", int(W * 0.05), int(H * 0.8), int(W * 0.9), int(H * 0.14))],
    }
    for name, items in scenes.items():
        sources.append(_src(name, "scene", {"id_counter": len(items), "custom_size": False,
                                            "items": [_item(n, *geo_, i + 1) for i, (n, *geo_) in enumerate(items)]}))
    doc = {"name": "edu-video-forge", "current_scene": "Face + Teleprompter (camera mode)",
           "current_program_scene": "Face + Teleprompter (camera mode)", "scene_order": [{"name": n} for n in scenes],
           "sources": sources, "groups": [], "transitions": [], "current_transition": "Fade", "transition_duration": 300,
           "DesktopAudioDevice1": {"name": "Desktop Audio", "id": k["desktop"]},
           "AuxAudioDevice1": {"name": "Mic", "id": k["mic"]}}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=2), encoding="utf-8")
    return out
