# Architecture: where AI is used and where your own work plugs in

edu-video-forge has two pipelines:

1. **Legacy generator** (`edu-video-forge generate`): Markdown script -> edge-tts -> renderers -> MP4. Unchanged.
2. **Course studio** (`evf`): course.yaml -> modules -> lesson.yaml scenes. Stages:
   `prep` -> `voice` -> `visuals` -> `render` -> `review` (+ YPP audit) -> `package`. `evf all` runs them all.

## Studio stages

| Stage | Module | What it does | Automation / AI | Your own work can plug in |
|---|---|---|---|---|
| draft | `studio/write/llm.py` (`evf write`) | drafts lesson.yaml from notes | **LLM** (optional; needs an API key) | write lesson.yaml or `script.md` yourself (`evf script --from`) |
| prep | `studio/prep` | validates, writes recording script, teleprompter, OBS collection | templates | `evf script` writes a narration sheet + teleprompter for manual recording |
| voice | `studio/voice/stage.py` | one clip per narration line | **TTS** (elevenlabs, kokoro, edge, sapi, say, espeak) when a line has no recording | own voice: `voice/take.*`, `voice/<scene>.*`, `voice/lines/<line>.*`, `voice/pickups/`, camera `recordings/`. Manual mode aligns by pauses (ffmpeg silencedetect), no model, no network |
| visuals | `studio/visuals/render.py` | one clip per scene | auto Manim templates, ModernGL shaders, Three.js WebGL, Blender | `slides` (your PPTX/PDF/PNG), `drawing` (tablet PNG/SVG or OBS pen recording), `manim` (your own scene file), `library` (subject templates you parameterise), captures, camera, Blender clips |
| render | `studio/render` | mixes voice, sfx, music; burns nothing; writes SRT | ffmpeg | your recorded audio |
| review | `studio/review/checks.py`, `review/ypp.py` | checks + YPP audit | rules only | `export/provenance.json` records the mode and your human assets; `evf ypp --signoff` |
| package | `studio/package` | thumbnail, youtube.md, chapters, CapCut/FCPXML/OBS edit package, reach pack | templates from your titles/summary (no LLM) | `evf capcut import` brings back your finished CapCut export |

## Production modes

`mode:` in lesson.yaml, course.yaml or studio.yaml, or `--mode` on the command line. Priority: CLI > lesson > course > studio > `auto`.
Implemented in `studio/modes.py`.

* **manual**: `voice/stage.py` routes to `voice/manual.py` (no TTS unless `allow_tts`), and the CLI wraps the run in `offline_guard`, which blocks outbound socket connections in the `evf` process.
* **assist**: uses your recordings through the same local alignment (`voice/manual.py`) unless `allow_tts`; writes `export/ASSIST_REVIEW.md` listing machine-made pieces (captions, chapters, metadata, timing, split suggestions).
* **auto**: unchanged.

New scene types (`studio/visuals/assets.py`): `slides`, `drawing`, `manim`, `library`. Creator commands live in `studio/creator.py` and `studio/cli.py`.

## Human-asset map

| Asset | Where it goes | Command |
|---|---|---|
| script | `script.md` -> lesson.yaml narration | `evf script <lesson> --from script.md` |
| voice | `voice/` | `evf import voice <lesson> <files> [--take \| --scene s03 \| --line s03_L02]` |
| slides | `slides/` | `evf import slides <lesson> deck.pptx\|deck.pdf\|*.png [--scene s02] [--per-slide]` |
| tablet drawings / pen recordings | `drawings/` | `evf import drawing <lesson> <files> [--reveal whiteboard\|pen]` |
| hand-written Manim | `manim/` | `evf import manim <lesson> scene.py [--class Name]` |
| library template | lesson.yaml `type: library` | `evf manim list` |
| CapCut edit | `export/<slug>_final.mp4` | `evf capcut export\|import <lesson>` |
| camera hook / outro | `recordings/`, `human.hook` / `human.outro` | see docs/HUMAN_IN_THE_LOOP.md |
