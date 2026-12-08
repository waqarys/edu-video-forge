# Sector Atlas Practical Guides: Semiconductors & Compute

YouTube playlist for **The_Practical_Guide** (brand `practical_guide`, target `youtube`, voice `tts` with the ElevenLabs
clone first in the chain). Data comes from the Sector Atlas semiconductors sector (10 companies, SEC filings and market
snapshot) plus the cited public sources in each lesson's `outline.md`.

| Module | Lessons | Status |
|---|---|---|
| 1 Foundations | 01-01 overview · 01-02 value chain | 01-01 **scripted** (`lesson.yaml`, `script.md`, charts); 01-02 outline |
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
