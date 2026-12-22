"""Edit package: everything to finish or re-cut the lesson by hand in CapCut (Windows/Mac), DaVinci Resolve
(Windows/Mac), Final Cut Pro (Mac only) or OBS.

export/<lesson>/
  <slug>.mp4  <slug>.srt  chapters.txt  youtube.json  youtube.md  thumbnail.jpg  review.md
  edit/capcut/NN_<scene>_<type>.mp4        per-scene clips in order (drag the folder into CapCut)  <- main path on Windows
  edit/capcut/NN_<scene>_voice.wav         per-scene narration
  edit/capcut/music.wav  sfx.wav  captions.srt  README.txt
  edit/<slug>.edl                          DaVinci Resolve / Premiere timeline (CMX 3600; media = edit/capcut/)
  edit/<slug>.fcpxml                       Final Cut Pro (Mac) timeline; also imports into DaVinci Resolve
  edit/obs/edu-video-forge.json            OBS scene collection for this machine (Windows: dshow/WASAPI sources)
                                           incl. Human Hook / PiP Webcam + Canvas / Live WebGL / Split-Screen / Outro CTA
  edit/capcut/markers.csv|.srt RETENTION.md  retention cues (hook, chapters, pattern interrupts, quiz countdowns, CTA)
  edit/capcut/export_presets.json          YouTube 1080p30/60, 4K, Shorts 9:16
  edit/retention.json                      the same plan, machine-readable
  edit/README.txt                          which file to open in which editor
  recording/                               recording script, teleprompter.txt / .html
"""
from __future__ import annotations

import shutil
from pathlib import Path

import numpy as np
import soundfile as sf

from ..render.captions import cues
from ..util import write_json
from . import edl, fcpxml, obs, retention

SR = 48000


def build(lesson, cfg, plan, visuals, mix: dict, chapters, export: Path, work: Path) -> Path:
    W, H, fps = cfg["video"]["width"], cfg["video"]["height"], cfg["video"]["fps"]
    ed = export / "edit"
    if ed.exists():
        shutil.rmtree(ed)
    cap = ed / "capcut"
    cap.mkdir(parents=True)
    voice, _ = sf.read(mix["stems"]["voice"], dtype="float32")
    files, vnames, anames = {}, {}, {}
    for k, s in enumerate(plan["scenes"], 1):
        stem = f"{k:02d}_{s['id']}_{s['type']}"
        dst = cap / f"{stem}.mp4"
        shutil.copy2(visuals[s["id"]]["path"], dst)
        files[s["id"]] = dst
        vnames[s["id"]] = dst.name
        a = voice[int(s["start"] * SR): int((s["start"] + s["duration"]) * SR)]
        sf.write(cap / f"{k:02d}_{s['id']}_voice.wav", a, SR)
        anames[s["id"]] = f"{k:02d}_{s['id']}_voice.wav"
    for k in ("music", "sfx"):
        if k in mix["stems"]:
            shutil.copy2(mix["stems"][k], cap / f"{k}.wav")
    srt = export / f"{lesson.slug}.srt"
    if srt.exists():
        shutil.copy2(srt, cap / "captions.srt")
    (cap / "README.txt").write_text(
        "CapCut (Windows / Mac): New project > Import > select this whole folder. Drop NN_*.mp4 on the main track in\n"
        "order, NN_*_voice.wav under each clip (same start), music.wav + sfx.wav on their own tracks for the full\n"
        "length, then Text > Local captions > Import captions.srt.\n"
        f"Scene clips carry {cfg['video'].get('transition_s', 0.45)}s of extra tail for transitions.\n", encoding="utf-8")
    stems = {k: v for k, v in mix["stems"].items()}
    (ed / f"{lesson.slug}.edl").write_text(edl.build(lesson.title, fps, plan, vnames, anames,
                                                     {k: f"{k}.wav" for k in ("music", "sfx") if k in mix["stems"]}),
                                           encoding="utf-8")
    (ed / f"{lesson.slug}.fcpxml").write_text(fcpxml.build(lesson.title, fps, W, H, plan, files, stems, cues(plan), chapters),
                                             encoding="utf-8")
    rec = work / "recording"
    pages = sorted((lesson.dir / "recording" / "webgl").glob("*.html")) if (lesson.dir / "recording" / "webgl").exists() else []
    obs.write(ed / "obs" / "edu-video-forge.json", lesson.dir / "recording" / "teleprompter.txt",
              lesson.dir / "recording" / "teleprompter.html", W, H, cam=cfg.get("camera"),
              canvas_file=(export / f"{lesson.slug}.mp4").resolve(), webgl_page=pages[0] if pages else None)
    retention.write(lesson, plan, chapters, ed, cfg, visuals)
    (ed / "README.txt").write_text(
        "Finish or re-cut this lesson by hand:\n"
        "  CapCut (Windows/Mac)   capcut/ folder: see capcut/README.txt\n"
        f"  DaVinci Resolve        File > Import > Timeline > {lesson.slug}.edl (media: capcut/). Or import the .fcpxml\n"
        "                         to also get captions and chapter markers.\n"
        f"  Final Cut Pro (Mac)    File > Import > XML > {lesson.slug}.fcpxml\n"
        "  OBS Studio             Scene Collection > Import > obs/edu-video-forge.json, then pick camera/mic/display once.\n"
        "Retention pass (10 min): capcut/RETENTION.md + import capcut/markers.srt as a cue track.\n",
        encoding="utf-8")
    if rec.exists():
        shutil.copytree(rec, export / "recording", dirs_exist_ok=True)
    write_json(ed / "timeline.json", plan)
    return ed
