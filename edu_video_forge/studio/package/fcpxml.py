"""FCPXML 1.10 for Final Cut Pro (also opens in DaVinci Resolve). Adapted from waqarys/eduvid-pipeline-mac.

Spine: one clip per scene. Connected lanes: -1 voice (dialogue), -2 music, -3 sfx (effects); captions lane 1;
chapter markers at chapter starts; a marker per scene naming its type so you can find "terminal", "dsa"...
"""
from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape, quoteattr


def T(sec: float, fps: int) -> str:
    return f"{int(round(sec * fps))}/{fps}s"


def build(name: str, fps: int, W: int, H: int, plan: dict, scene_files: dict, stems: dict, cues: list[dict],
          chapters: list[dict]) -> str:
    res = [f'<format id="r0" name="FFVideoFormat{H}p{fps}" frameDuration="1/{fps}s" width="{W}" height="{H}" colorSpace="1-1-1 (Rec. 709)"/>']
    n = [0]

    def asset(path, dur, video, audio, label):
        n[0] += 1
        i = f"a{n[0]}"
        at = f'id="{i}" name={quoteattr(label)} start="0s" duration="{T(dur, fps)}"'
        at += ' hasVideo="1" format="r0" videoSources="1"' if video else ""
        at += ' hasAudio="1" audioSources="1" audioChannels="1" audioRate="48000"' if audio else ""
        res.append(f'<asset {at}><media-rep kind="original-media" src={quoteattr(Path(path).resolve().as_uri())}/></asset>')
        return i

    total = plan["total"]
    stem_ids = {k: asset(p, total, False, True, k) for k, p in stems.items()}
    inside = lambda t, s: s["start"] <= t < s["start"] + s["duration"]
    spine = []
    for k, s in enumerate(plan["scenes"]):
        aid = asset(scene_files[s["id"]], s["duration"] + s["pad"], True, False, s["id"])
        kids = []
        if k == 0:
            for lane, (key, role) in zip((-1, -2, -3), (("voice", "dialogue"), ("music", "music"), ("sfx", "effects"))):
                if key in stem_ids:
                    kids.append(f'<asset-clip ref="{stem_ids[key]}" lane="{lane}" offset="0s" name="{key}" '
                                f'duration="{T(total, fps)}" audioRole="{role}"/>')
        kids.append(f'<marker start="0s" duration="1/{fps}s" value={quoteattr(s["type"] + " · " + s["title"])}/>')
        for ch in chapters:
            if inside(ch["t"], s):
                kids.append(f'<chapter-marker start="{T(ch["t"] - s["start"], fps)}" duration="1/{fps}s" '
                            f'value={quoteattr(ch["title"])} posterOffset="0s"/>')
        for j, c in enumerate(cues):
            if inside(c["start"], s):
                kids.append(f'<caption lane="1" offset="{T(c["start"] - s["start"], fps)}" duration="{T(c["end"] - c["start"], fps)}" '
                            f'name={quoteattr(c["text"][:30])} role="SRT?captionFormat=SRT.en"><text placement="bottom">'
                            f'<text-style ref="ts{k}_{j}">{escape(c["text"])}</text-style></text>'
                            f'<text-style-def id="ts{k}_{j}"><text-style font="Inter" fontSize="13" fontColor="1 1 1 1" '
                            f'backgroundColor="0 0 0 1"/></text-style-def></caption>')
        spine.append(f'<asset-clip ref="{aid}" offset="{T(s["start"], fps)}" name={quoteattr(s["id"] + " · " + s["type"])} '
                     f'duration="{T(s["duration"], fps)}" start="0s">' + "".join(kids) + "</asset-clip>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE fcpxml>\n<fcpxml version="1.10">\n<resources>\n'
            + "\n".join(res) + '\n</resources>\n<library>\n<event name="edu-video-forge">\n'
            f'<project name={quoteattr(name)}>\n<sequence format="r0" duration="{T(total, fps)}" tcStart="0s" tcFormat="NDF" '
            'audioLayout="stereo" audioRate="48k">\n<spine>\n' + "\n".join(spine)
            + "\n</spine>\n</sequence>\n</project>\n</event>\n</library>\n</fcpxml>\n")
