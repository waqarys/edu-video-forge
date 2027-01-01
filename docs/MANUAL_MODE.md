# Manual and assist modes

## Choosing a mode

```yaml
# lesson.yaml or course.yaml
mode: manual        # manual | assist | auto
# allow_tts: true   # manual/assist: only if you explicitly want TTS for lines you did not record
```

Or per run: `uv run evf all <lesson> --mode manual`, or simply `uv run evf manual <lesson>` / `uv run evf assist <lesson>`.

## manual

* No LLM calls, no TTS, no network. Missing recordings become silence and are reported (`ypp_voice_missing`), so a draft cannot be published with a synthetic voice by accident.
* `evf` assembles, times scenes to your narration, writes captions and chapters from your script, runs checks and packages.

### Voice alignment without AI

| Files | Behaviour |
|---|---|
| `voice/lines/<line id>.wav` | one file per line, exact |
| `voice/pickups/<line id>.wav` | re-recorded line, wins over everything |
| `voice/<scene id>.wav` | split into the scene's lines at your pauses |
| `voice/take.wav` | one read of the whole script, split at pauses |
| `voice/alignment.json` | pin cuts: `{"s03_L01": [start, end]}` (seconds) |

Supported audio: wav, m4a, mp3, flac, aac, ogg, and the audio track of mp4/mov/mkv.

## assist

Same inputs as manual. The studio may align your recordings, time scenes from your narration, and write captions, chapters and YouTube metadata **from your script**. It never writes teaching content. `export/ASSIST_REVIEW.md` lists every machine-made piece so you can approve it, plus scene-split suggestions that are never applied automatically.

## Commands

```
evf new-lesson <course> <lesson-id> --title "..." [--mode manual|assist|auto] [--subject maths|science|physics|chemistry|biology|english|hindi|marathi|history|geography|economics|computer] [--language en|hi|mr]
evf script <lesson> [--from script.md] [--export]
evf import slides <lesson> <files...> [--scene s02] [--per-slide] [--title ...]
evf import voice <lesson> <files...> [--take | --scene s03 | --line s03_L02]
evf import drawing <lesson> <files...> [--scene s04] [--reveal none|whiteboard|pen]
evf import manim <lesson> scene.py [--class Name] [--scene s03] [--renderer cairo|opengl]
evf preview <lesson> <scene id>
evf manual <lesson> [--allow-tts]
evf assist <lesson>
evf capcut export <lesson>
evf capcut import <lesson> final.mp4 [--signoff "note"]
evf ypp <lesson> [--signoff "note"]
```

## Slides

PPTX/ODP need LibreOffice (`soffice`). PDF needs `pdftoppm` (poppler) or LibreOffice. PNG/JPG/SVG are used directly. Keynote: export to PDF first (File > Export To > PDF). Google Slides: File > Download > PDF or PNG.

## Tablet drawings

PNG/JPG/SVG stills, or OBS screen/pen recordings (mp4/mkv/mov). `reveal: whiteboard` uncovers the still left to right; `reveal: pen` adds a moving pen dot. Any tablet works; a tablet is optional.

## Hand-written Manim / Python scenes

Any Manim Community Scene class. The rendered clip is fitted to the narration length (last frame held, or trimmed). `params:` in the scene is passed to your file in the `EVF_SCENE_PARAMS` JSON file if you want to read it.

## Demo lessons

* `courses/manual-demos/lessons/maths-carrying-manual` (manual): imported slides, a hand-written Manim scene, a tablet drawing with whiteboard reveal, library cards.
* `courses/manual-demos/lessons/marathi-kana-matra-assist` (assist): Devanagari templates, tablet drawing, karaoke reading.

All media are PLACEHOLDER assets (espeak-ng stand-in voice, labelled slides and drawings). Regenerate with `uv run python courses/manual-demos/make_placeholders.py` (needs espeak-ng). Replace them with your own work.

## YPP credit

`export/YPP.md` and `export/provenance.json` record the production mode and the human-made work found: own voice, slides, tablet drawings, hand-written Manim, screen/pen recordings, camera, CapCut edit and edit sign-off.
