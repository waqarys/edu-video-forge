# Course studio: playlists and full courses (YouTube + Udemy)

The course studio (`edu_video_forge/studio/`) turns a course/lesson spec into polished, branded programming-education
videos: a YouTube playlist (skim) or a Udemy course (in-depth). It is a Windows-first port of the Mac pipeline
[`edu-mac-forge`](https://github.com/waqarys/edu-mac-forge) (private) and runs on the Windows laptop, macOS and Linux.
The original `edu-video-forge generate` script pipeline is untouched and keeps working as before.

```
course.yaml ─► lesson.yaml ─► prep ─► voice ─► visuals ─► render ─► review ─► package
 (modules =     (scenes +     run code,  TTS / own /  Manim, Blender     mix+duck,  checks,   MP4 · SRT · chapters ·
  playlists /    narration)   script,    camera →     (local or Mac),    xfade,     frames,   thumbnail · YouTube copy ·
  Udemy sections)             teleprompter clips      OBS captures       NVENC      gate      CapCut · EDL · FCPXML · OBS
```

## Commands

All commands: `uv run edu-video-forge <cmd>` (or `evf <cmd>`, or `python -m edu_video_forge.studio <cmd>`).

| Command | What it does |
|---|---|
| `doctor [--remote] [--blender-gpu]` | GPU/CUDA (nvidia-smi), NVENC test encode, Blender (+ Cycles GPU backends), MiKTeX/TeX, OBS, CapCut, Resolve, IntelliJ, Anaconda, JDK, Kokoro/whisper devices, fonts, keys, remote Mac |
| `brands` | Lists brand profiles in `brands/` |
| `new-course <id> --title ... [--target udemy] [--voice own] [--toc toc.md] [--brand classic]` | Scaffolds `courses/<id>/course.yaml` + lesson folders with `outline.md` |
| `write <course> <lesson-id> [--source book.pdf] [--pages 108-137] [--provider ...\|offline]` | Drafts `lesson.yaml` from the outline and a source you own. PDFs use `pypdf` (or `pdftotext`). `--pages` keeps one chapter under the 60k character cap. Default source is `source:` in `course.yaml`. `offline` builds a mixed scene scaffold (concept, code or terminal, quiz), not a stack of TODO slides |
| `plan <lesson>` | Prints the timeline (scenes, starts, beats) |
| `prep <lesson>` | Validates, **runs the lesson's code for real**, writes recording script, teleprompter, OBS collection |
| `voice <lesson> [--provider elevenlabs\|kokoro\|edge\|sapi\|say\|espeak]` | TTS / own-voice ingest / camera ingest / pickups → one clip per line |
| `visuals <lesson> [--only s05] [--force] [--blender-backend local\|remote\|auto]` | Renders scenes (parallel, cached per scene) |
| `render <lesson> [--encoder auto\|h264_nvenc\|software ...]` | Music bed + SFX + ducking, cross-fades, watermark, NVENC/x264 encode, SRT |
| `review <lesson> [--approve]` | Loudness, black frames, length, failed runs, placeholders, Udemy compliance, contact frames, **YPP audit** |
| `ypp <lesson> [--signoff NOTE] [--json]` | YPP safety audit (human presence, variety, teaching depth, audio, pacing, Shorts, packaging, mascots) → `export/YPP.md`; exit 1 on errors ([YPP_SAFETY.md](YPP_SAFETY.md)) |
| `mix <lesson>` | Visual-variety report: engine timeline, flat stretches, pattern interrupts to add ([VISUAL_ENGINES.md](VISUAL_ENGINES.md)) |
| `engines` | Manim Cairo/OpenGL, ModernGL shaders, WebGL (Playwright), Blender on this machine + hardware notes |
| `package <lesson>` | Thumbnail, YouTube title/description/tags/chapters, CapCut folder + retention markers, EDL, FCPXML, OBS collection (human-in-the-loop presets), reach pack (`reach.md`) |
| `all <lesson>` | Everything above (idempotent: re-runs only what changed) |
| `course build <course> [--export-only]` | Every specced lesson + YouTube playlist manifest + Udemy curriculum CSV/MD + quizzes CSV + code zips. If `companion.lessons` is set, `youtube_playlist.json` and `youtube_cut.md` list only that skim cut |
| `course ypp <course> [--json]` | YPP audit of every lesson + series checks (upload bursts, Shorts ratio, repeated scene structure) → `_course_export/YPP_COURSE.md` |

Common flags on lesson commands: `--quality 720p|1080p|1440p|4k`, `--codec h264|hevc`, `--brand`, `--terminal-style
auto|bash|zsh|powershell|wt|cmd`, `--voice-mode tts|own|camera`, `--no-music`, `--workers N`.

## Specs

```
courses/<course>/course.yaml          title, target (youtube|udemy), voice (tts|own|camera), brand, modules[lessons], defaults
courses/<course>/lessons/<id>/
  lesson.yaml                         scenes with narration (one line = one animation beat)
  code/                               real code that terminal/IDE/notebook scenes execute
  voice/take.wav | voice/<scene>.wav  your own narration          voice/pickups/<line>.wav  single-line re-records
  recordings/take.mkv | <scene>.mkv   OBS camera takes            captures/<scene>.mkv      OBS screen captures
  captures/<scene>.cursor.json        mouse track (scripts/cursor_logger.py) for the cursor ring
  clips/<scene>.mp4 | clips/<scene>/  Blender renders, B-roll     blender/*.blend           3D scenes to render
```

`target: youtube` = skim (4–18 min guidance). `target: udemy` = in-depth: 1080p, 48 kHz, −16 LUFS, 2–20 min
lectures, promo lesson, sections from modules, resources + quizzes exported, readiness checks (≥ 30 min, ≥ 5 lectures).
One course has one render target. A Udemy course that also publishes a shorter YouTube playlist sets
`companion: {target: youtube, lessons: [promo, 01-03-attention, ...]}`. Shorts never go in that playlist.
Config cascade: `studio.yaml` ← target profile ← course `defaults:` ← lesson `config:` ← CLI.

`defaults.pronunciation` is a word map (`BPE: "B P E"`) applied to TTS lines that have no `say:`.
`defaults.ypp.gate: strict` blocks packaging while a YPP audit still has errors.

Terminal, IDE, and notebook scenes accept `timeout:` (seconds). Without `allow_long_run: true` the cap is
10 minutes, and a command with `--epochs` or `--steps` above 200 is skipped. Put a finished long train in
`captures/<scene>.mkv` instead of inside `prep`.

### Scene types

| type | What you get |
|---|---|
| `title` | Logo pop, kinetic title, accent rule, lower third (presenter · handle from the brand profile) |
| `blender` | Any `.blend` rendered headless, a builder script (bundled `logo_sting` = 3D brand logo opener, `concept3d` = primitives + labels from `objects:` with `shot:` camera and `lighting:` presets), or a dropped-in clip; locally (EEVEE / Cycles OptiX-CUDA, CPU retry on GPU failure) or on the Mac ([REMOTE_BLENDER.md](REMOTE_BLENDER.md)) |
| `agenda` | "What we'll cover": numbered items land on their narration line |
| `concept` | Bullets, LaTeX formula card, callout, flow diagram or image |
| `dsa` | Animated array (pointers, HashMap panel), linked list, tree, graph (BFS), DP table; step DSL or `algorithm: two_sum_hashmap \| bfs \| fib_dp` |
| `code` | Syntax-highlighted typing, per-line focus ranges, scrolling window, notes |
| `terminal` | Real commands run in a sandbox copy of `code/`; true output typed out. `style: powershell \| wt \| cmd \| bash \| zsh` (default `auto` = PowerShell on Windows). `timeout:` per scene; epoch-scale commands are skipped unless `allow_long_run: true` |
| `ide` | IntelliJ-style window: project tree, editor, cursor clicks Run, Run window with real output |
| `colab` / `jupyter` | Notebook cells executed for real; Colab or Anaconda/Jupyter chrome |
| `capture` (or `ide`/`colab`/`jupyter`/`terminal` with `captures/<scene>.mkv`) | Your OBS recording, trimmed/fitted, `zoom:` keyframes or `auto_zoom`, cursor ring (applied after zoom), framed on brand |
| `broll` | Tech-news card or your footage/images with Ken Burns + headline lower third |
| `webgl` | Three.js scene (`preset: orbit \| molecule \| surface \| bars \| vectors \| custom`), captured frame-exact with Playwright; also written to `recording/webgl/<scene>.html` for the OBS "Live WebGL + Face PiP" scene ([VISUAL_ENGINES.md](VISUAL_ENGINES.md)) |
| `shader` | ModernGL GLSL fragment shader on the GPU (`preset: interference \| field \| mandelbrot \| surface` or `glsl:`) |
| any Manim scene + `renderer: opengl` | Manim CE OpenGL renderer (GPU), Cairo fallback |
| `recap`, `quiz`, `outro`, `facecam` | Checklist; 4-option quiz with countdown (exported to Udemy CSV); subscribe/next/Udemy end cards; full-frame camera |

Windows note: OBS on Windows records `.mkv` by default; `.mkv`, `.mp4`, `.mov` are all accepted.

## Voice modes: workflows on the laptop

**`tts` (series narrated from script, e.g. the DSA playlist)**
1. `uv run edu-video-forge write ...` or edit `lesson.yaml`.
2. `uv run edu-video-forge all <lesson>`: ElevenLabs clone (`ELEVENLABS_API_KEY` + `ELEVENLABS_VOICE_ID` in `.env`),
   then Kokoro (CUDA or CPU), edge-tts, Windows SAPI as fallbacks.
3. A key line in your real voice: record `voice/pickups/<line id>.wav` (ids in `recording/recording_script.md`), re-run.

**`own` (Udemy: your voice, in depth)**
1. `uv run edu-video-forge prep <lesson>` → `recording/recording_script.md`, `teleprompter.html` (SPACE play, ↑↓ speed, M mirror).
2. OBS: Scene Collection > Import `recording/obs-scene-collection.json`, scene "Own voice (audio only) + Teleprompter".
   Record one take → `voice/take.wav` (or per scene `voice/s03.wav`). Re-read fluffed lines; the aligner keeps the good read.
3. `uv run edu-video-forge all <lesson>`: denoise/de-ess/compress, faster-whisper word alignment (CUDA float16 on the
   RTX 3050 when cuDNN is installed, CPU int8 otherwise), one clip per line, visuals re-timed to your delivery.
4. `export/review.md` + `pickups.md` list low-confidence lines → record them as pickups.

**`camera` (you on screen: news, events, topic videos, promos)**
1. `prep`, import the OBS collection, pick webcam (DirectShow) + mic (WASAPI) once.
2. Record "Face + Teleprompter" → `recordings/take.mkv` (or per scene). Natural pauses are kept for lip sync.
3. Per scene `camera: pip | full | side | off`. PiP reserves a clear corner: the scene shrinks into the top-left
   (`camera.pip_scale`, default 0.75) so the face cam never covers code or text; the watermark hides during PiP.

**Mixing**: `voice:` on the course, lesson, scene or one narration line (`- {text: "...", voice: own}`).
Per line: pickup > own/camera recording > TTS.

## Editing by hand on Windows

`export/edit/`:
* `capcut/` (main path on Windows): numbered per-scene clips + per-scene voice + music + sfx + captions. CapCut >
  Import the folder; `capcut/README.txt` has the 4 steps.
* `<slug>.edl`: DaVinci Resolve (free) File > Import > Timeline; media = `capcut/`.
* `<slug>.fcpxml`: Final Cut Pro on the Mac; also imports into Resolve with captions and chapter markers.
* `obs/edu-video-forge.json`: OBS scene collection with Windows sources.

## GPU / hardware on the RTX 3050 laptop

| | Laptop (Windows, RTX 3050 4 GB) | Mac Studio | Linux / CI |
|---|---|---|---|
| Narration | ElevenLabs → Kokoro (onnxruntime-gpu CUDA, or CPU) → edge-tts → SAPI | ElevenLabs → Kokoro MLX | Kokoro CPU → espeak |
| Alignment | faster-whisper CUDA float16 (int8_float16 for large models on 4 GB) → CPU int8 | mlx-whisper | faster-whisper CPU |
| Final encode | `h264_nvenc` / `hevc_nvenc` (p5, VBR + CQ 19) → libx264/x265 | VideoToolbox | libx264 |
| Blender | EEVEE (default); Cycles OptiX → CUDA, 512 px tiles, 2K texture cap, no persistent data; or remote Mac | Cycles Metal / EEVEE | Cycles CPU |

NVENC is verified with a 1-frame test encode (ffmpeg lists it even without a GPU). Intermediate scene clips use
libx264 (quality-first, avoids NVENC session limits with parallel workers); only the final master uses NVENC.

## Brand profiles

`brands/<name>/brand.yaml` (+ `logo.png`, `watermark.png`, optional `music/`): colours, fonts, monogram, channel
identity. `practical_guide` (The_Practical_Guide, default for the studio) and `classic` (the original edu-video-forge
GitHub-dark look). Pick with `brand:` in `studio.yaml`, a course or lesson, or `--brand`. Add your own by copying a folder.

## Shared code with edu-mac-forge

Both repos are self-contained; the studio package is a port of `edu-mac-forge/src/forge`. Keep fixes in sync by file:

| module | status vs edu-mac-forge |
|---|---|
| `spec.py`, `plan.py`, `render/captions.py`, `package/course_export.py`, `audio/music.py`, `voice/stage.py` | identical |
| `layout.py` (PiP geometry), `visuals/capture.py` cursor-after-zoom (`cursor_commands`), `.env` parser in `cli.py` | same fix in both (edu-mac-forge follow-up commit) |
| `gpu.py`, `package/edl.py`, `visuals/theme.py` (brand profiles), remote backend in `visuals/blender.py` | new here |
| `util.py`, `doctor.py`, `voice/tts.py`, `voice/align.py`, `voice/ingest.py`, `render/assemble.py`, `visuals/codeexec.py`, `visuals/manim_scenes.py` (terminal styles), `package/obs.py`, `package/edit.py`, `blender_scripts/_common.py` | adapted for Windows (paths, CUDA/NVENC, cmd.exe, PowerShell look, DirectShow/WASAPI) |

## Internals

Data model: Course → Module (playlist / Udemy section) → Lesson (video / lecture) → Scene → Line (one narration
sentence = one animation beat). The plan turns per-line audio durations into a timeline; every visual is rendered to
exactly its slot (+ transition pad), so swapping TTS for your own voice simply re-times every animation.
Caching: TTS clips by provider + text; code runs by commands + files (+ OS); scenes by template/brand/data/beats/
duration/media; Blender jobs by content hash. Work files: `work/<course>/<lesson>/` (set `EVF_WORK` to move them).
