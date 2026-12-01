"""CMX 3600 EDL for DaVinci Resolve (also Premiere / Vegas): scene clips on V1, per-scene narration on A1, music and
SFX stems on A2/A3. Resolve: File > Import > Timeline > (this .edl), then point it at the edit/capcut/ folder when it
asks for media; clips are matched by the `* FROM CLIP NAME:` comments. FCPXML from the same package also imports
into Resolve (File > Import > Timeline) and keeps captions/markers; the EDL is the simplest, most robust option.
"""
from __future__ import annotations


def tc(sec: float, fps: int, hour: int = 0) -> str:
    f = int(round(sec * fps))
    h, f = divmod(f, 3600 * fps)
    m, f = divmod(f, 60 * fps)
    s, f = divmod(f, fps)
    return f"{h + hour:02d}:{m:02d}:{s:02d}:{f:02d}"


def build(title: str, fps: int, plan: dict, video_names: dict, voice_names: dict, stems: dict | None = None) -> str:
    """video_names / voice_names: scene id -> file name in the package folder."""
    t = title.replace("²", "2").replace("→", "->")
    t = "".join(c for c in t if 32 <= ord(c) < 127)        # CMX 3600 is plain ASCII
    out = [f"TITLE: {t[:70]}", "FCM: NON-DROP FRAME", ""]
    n = 0

    def ev(reel, track, src_in, src_out, rec_in, rec_out, name):
        nonlocal n
        n += 1
        out.append(f"{n:03d}  {reel:<8} {track:<5} C        {tc(src_in, fps)} {tc(src_out, fps)} "
                   f"{tc(rec_in, fps, 1)} {tc(rec_out, fps, 1)}")
        out.append(f"* FROM CLIP NAME: {name}")
        out.append("")

    for s in plan["scenes"]:
        d = s["duration"]
        if s["id"] in video_names:
            ev("AX", "V", 0, d, s["start"], s["start"] + d, video_names[s["id"]])
    for s in plan["scenes"]:
        d = s["duration"]
        if s["id"] in voice_names:
            ev("AX", "A", 0, d, s["start"], s["start"] + d, voice_names[s["id"]])
    total = plan["total"]
    for trk, key in (("A2", "music"), ("A3", "sfx")):
        if stems and key in stems:
            ev("AX", trk, 0, total, 0, total, stems[key])
    return "\n".join(out) + "\n"
