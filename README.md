# New: manual, assist and auto modes + subject Manim library

YouTube does not promote mass-produced, template-looking videos, so this repo now lets **you** do the creative
work and uses `evf` only to assemble, time, caption, check and package it. Pick a mode per lesson or course
(`mode:` in `lesson.yaml`, `course.yaml` or `studio.yaml`) or per run (`--mode manual|assist|auto`).

| Mode | What happens | AI / network |
|---|---|---|
| `manual` | You write the script, record your voice, bring slides, tablet drawings / pen recordings, hand-written Manim scenes and your CapCut edit. `evf` assembles, times, captions, checks, packages. | No LLM, no TTS (unless you pass `--allow-tts` or set `allow_tts: true`), no network: outbound connections are blocked while it runs. |
| `assist` | Same inputs. The studio assembles the video **only from your assets**, aligns your recordings locally, times scenes from your narration and writes captions, chapters and metadata from **your** script. Every machine-made piece is listed in `export/ASSIST_REVIEW.md`. | Local only. Never invents teaching content and never replaces a missing recording with TTS (unless `allow_tts`). |
| `auto` | The existing pipeline, unchanged. | As before. |

Details: [docs/MANUAL_MODE.md](docs/MANUAL_MODE.md) · [docs/MANIM_LIBRARY.md](docs/MANIM_LIBRARY.md) ·
architecture and where your assets plug in: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Windows setup with uv

```powershell
git clone https://github.com/waqarys/edu-video-forge.git
cd edu-video-forge
winget install --id Gyan.FFmpeg -e            # ffmpeg + ffprobe
winget install --id astral-sh.uv -e           # uv (skip if installed)
winget install --id TheDocumentFoundation.LibreOffice -e   # optional: PPTX/ODP slides -> PDF
.\run.bat setup                              # uv sync (+ optional extras)
.\run.bat doctor                             # checks ffmpeg, LibreOffice/pdftoppm, Devanagari font, Blender, Manim
```

macOS / Linux: `./run.sh setup` and `./run.sh doctor`. Linux system packages: `sudo apt install ffmpeg poppler-utils libreoffice fonts-noto-core` (poppler gives `pdftoppm` for PDF slides; `fonts-noto-core` gives Noto Sans Devanagari). macOS: `brew install ffmpeg poppler` and install [Noto Sans Devanagari](https://fonts.google.com/noto/specimen/Noto+Sans+Devanagari). Windows already ships Nirmala UI, which shapes Devanagari correctly; Noto Sans Devanagari is recommended for the same look on every machine.

The project venvs are created by `uv` and have no pip; if you ever need an extra package use `uv pip install <pkg>`.

## Quick start for the three modes

```powershell
# manual: no AI at all
.\run.bat new-lesson courses\my-maths fractions-01 --title "Fractions" --subject maths --mode manual
#   ... write script.md, record voice, import slides/drawings/Manim (walkthrough below) ...
.\run.bat manual courses\my-maths\lessons\fractions-01

# assist: assembled only from your assets, with a review list of machine-made pieces
uv run evf assist courses\my-marathi\lessons\kana-matra

# auto: the existing pipeline
uv run evf all courses\class3-science\lessons\solar-system

# demo lessons (placeholder assets, clearly labelled)
uv run python courses\manual-demos\make_placeholders.py      # only if the placeholder voice files are missing
.\run.bat manual courses\manual-demos\lessons\maths-carrying-manual
.\run.bat assist courses\manual-demos\lessons\marathi-kana-matra-assist
```

## Manual mode: your creativity, your video

1. **Script.** `uv run evf new-lesson courses\my-maths fractions-01 --title "Fractions" --subject maths` creates the lesson with `script.md`. Edit `script.md` (one `## <scene id> | <type> | <title>` block per scene, one narration line per line) and apply it: `uv run evf script <lesson> --from <lesson>\script.md`. Your words are never rewritten.
2. **Record your voice.** `uv run evf script <lesson>` writes `recording\narration_sheet.md` (every line with its id) and `recording\teleprompter_manual.html`. Record in OBS or any recorder and save **one** of: `voice\take.wav` (one read of the whole script, pause about 1 s between lines), `voice\s03.wav` (one file per scene) or `voice\lines\s03_L02.wav` (one file per line). Or `uv run evf import voice <lesson> my_take.wav --take`. Lines are split at your pauses; `voice\alignment.json` can pin exact cuts. A line with no recording stays silent and is flagged, never replaced by TTS.
3. **Slides.** Export PowerPoint, Keynote or Google Slides to PDF (or PNG), or pass the PPTX directly if LibreOffice is installed: `uv run evf import slides <lesson> deck.pdf --scene s02`. Slides share the scene time by narration line, or use `--per-slide` for one scene per slide.
4. **Tablet drawings.** Any pen tablet works (XP-Pen, Wacom, Huion) and it is optional. Export PNG/SVG from Krita, Excalidraw, OneNote or the tablet's own app, or record the pen screen in OBS: `uv run evf import drawing <lesson> notes.png --reveal whiteboard` (or `pen`, or an OBS recording `.mp4`/`.mkv`).
5. **Manim.** Write or adapt a scene: `uv run evf import manim <lesson> my_scene.py --class MyScene`, or use a library template with `type: library`. Check one scene quickly: `uv run evf preview <lesson> s03`.
6. **Build.** `uv run evf manual <lesson>` (offline, no TTS).
7. **CapCut.** `uv run evf capcut export <lesson>` writes per-scene clips, voice tracks, `markers.srt` and `RETENTION.md`. Edit in CapCut, export, then `uv run evf capcut import <lesson> final.mp4`: your export becomes `export/<slug>_final.mp4` and the edit is recorded as your human edit pass.
8. **YPP check and publish.** `uv run evf ypp <lesson>` shows the production mode and credits your own voice, slides, tablet drawings, hand-written Manim and CapCut edit. Then `uv run evf review <lesson> --approve`.

### Graphics tablet tips

* Record the drawing app full-screen in OBS (Display or Window Capture, 1920x1080, 30 or 60 fps) and import the recording: it plays as you drew it.
* Or export the finished drawing as PNG (Krita: File > Export; Excalidraw: export PNG/SVG; OneNote: export PDF, then PNG) and use `--reveal whiteboard` so it is uncovered left to right like a whiteboard.
* Keep handwriting large and high contrast; a light paper background matches the `notebook` theme.
* Pen pressure is handled by the drawing app, not by `evf`, so any tablet that works with your drawing app works here.

## Subject Manim library

`edu_video_forge/manim_lib/` has 73 parameterised templates for Manim Community 0.22 (Cairo and OpenGL). Use them in a lesson:

```yaml
- id: s03
  type: library
  template: maths.fractions_pie
  params: {title: "Fractions of a pizza", numerator: 3, denominator: 8}
  theme: notebook          # optional: slate, chalkboard, notebook, sunshine, ocean, berry (default auto-rotates per lesson)
  narration: ["Three of the eight slices are shaded."]
```

or standalone with plain Manim: `uv run manim -qh examples/manim/maths/maths_examples.py FractionsPie`.

```powershell
uv run evf manim list                 # all templates and their parameters
uv run evf manim list --subject devanagari
uv run evf manim preview maths.pythagoras --params "{\"a\": 3, \"b\": 4}"
.\run.bat gallery                     # preview PNG of every template + index.html in work\manim-gallery
```

Subjects: shared cards (title, recap, quiz, handwriting, pointer), maths (17), science (8), physics (10), chemistry (7), biology (6), English (7), Hindi/Marathi Devanagari (6), history/geography/economics/computer science (7). Full list in [docs/MANIM_LIBRARY.md](docs/MANIM_LIBRARY.md).

## Run files

`run.bat` (Windows cmd, calls `run.ps1`), `run.ps1` (PowerShell) and `run.sh` (macOS/Linux) share the same subcommands: `setup`, `doctor`, `new-lesson`, `render <lesson>`, `manual <lesson>`, `assist <lesson>`, `gallery`, `ypp <lesson>`, `capcut <lesson>`, `demo`, `test`.

---

# EduVideoForge

**Complete, cross-platform pipeline to generate professional educational videos from scripts.**

Supports:
- Audio from script (TTS with precise timestamps)
- Chalkboard writing effects (ideal for students)
- Professional scenes for experienced engineers (5–20+ years)
- Generating code videos (typing, highlighting, progressive reveal)
- Explaining concepts using WebGL / Three.js
- Mathematical animations, effects, and diagrams (powered by Manim)
- Courses for school students and advanced professionals (system design, transformers, architecture, **design patterns**)
- Optional background music and embedded chapter markers

**Platforms**: Works on Windows laptop and Mac Studio (and Linux). Python + Manim Community + FFmpeg + edge-tts.

**New:** a **course studio** for whole YouTube playlists and Udemy courses (voice modes, real code runs, Blender,
OBS, NVENC, CapCut/Resolve export), see [Course studio](#course-studio-playlists-and-full-courses-new).

**Integrations**:
- CLI designed for easy triggering by Grok Bot, Claude, OpenClaw, or any agent
- Standard MP4 output (with chapters and SRT) ready for OBS Studio, CapCut, or Final Cut Pro
- Easy GIF export of short loops via FFmpeg post-processing

## New in 0.4: GPU visual engines, YPP safety guardrails, human-in-the-loop

* **Visual engines** ([docs/VISUAL_ENGINES.md](docs/VISUAL_ENGINES.md)): Manim Community (Cairo + **OpenGL renderer**,
  automatic Cairo fallback), **ModernGL GLSL shaders** (`type: shader`: wave interference, electric fields, fractal
  zooms, f(x, y) maps), **Three.js / WebGL** (`type: webgl`: orbits, molecules, surfaces, 3D bars, vector fields or
  your own module, captured frame-exact with Playwright **or driven live in OBS**), **Blender** camera/lighting
  presets + a `concept3d` builder (GPU → CPU retry). `evf engines` shows what runs on this machine; `evf mix`
  shows each lesson's engine timeline and where to add pattern interrupts.
* **YPP safety guardrails** ([docs/YPP_SAFETY.md](docs/YPP_SAFETY.md)): an automated audit against YouTube's July
  2025 inauthentic-content policy and the Kids & Family quality principles: human presence, visual/template
  variety, Study → Revise → Practice, near-duplicate scripts, audio/pronunciation, upload pacing, Shorts rules,
  flagship packaging and the mascot rule (Mithu only for Hindi/Marathi). `evf ypp <lesson>`, `evf course ypp
  <course>`, and built into `evf review` / `evf all` (`ypp.gate: strict` blocks packaging).
* **Human in the loop** ([docs/HUMAN_IN_THE_LOOP.md](docs/HUMAN_IN_THE_LOOP.md)): OBS presets (Human Hook, PiP Webcam
  + Canvas, Live WebGL + Face PiP, Split-Screen Worked Example, Human Outro + Worksheet CTA), a generated hook
  teleprompter, and CapCut retention markers (`markers.srt` cue track, `RETENTION.md` 10-minute recipe, export presets).
* **Reach pack** ([docs/REACH_PLAYBOOK.md](docs/REACH_PLAYBOOK.md)): search-led titles, description, rotating
  thumbnail briefs and a 1–2 Shorts plan per video (never in course playlists).

```powershell
uv sync --extra webgl; uv run playwright install chromium     # optional: WebGL capture
uv run evf engines                                             # Manim/OpenGL/shader/WebGL/Blender status
uv run evf mix courses\class3-science\lessons\solar-system      # engine timeline + pattern interrupts
uv run evf ypp courses\class3-science\lessons\solar-system      # YPP audit -> export\YPP.md
uv run evf course ypp courses\class3-science                    # series: pacing, duplicates, Shorts, mascots
uv run evf all courses\class3-science\lessons\solar-system      # + YPP.md, reach.md, OBS presets, CapCut markers
```

## Course studio: playlists and full courses (new)

Build a whole **YouTube playlist or Udemy course** on the Windows laptop: course → module (playlist / Udemy section)
→ lesson (video / lecture) → scenes, with three voice modes (script TTS with your ElevenLabs clone, your own
recorded voice, or you on camera via OBS), real code runs (IntelliJ / Colab / Anaconda-Jupyter / PowerShell /
Windows Terminal / bash), DSA animations, 3D Blender clips (on the laptop GPU or offloaded to the Mac Studio), OBS
screen captures with zoom + cursor highlight, and an edit package for CapCut / DaVinci Resolve. Same course format
as the Mac pipeline `edu-mac-forge`; The_Practical_Guide branding included as a selectable brand profile.

Full reference: **[docs/COURSE_STUDIO.md](docs/COURSE_STUDIO.md)** · Remote Blender on the Mac:
**[docs/REMOTE_BLENDER.md](docs/REMOTE_BLENDER.md)**

### Windows quick start (RTX laptop)

```powershell
git clone https://github.com/waqarys/edu-video-forge.git
cd edu-video-forge
git checkout courses-playlists-windows          # until merged into main
powershell -ExecutionPolicy Bypass -File scripts\windows_setup.ps1 -WhisperCuda   # add -KokoroCuda to run Kokoro on the GPU too
notepad .env                                    # ELEVENLABS_API_KEY=..., ELEVENLABS_VOICE_ID=...
uv run edu-video-forge doctor                   # GPU/CUDA, NVENC, Blender, MiKTeX, OBS, fonts, keys
uv run edu-video-forge all courses\dsa-java\lessons\two-sum
explorer work\dsa-java\two-sum\export          # MP4, SRT, thumbnail, youtube.md, edit\ (CapCut, EDL, FCPXML, OBS)
```

`windows_setup.ps1` installs ffmpeg, Blender, OBS, Temurin JDK 21, Git, uv (+ Python 3.12), Geist/Inter fonts and
the Kokoro model via winget (Chocolatey fallback), detects MiKTeX and the NVIDIA driver, runs `uv sync` and `doctor`.
Manual equivalent: `winget install --id <id> -e` for `Gyan.FFmpeg`, `BlenderFoundation.Blender`,
`OBSProject.OBSStudio`, `EclipseAdoptium.Temurin.21.JDK`, `astral-sh.uv`; then `uv sync --extra studio --extra asr`
and `scripts\fetch_models.ps1`.

### A course in four commands

```powershell
uv run edu-video-forge new-course llm-book --title "Build an LLM from Scratch" --target udemy --voice own --toc toc.md
uv run edu-video-forge write courses\llm-book 01-01-tokenization --source D:\notes\ch01   # LLM-drafts lesson.yaml
uv run edu-video-forge all courses\llm-book\lessons\01-01-tokenization                    # one lecture end to end
uv run edu-video-forge course build courses\llm-book                                        # all lectures + Udemy curriculum CSV, quizzes, code zips
```

Per voice mode: **tts** = just `all`; **own** = `prep` → record `voice\take.wav` in OBS with the teleprompter →
`all`; **camera** = `prep` → import the OBS collection → record `recordings\take.mkv` → `all` (PiP / full / side per
scene). Details in [docs/COURSE_STUDIO.md](docs/COURSE_STUDIO.md#voice-modes-workflows-on-the-laptop).

## Scene Types

### For Students
- `chalkboard` — Hand-writing style on dark board

### For Experienced Professionals (industry standard)
- `slides` — Clean dark-mode slides with title + bullets (GitHub-style)
- `diagram` / `architecture` — Boxes, arrows, system flows (content-aware labels)
- `sequence` — Animated sequence diagrams (content-aware actors)
- `class-diagram` / `uml` — UML class diagrams with inheritance & composition (ideal for Design Patterns)
- `metrics` / `chart` — Animated bar charts / metrics growth
- `mermaid` — Mermaid syntax support (saves .mmd + animated fallback)
- `terminal` — Animated CLI / terminal sessions
- `diff` — Side-by-side before/after code comparison
- `whiteboard` — Clean professional whiteboard (lighter than chalkboard)
- `code` — Syntax-highlighted code with progressive reveal
- `webgl` — Three.js / WebGL interactive-style visualizations (the course studio has the full WebGL engine:
  frame-exact capture + live OBS Browser Source, see [docs/VISUAL_ENGINES.md](docs/VISUAL_ENGINES.md))
- `manim` — Full custom Manim scenes

These match what senior engineers and tech companies use in internal talks, conference talks, architecture reviews, and advanced courses.

## Quick Start

### Prerequisites
- Python 3.10+
- FFmpeg in PATH (`brew install ffmpeg` / `choco install ffmpeg` / `apt install ffmpeg`)
- For best math rendering: a LaTeX distribution (soft requirement, see [Math / LaTeX](#math--latex))
- Optional: mermaid-cli (`npm install -g @mermaid-js/mermaid-cli`) for full Mermaid rendering

```bash
git clone https://github.com/waqarys/edu-video-forge.git
cd edu-video-forge
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
```

### Generate videos

**High-school style:**
```bash
python -m edu_video_forge generate examples/quadratic_formula.md --output quadratic.mp4 --theme chalkboard
```

**Professional / system design:**
```bash
python -m edu_video_forge generate examples/professional_system_design.md --output system_design.mp4
```

**Design Patterns (Strategy):**
```bash
python -m edu_video_forge generate examples/design_patterns_strategy.md --output strategy.mp4
```

**With background music and chapters (default):**
```bash
python -m edu_video_forge generate examples/design_patterns_strategy.md \
  --output strategy.mp4 \
  --bg-music /path/to/calm-music.mp3
```

**Advanced (sequence + metrics + mermaid):**
```bash
python -m edu_video_forge generate examples/advanced_professional.md --output advanced.mp4
```

**Advanced AI series:**
```bash
python -m edu_video_forge generate examples/transformer_attention.md --output attention.mp4
```

### GIF export (short loops)
After generating an MP4, create a GIF with:
```bash
ffmpeg -i advanced.mp4 -vf "fps=10,scale=640:-1:flags=lanczos" -c:v gif advanced.gif
```

## Script Format

Markdown with clear scene markers (also supports JSON):

```markdown
## Scene: sequence
**Narration:** Request sequence through the system.
**Content:**
Client -> Gateway -> Service

## Scene: class-diagram
**Narration:** UML for the Strategy pattern.
**Content:**
Context uses Strategy interface

## Scene: metrics
**Narration:** Quarterly growth.
**Content:**
Q1 Q2 Q3 Q4
```

## Math / LaTeX

Manim draws formulas with LaTeX, so a TeX distribution is a **soft requirement**: everything renders
without it, but math then falls back to plain text.

- **Windows:** [MiKTeX](https://miktex.org/) (enable "install missing packages on the fly")
- **macOS:** [MacTeX](https://tug.org/mactex/) (or BasicTeX + `sudo tlmgr install standalone preview doublestroke`)
- **Linux:** TeX Live, e.g. `sudo apt install texlive-latex-base texlive-latex-extra texlive-fonts-recommended dvisvgm`

`latex` and `dvisvgm` must be on PATH (check with `latex --version` and `dvisvgm --version`).

How chalkboard content is read (one board row per line):

| Content line | Rendered as |
|---|---|
| `$$x = \frac{-b \pm \sqrt{b^2-4ac}}{2a}$$` or `\[ ... \]` | `MathTex` (dollar signs stripped) |
| `Roots are $x_1$ and $x_2$.` (inline `$...$` / `\( ... \)`) | `Tex`: text with inline math |
| `\frac{1}{2}` (backslash commands, no dollars; legacy) | `MathTex` |
| anything else | `Text` |

Write `\$` for a literal dollar sign. If LaTeX is missing or a formula fails to compile, that line is
drawn as plain text without the `$` delimiters and a warning is printed. Parsing lives in
`edu_video_forge/latex.py` (tests: `python -m unittest discover tests`).

## Architecture

1. Parse script into ordered scenes
2. Generate TTS audio + word/sentence timestamps per scene (edge-tts)
3. Render visual clips according to scene type (with retry on Manim failure)
4. Compose final video with FFmpeg (sync to narration)
5. Optionally mix low-volume background music
6. Embed chapter markers from scene narration
7. Export MP4 + SRT subtitles

## Using with Agents (OpenClaw / Grok / Claude)

```bash
python -m edu_video_forge generate --script course/lesson01.md --output out/lesson01.mp4 --quality high
```

Or Python API:

```python
from edu_video_forge import generate_video
generate_video("script.md", "output.mp4", bg_music="music.mp3")
```

## Optional: Higher-quality Voiceover

For tighter word-level animation sync and better voices, you can install the official Manim Voiceover plugin and use it in custom `manim` scenes:

```bash
pip install manim-voiceover[gtts]          # free gTTS
# or
pip install manim-voiceover[gemini]        # recommended (needs Google credentials)
```

See https://voiceover.manim.community for examples using `VoiceoverScene`.

## Roadmap / Remaining Gaps

- Deeper automatic integration of manim-voiceover into all scene types (currently best used for custom manim scenes)
- More advanced content-driven diagram parsing (PlantUML/Mermaid full render)
- Voice cloning options

## Project Structure

- `edu_video_forge/` – core package (parser, renderers, pipeline, CLI)
- `examples/` – ready-to-run scripts (students + professionals + design patterns)
- `requirements.txt` + `pyproject.toml`

## License
MIT

Built to help educators and course creators produce high-quality animated videos entirely from a laptop — from high-school math to senior engineering content (including Design Patterns).
