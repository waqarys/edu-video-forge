# File map — where each recording goes — Semiconductors explained: the companies, the politics and the environmental cost

Paths are relative to the lesson folder. The pipeline picks files up by **scene id**.

| # | Scene id | Type | Voice | File the pipeline reads | Used for |
|---|---|---|---|---|---|
| 1 | `open` | title | camera | `recordings/open.mkv` | audio + face-cam PiP |
| 2 | `agenda` | agenda | own | `voice/agenda.wav` | audio (narration) |
| 3 | `what-is-a-chip` | concept | own | `voice/what-is-a-chip.wav` | audio (narration) |
| 4 | `value-chain` | concept | own | `voice/value-chain.wav` | audio (narration) |
| 5 | `supply-map` | broll | own | `voice/supply-map.wav` | audio (narration) |
| 6 | `market` | broll | own | `voice/market.wav` | audio (narration) |
| 7 | `foundry-share` | broll | own | `voice/foundry-share.wav` | audio (narration) |
| 8 | `companies` | concept | own | `voice/companies.wav` | audio (narration) |
| 9 | `nvidia-vs-intel` | broll | own | `voice/nvidia-vs-intel.wav` | audio (narration) |
| 10 | `margins` | broll | own | `voice/margins.wav` | audio (narration) |
| 11 | `market-cap` | broll | own | `voice/market-cap.wav` | audio (narration) |
| 12 | `take-companies` | facecam | camera | `recordings/take-companies.mkv` | audio + full-frame picture |
| 13 | `chips-act` | broll | own | `voice/chips-act.wav` | audio (narration) |
| 14 | `export-controls` | concept | own | `voice/export-controls.wav` | audio (narration) |
| 15 | `take-politics` | facecam | camera | `recordings/take-politics.mkv` | audio + full-frame picture |
| 16 | `india-numbers` | broll | own | `voice/india-numbers.wav` | audio (narration) |
| 17 | `india-plants` | concept | own | `voice/india-plants.wav` | audio (narration) |
| 18 | `talent` | concept | own | `voice/talent.wav` | audio (narration) |
| 19 | `take-india` | facecam | camera | `recordings/take-india.mkv` | audio + full-frame picture |
| 20 | `pros` | concept | own | `voice/pros.wav` | audio (narration) |
| 21 | `cons` | concept | own | `voice/cons.wav` | audio (narration) |
| 22 | `env-direct` | concept | own | `voice/env-direct.wav` | audio (narration) |
| 23 | `env-numbers` | broll | own | `voice/env-numbers.wav` | audio (narration) |
| 24 | `env-indirect` | concept | own | `voice/env-indirect.wav` | audio (narration) |
| 25 | `efficiency` | broll | own | `voice/efficiency.wav` | audio (narration) |
| 26 | `take-environment` | facecam | camera | `recordings/take-environment.mkv` | audio + full-frame picture |
| 27 | `quiz` | quiz | own | `voice/quiz.wav` | audio (narration) |
| 28 | `recap` | recap | own | `voice/recap.wav` | audio (narration) |
| 29 | `take-close` | facecam | camera | `recordings/take-close.mkv` | audio + full-frame picture |
| 30 | `outro` | outro | own | `voice/outro.wav` | audio (narration) |

Other inputs the pipeline understands:

- `voice/take.wav` — one long read of all `own` narration lines (auto-split per line by alignment).
- `recordings/take.mkv` — one long camera take for all `camera` lines.
- `voice/pickups/<line id>.wav` — re-record one line, e.g. `voice/pickups/market_L03.wav`; wins over everything.

Accepted containers: wav, m4a, mp3, flac, aiff (audio) and mkv, mp4, mov (video; OBS on Windows records mkv by default). Per-scene files win over `take.*` for that scene. A line with no recording gets a TTS placeholder and `review` warns.

Convert an OBS audio-only recording (Windows PowerShell):

```powershell
ffmpeg -i "C:\Users\<you>\Videos\2026-12-08 21-00-00.mkv" -vn -ac 1 -ar 48000 voice\market.wav
```
