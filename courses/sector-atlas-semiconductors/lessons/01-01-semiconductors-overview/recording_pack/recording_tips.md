# Recording tips — voice and camera (OBS Studio)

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
