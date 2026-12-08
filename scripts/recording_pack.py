"""Recording pack for a lesson narrated by Waqar himself (voice modes `own` / `camera`), for OBS Studio + CapCut.

    uv run python scripts/recording_pack.py courses/<course>/lessons/<lesson>          # writes <lesson>/recording_pack/
    uv run python scripts/recording_pack.py <lesson> --check                            # exit 1 if the pack is stale

Writes (committed; the git-ignored `recording/` folder that `evf prep` fills is regenerated on every machine):
  narration_teleprompter.md   every narration line, large readable chunks, with the line id and the file to save
  shot_list.md                camera takes (cold open, "My take" segments): framing, prompts, file names
  file_map.md                 scene -> recording file the pipeline reads, and what the pipeline does with it
  recording_tips.md           mic, levels, room, OBS settings
  obs/<os>-edu-video-forge.json   OBS scene collection (Windows / macOS / Linux): face cam, teleprompter, PiP, mic filters
  obs/BRANDING.md             how the practical_guide look is applied (OBS) and where (CapCut)
The pack is generated from lesson.yaml, so it never drifts from the video spec.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from edu_video_forge.studio.package import obs                     # noqa: E402
from edu_video_forge.studio.spec import load_lesson                # noqa: E402

VOICE_DIR = {"own": "voice", "camera": "recordings"}


def rec_file(sc) -> str:
    ext = "wav" if sc.voice == "own" else "mkv"
    return f"{VOICE_DIR.get(sc.voice, 'voice')}/{sc.id}.{ext}"


def kind(sc) -> str:
    if sc.type == "facecam":
        return "CAMERA · My take (full frame)"
    if sc.voice == "camera":
        return f"CAMERA · cold open (face cam {sc.camera})" if sc.type == "title" else f"CAMERA ({sc.camera})"
    return "VOICE-OVER · own voice, audio only"


def est(sc) -> float:
    return sum(len(l.text.split()) for l in sc.lines) / 2.45


def narration_md(l) -> str:
    out = [f"# Narration teleprompter — {l.title}", "",
           "Read in **large chunks**: one bullet = one narration line = one animation beat in the video.",
           "Leave about **1 second of silence between lines** and 2 seconds at the end of a scene. Fluffed a line? Pause, "
           "then read that line again; the aligner keeps the last good read.",
           "",
           "Save **one file per scene** with the name in the scene header (recommended), or record everything in one go "
           "and save it as `voice/take.wav` (the camera takes are separate files either way). OBS records `.mkv`; convert "
           "audio-only takes with `ffmpeg -i take.mkv -vn -ac 1 -ar 48000 voice/<scene id>.wav` (see file_map.md).", ""]
    for i, sc in enumerate(l.scenes, 1):
        out += [f"## {i:02d} · {sc.id} · {kind(sc)}", f"**Save as:** `{rec_file(sc)}`  ·  ~{est(sc):.0f} s spoken", ""]
        if sc.type == "facecam":
            out += ["_Anchor lines (the aligner looks for these; say them your way):_", ""]
        for ln in sc.lines:
            out.append(f"- **`{ln.id}`**  {ln.text}")
        pts = sc.data.get("talking_points") or []
        if pts:
            out += ["", "_Talking points (prompts only, not a script — improvise between the anchors):_", ""]
            out += [f"  - {p}" for p in pts]
        out.append("")
    return "\n".join(out).rstrip() + "\n"


def shot_list_md(l) -> str:
    cams = [(i, sc) for i, sc in enumerate(l.scenes, 1) if sc.voice == "camera"]
    out = [f"# Shot list — camera takes — {l.title}", "",
           f"{len(cams)} on-camera takes. Everything else is voice-over only (audio, no camera).", "",
           "| # | Scene | Position | Framing / OBS scene | File to save | Slot |", "|---|---|---|---|---|---|"]
    ids = [s.id for s in l.scenes]
    for i, sc in cams:
        prev = ids[i - 2] if i > 1 else None
        nxt = ids[i] if i < len(ids) else None
        pos = f"after `{prev}`" if prev else "video start"
        if nxt:
            pos += f", before `{nxt}`"
        framing = ("Full frame, you centred, chest-up" if sc.type == "facecam"
                   else "Title card + face cam in bottom-right corner (PiP); OBS scene 'Screen + Face PiP' or 'Face + Teleprompter'")
        obs_scene = "'Face only (full-face segments)'" if sc.type == "facecam" else "'Face + Teleprompter (camera mode)'"
        slot = sc.data.get("seconds")
        out.append(f"| {i} | `{sc.id}` | {pos} | {framing}; OBS: {obs_scene} | `recordings/{sc.id}.mkv` | "
                   f"{'~' + str(int(slot)) + ' s reserved' if slot else 'follows narration'} |")
    out += ["", "## Prompts per take", ""]
    for i, sc in cams:
        out += [f"### {i:02d} · `{sc.id}` · {sc.chapter or sc.title}", "", "**Anchor lines:**", ""]
        out += [f"- `{ln.id}` {ln.text}" for ln in sc.lines]
        pts = sc.data.get("talking_points") or []
        if pts:
            out += ["", "**Talking points (prompts, not a script):**", ""] + [f"- {p}" for p in pts]
        out.append("")
    out += ["## Framing checklist", "",
            "- Eyes on the lens (put the teleprompter / notes just under or beside the camera), head-room small, chest-up.",
            "- Full-frame takes: keep the lower-left corner free of hands and props; a teal lower-third with your name can be added in CapCut.",
            "- Cold-open PiP: the pipeline shrinks the title card into the top-left and puts you bottom-right, so look into the lens, not at the screen.",
            "- Record 2 s of silence before and after each take (room tone) so CapCut has handles for cross-fades.",
            "- Do a 10-second test recording and play it back before the real takes."]
    return "\n".join(out) + "\n"


def file_map_md(l) -> str:
    out = [f"# File map — where each recording goes — {l.title}", "",
           "Paths are relative to the lesson folder. The pipeline picks files up by **scene id**.", "",
           "| # | Scene id | Type | Voice | File the pipeline reads | Used for |", "|---|---|---|---|---|---|"]
    for i, sc in enumerate(l.scenes, 1):
        use = ("audio + full-frame picture" if sc.type == "facecam" else
               "audio + face-cam PiP" if sc.voice == "camera" else "audio (narration)")
        out.append(f"| {i} | `{sc.id}` | {sc.type} | {sc.voice} | `{rec_file(sc)}` | {use} |")
    out += ["", "Other inputs the pipeline understands:", "",
            "- `voice/take.wav` — one long read of all `own` narration lines (auto-split per line by alignment).",
            "- `recordings/take.mkv` — one long camera take for all `camera` lines.",
            "- `voice/pickups/<line id>.wav` — re-record one line, e.g. `voice/pickups/market_L03.wav`; wins over everything.",
            "",
            "Accepted containers: wav, m4a, mp3, flac, aiff (audio) and mkv, mp4, mov (video; OBS on Windows records mkv by default). "
            "Per-scene files win over `take.*` for that scene. A line with no recording gets a TTS placeholder and `review` warns.",
            "",
            "Convert an OBS audio-only recording (Windows PowerShell):", "",
            "```powershell",
            "ffmpeg -i \"C:\\Users\\<you>\\Videos\\2026-12-08 21-00-00.mkv\" -vn -ac 1 -ar 48000 voice\\market.wav",
            "```"]
    return "\n".join(out) + "\n"


TIPS = """# Recording tips — voice and camera (OBS Studio)

## Microphone and levels
- Use a USB or XLR mic 15-20 cm from your mouth, slightly off-axis (not straight in front) to cut plosives; add a pop filter.
- In OBS, Audio Mixer > Mic/Aux: aim for peaks around **-12 dB to -6 dB** (yellow), never in the red. Too quiet is easier to fix than clipped.
- The exported OBS collection already adds **Noise Suppression (RNNoise)** and a **Compressor (3:1, -20 dB)** to the mic. Keep them on; the pipeline also denoises, de-esses and compresses.
- Record **48 kHz** audio: OBS > Settings > Audio > Sample Rate 48 kHz. Channels: mono is fine for one mic.

## Room
- Soft room: curtains, carpet, a wardrobe of clothes, a blanket behind the mic. Avoid bare walls, fans, AC and fridge hum.
- Turn off notifications on the phone and laptop; close apps that beep.
- Do 5 s of silence at the start of the session (room tone) so noise reduction has a sample.

## Voice delivery (own voice, voice-over scenes)
- Sit or stand; standing gives more energy. Read to one imagined viewer, not to the page.
- Leave ~1 s between lines. If you stumble, stop, breathe, and repeat the **whole line**; the aligner keeps the last good read.
- Numbers: say them the way they are written ("216 billion dollars"). Acronyms with a `say:` note in lesson.yaml are for TTS only; say them naturally.
- Keep the same mic distance and tone across sessions so scenes match.

## Camera
- Light: one soft key light 45 degrees to the side, slightly above eye level; a window in front of you also works. Avoid a bright window behind you.
- Background: tidy, a little depth, brand colours if possible (teal accent, ink navy wall / LED strip).
- Resolution 1920x1080, 30 fps. OBS > Settings > Video. Recording format **MKV** (Settings > Output; remux to MP4 only if needed: File > Remux Recordings).
- Frame: eyes on the upper third line, chest-up. Look into the lens.

## OBS scene collection (in `obs/`)
Import the file for your OS: **Scene Collection > Import**. Then pick your camera, mic and display once (device names are left blank on purpose).
Scenes: *Face + Teleprompter (camera mode)*, *Face only (full-face segments)*, *Screen + Face PiP*, *Own voice (audio only) + Teleprompter*, plus capture scenes.
The teleprompter sources read `recording/teleprompter.txt` / `.html` produced by `uv run evf prep <lesson>`; the scrolling HTML one is controlled with SPACE (play), up/down (speed), left/right (line).

## Takes and naming
- One recording per scene, named by scene id: `voice/market.wav`, `recordings/take-india.mkv`. See `file_map.md`.
- Keep the raw OBS files; only put the converted / renamed copies in the lesson folder.
"""


def branding_md() -> str:
    return """# Brand look for the recording set-up (practical_guide)

Palette (brands/practical_guide/brand.yaml): ink navy `#070C18` / `#040B1B`, surface `#0E1524`, teal accent `#2EE8D0`,
text `#F3F6FB`. Fonts: Geist (display), Inter (body), Geist Mono (labels). Logo: `brands/practical_guide/logo.png`,
watermark: `brands/practical_guide/watermark.png`.

**In the pipeline (automatic):** every scene template, the watermark, the PiP border of the cold-open face cam and the
placeholder frame of a "My take" slot use these colours. The PiP geometry (scene 75 % top-left, face 20 % width
bottom-right, teal border) is shared by the ffmpeg composite and the OBS collection, so what you frame in OBS matches
the final layout.

**In OBS (manual, optional):** to put the logo in a corner while recording, add Sources > Image > `brands/practical_guide/logo.png`
and scale it to ~120 px. It is only for your own monitoring; the final watermark is added by the pipeline.

**In CapCut:** the exported clips already carry the brand look. If you add a lower-third for a "My take", use teal
`#2EE8D0` for the accent bar, ink `#070C18` at 85 % for the band, Geist Bold for the name and Inter for the role.
"""


def build(lesson_dir: Path) -> dict[str, str]:
    l = load_lesson(lesson_dir)
    files = {"narration_teleprompter.md": narration_md(l), "shot_list.md": shot_list_md(l), "file_map.md": file_map_md(l),
             "recording_tips.md": TIPS, "obs/BRANDING.md": branding_md()}
    return files


def write_obs(lesson_dir: Path, out_dir: Path) -> list[Path]:
    rec = lesson_dir / "recording"
    made = []
    for os_name in ("windows", "mac", "linux"):
        p = obs.write(out_dir / "obs" / f"{os_name}-edu-video-forge.json", rec / "teleprompter.txt", rec / "teleprompter.html",
                      1920, 1080, os_name=os_name)
        made.append(p)
    return made


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("lesson")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    p = Path(a.lesson)
    pack = p / "recording_pack"
    files = build(p)
    if a.check:
        stale = [n for n, t in files.items() if not (pack / n).exists() or (pack / n).read_text(encoding="utf-8") != t]
        if stale:
            print("stale:", ", ".join(stale))
        sys.exit(1 if stale else 0)
    for n, t in files.items():
        (pack / n).parent.mkdir(parents=True, exist_ok=True)
        (pack / n).write_text(t, encoding="utf-8")
    for q in write_obs(p, pack):
        print("wrote", q)
    print("wrote", ", ".join(files))
