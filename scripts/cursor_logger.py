#!/usr/bin/env python3
"""Log mouse position + clicks while OBS records, for the cursor-highlight effect in capture scenes.

Windows (no extra packages, uses the Win32 API via ctypes; DPI-aware so coordinates match OBS Display Capture):
  .venv\\Scripts\\python scripts\\cursor_logger.py courses\\x\\lessons\\y\\captures\\s05.cursor.json
macOS:
  uv run --with pyobjc-framework-Quartz scripts/cursor_logger.py courses/x/lessons/y/captures/s05.cursor.json
Linux / anything else: pip install pynput (the `capture` extra).

Start it right when you hit Record in OBS; Ctrl+C to stop. Writes [{t, x, y, click}] in capture pixels. The
pipeline applies the ring *after* any zoom/pan, so `zoom:` keys and the cursor can be used together.
Name the file like the capture (captures/s05.mkv -> captures/s05.cursor.json).
"""
import json
import platform
import sys
import time

out = sys.argv[1] if len(sys.argv) > 1 else "cursor.json"
FPS = 30


def sampler():
    """Return a function () -> (x, y, button_down) in physical screen pixels."""
    sysname = platform.system()
    if sysname == "Windows":
        import ctypes
        from ctypes import wintypes
        try:                                            # per-monitor DPI aware -> physical pixels (like OBS)
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            ctypes.windll.user32.SetProcessDPIAware()
        pt = wintypes.POINT()
        user32 = ctypes.windll.user32
        ox = user32.GetSystemMetrics(76)                # SM_XVIRTUALSCREEN (multi-monitor origin)
        oy = user32.GetSystemMetrics(77)

        def f():
            user32.GetCursorPos(ctypes.byref(pt))
            return pt.x - ox, pt.y - oy, bool(user32.GetAsyncKeyState(0x01) & 0x8000)
        return f, 1.0
    if sysname == "Darwin":
        from AppKit import NSEvent, NSScreen  # type: ignore
        import Quartz  # type: ignore
        scale = NSScreen.mainScreen().backingScaleFactor()
        h = NSScreen.mainScreen().frame().size.height

        def f():
            p = NSEvent.mouseLocation()
            down = bool(Quartz.CGEventSourceButtonState(Quartz.kCGEventSourceStateCombinedSessionState, 0))
            return p.x * scale, (h - p.y) * scale, down
        return f, scale
    from pynput import mouse  # type: ignore
    state = {"down": False}
    ctl = mouse.Controller()
    mouse.Listener(on_click=lambda x, y, b, pressed: state.__setitem__("down", pressed)).start()

    def f():
        x, y = ctl.position
        return x, y, state["down"]
    return f, 1.0


get, scale = sampler()
t0, track, last = time.time(), [], False
print(f"logging cursor to {out} (scale {scale}); Ctrl+C to stop")
try:
    while True:
        x, y, down = get()
        track.append({"t": round(time.time() - t0, 3), "x": round(x), "y": round(y), "click": down and not last})
        last = down
        time.sleep(1 / FPS)
except KeyboardInterrupt:
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(track, fh)
    print(f"saved {len(track)} points")
