# Recording workflow — Waqar's own voice + on-camera "My take" segments (OBS Studio → edu-video-forge → CapCut)

Series: **Sector Atlas Practical Guides: Semiconductors & Compute**. Voice mode is `own` (Waqar's recorded narration, no
TTS, no cloned voice). Six on-camera segments use `voice: camera`: the cold open (title card with the face cam in the
bottom-right corner) and five full-frame "My take" scenes. Finish and re-cut in **CapCut** on the Windows laptop.

Recording pack (per lesson, generated from `lesson.yaml`): `lessons/<lesson>/recording_pack/`
`narration_teleprompter.md` · `shot_list.md` · `file_map.md` · `recording_tips.md` · `obs/` (OBS scene collections for Windows, macOS, Linux + `BRANDING.md`).
Regenerate after editing `lesson.yaml`: `uv run python scripts/recording_pack.py <lesson dir>` (add `--check` to test it is current).

## 1. Prepare the script and OBS (Windows laptop, PowerShell, in the repo folder)
```powershell
git checkout course-sector-atlas-semiconductors
uv sync --extra asr                      # faster-whisper for aligning your recordings to the script (one-off)
uv run evf prep courses\sector-atlas-semiconductors\lessons\01-01-semiconductors-overview
```
`prep` writes `recording\recording_script.md`, `recording\teleprompter.txt`, `recording\teleprompter.html` (SPACE play,
up/down speed) and `recording\obs-scene-collection.json` (git-ignored, regenerated). A committed copy of the OBS
collection for each OS is in `recording_pack\obs\`.

## 2. Record in OBS Studio
1. OBS > **Scene Collection > Import** > `recording_pack\obs\windows-edu-video-forge.json`. Pick your camera and mic once.
2. Settings > Output > Recording format **MKV**; Settings > Audio > 48 kHz.
3. **Voice-over scenes** (all scenes except the six camera takes): scene *"Own voice (audio only) + Teleprompter"*. Record one
   file per scene. Stop, and rename/convert to `voice\<scene id>.wav`:
   ```powershell
   ffmpeg -i "C:\Users\<you>\Videos\2026-12-08 21-00-00.mkv" -vn -ac 1 -ar 48000 voice\market.wav
   ```
   Or record the whole narration in one go and save it as `voice\take.wav`.
4. **Camera takes** (cold open `open`, and `take-companies`, `take-politics`, `take-india`, `take-environment`, `take-close`):
   scene *"Face only (full-face segments)"* for the My-take scenes, *"Face + Teleprompter (camera mode)"* for the cold open.
   Save each as `recordings\<scene id>.mkv` (keep the video; its audio is your voice for that scene).
5. Use `recording_pack\shot_list.md` for framing and prompts, `recording_pack\narration_teleprompter.md` to read from, and
   `recording_pack\recording_tips.md` for mic, levels and room.
6. A fluffed single line: record it again as `voice\pickups\<line id>.wav` (ids are in the teleprompter, e.g. `market_L03`).

## 3. Build with edu-video-forge
```powershell
uv run evf voice   courses\sector-atlas-semiconductors\lessons\01-01-semiconductors-overview   # cuts your recordings into one clip per line
uv run evf visuals courses\sector-atlas-semiconductors\lessons\01-01-semiconductors-overview
uv run evf render  courses\sector-atlas-semiconductors\lessons\01-01-semiconductors-overview
uv run evf review  courses\sector-atlas-semiconductors\lessons\01-01-semiconductors-overview
uv run evf package courses\sector-atlas-semiconductors\lessons\01-01-semiconductors-overview
# or all at once:
uv run evf all     courses\sector-atlas-semiconductors\lessons\01-01-semiconductors-overview
```
Check `export\...\review.md`: a **placeholder** warning means a line has no recording and got a TTS stand-in; a **low_match**
warning means the aligner matched little of the script (re-record or add a pickup).

## 4. Finish in CapCut
`package` writes `export\<course>__<lesson>\edit\capcut\` :
`NN_<scene>_<type>.mp4` (scene visuals in order), `NN_<scene>_voice.wav` (that scene's narration, your voice),
`music.wav`, `sfx.wav`, `captions.srt`, `README.txt`, plus `edit\timeline.json` and the Resolve/FCPXML timelines.
1. CapCut > New project > **Import** the `capcut` folder.
2. Put `NN_*.mp4` on the main track in number order; put each `NN_<scene>_voice.wav` under its clip, same start.
3. Music and SFX on their own tracks for the full length (lower the music under speech).
4. **Text > Local captions > Import** `captions.srt`.
5. **Camera takes — two ways:**
   * *Pipeline composites it:* if `recordings\<scene>.mkv` exists, the rendered master already shows your face (full frame for
     My-take scenes, bottom-right PiP for the cold open). The face is shown only for the span of the take that the aligner matched
     to the anchor lines; if the slot (`seconds:` in lesson.yaml, 20-22 s) is longer than that, the dashed *Face-cam slot*
     placeholder shows for the rest. Keep the take at least as long as the slot, or shorten `seconds:`.
   * *You place it in CapCut (recommended for free-form "My take"):* the `NN_<scene>_facecam.mp4` files in the CapCut folder are the
     plain placeholder visual. Put your OBS camera clip on a track above it, trim, and mute the placeholder audio. Your take's own
     audio is the voice for that scene, so mute the matching `NN_<scene>_voice.wav` if you use the camera clip's audio (otherwise you
     hear it twice).
6. Add your own touches: punch-ins, lower-thirds (teal `#2EE8D0` on ink `#070C18`), B-roll, sound effects.
7. Export 1080p, 30 fps.

## Notes
* Visuals re-time to your delivery: each scene lasts as long as your recorded lines.
* A My-take slot is at least `seconds:` (20-22 s) long, and grows if your take is longer.
* Regenerate the CapCut package any time with `uv run evf package <lesson>`; it is derived output (kept out of git).
