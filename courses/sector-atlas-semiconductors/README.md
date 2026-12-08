# Sector Atlas Practical Guides: Semiconductors & Compute

YouTube playlist for **The_Practical_Guide** (brand `practical_guide`, target `youtube`, voice `own`: Waqar's own recorded
voice from OBS Studio, no TTS and no cloned voice; on-camera "My take" segments and the cold open are `camera`).
Recording → build → CapCut workflow: [RECORDING_WORKFLOW.md](RECORDING_WORKFLOW.md). Data comes from the Sector Atlas semiconductors sector (10 companies, SEC filings and market
snapshot) plus the cited public sources in each lesson's `outline.md`.

| Module | Lessons | Status |
|---|---|---|
| 1 Foundations | 01-01 overview · 01-02 value chain | 01-01 **scripted** (`lesson.yaml`, `script.md`, charts, `recording_pack/`); 01-02 outline |
| 2 Companies | 02-01 designers · 02-02 foundries · 02-03 equipment | outlines |
| 3 Politics | 03-01 CHIPS Act and industrial policy · 03-02 export controls | outlines |
| 4 India | 04-01 India Semiconductor Mission · 04-02 Tata / Micron / CG Semi / Kaynes | outlines |
| 5 People | 05-01 talent gap | outline |
| 6 Environment | 06-01 water and energy · 06-02 PFAS, gases, waste · 06-03 efficiency and recycling | outlines |
| 7 Investing lens | 07-01 reading chip financials with Atlas · 07-02 series wrap | outlines |

```
uv run evf plan   courses/sector-atlas-semiconductors/lessons/01-01-semiconductors-overview
uv run evf prep   courses/sector-atlas-semiconductors/lessons/01-01-semiconductors-overview
uv run evf all    courses/sector-atlas-semiconductors/lessons/01-01-semiconductors-overview   # voice → visuals → render → review → package
uv run evf course build courses/sector-atlas-semiconductors --export-only                    # playlist manifest
```

Edit `lesson.yaml` (what the studio parses); regenerate the readable copy with
`uv run python scripts/lesson_to_script_md.py <lesson dir>`. Refresh chart stills after an Atlas update with
`assets/extract_atlas_data.py` then `assets/make_charts.py` (see the lesson folder).

## Voice and camera
* Narration: Waqar's own voice, recorded per scene as `voice/<scene id>.wav` (or one `voice/take.wav`).
* On camera: cold open `open` (face cam PiP on the title card) and five "My take" scenes: `take-companies` (after the profit
  scenes), `take-politics` (after export controls), `take-india` (after India and talent), `take-environment` (after
  efficiency), `take-close` (after the recap, before the outro). Files: `recordings/<scene id>.mkv`.
* Recording pack: `lessons/01-01-semiconductors-overview/recording_pack/` (teleprompter, shot list, file map, tips, OBS
  collections). Regenerate: `uv run python scripts/recording_pack.py <lesson dir>`.
* Missing recordings fall back to a TTS placeholder and `review` warns; check `review.md` before publishing.
