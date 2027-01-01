# YPP safety guardrails (anti-"AI slop", monetization-safe production)

edu-video-forge is a **human-in-the-loop** studio: scripts, TTS, Manim, WebGL and Blender do the heavy lifting, and you
add the parts only a real teacher can (your face, your voice, your edit pass, your worksheets). This page explains what
YouTube's policies actually say, the 7 guardrails the studio enforces, and the pre-publish checklist. The same
guardrails are used in [eduvid-pipeline](https://github.com/waqarys/eduvid-pipeline) and
[eduvid-pipeline-mac](https://github.com/waqarys/eduvid-pipeline-mac), so all three repos stay consistent.

Automated check: **`evf ypp <lesson>`** (one lesson) and **`evf course ypp <course>`** (the whole series). The audit
also runs inside **`evf review`** / **`evf all`** and writes `export/YPP.md` + `export/ypp.json`.

## What YouTube's policies say

* **Inauthentic content (formerly "repetitious content"), updated 15 July 2025.**
  [YouTube channel monetization policies](https://support.google.com/youtube/answer/1311392) and
  [TeamYouTube's July 2025 answers](https://support.google.com/youtube/thread/356734251).
  Channels must offer content that is original and not "mass-produced, generic, repetitive, or manipulative".
  "Generic or repetitive content includes content that looks like it's made with a template, or that may feel
  repetitive to viewers after watching several videos in a row from the same channel." YouTube says AI tools are
  welcome and channels that use AI remain eligible to monetize; the guidelines "apply regardless of how the
  content was made". Allowed: "Same intro and outro for your videos, but the bulk of your content is
  different", and series with recurring characters "in which each video has a distinct storyline, focus, or
  concept". Not allowed: "Similar or repetitive content with low educational value ... or minimal variation
  across videos" and "AI-generated content made with generic or unoriginal templates giving the impression of
  mass production". TeamYouTube's examples of mass-produced content include "narrated stories with only
  superficial differences between them" and "slideshows that all have the same narration".
* **It is a channel-wide monetization review, not a strike.** If reviewers find inauthentic content, the whole
  channel can be refused or removed from YPP; the videos stay up.
* **What reviewers look at.** Reviewers can't check every video, so they may focus on the channel's main theme,
  **most viewed videos, newest videos, biggest proportion of watch time**, video metadata (titles, thumbnails,
  descriptions) and the About section.
* **Kids and family quality principles.**
  [Quality principles for kids and family content](https://support.google.com/youtube/answer/10774223)
  (`https://support.google.com/youtube/?p=best_practices_kids`). They flag videos that are "hard to follow",
  for example "jumbled storylines, unclear audio, or lack of clear storyline (beginning, middle & end)", which
  YouTube notes is "often the result of mass production or autogeneration". A channel with "a strong focus on
  low-quality 'made for kids' content" may be suspended from YPP.

In short: TTS, Manim boards, shaders, WebGL, Blender and templated renderers are fine. What hurts is a pile of
near-identical videos with no visible human, published in bursts.

## The 7 guardrails (and the codes `evf ypp` reports)

| # | Guardrail | Automated signal | Codes |
|---|---|---|---|
| 1 | **Human presence** | own-voice / camera lines, `facecam` scenes, PiP camera, OBS screen captures, recorded `human.hook` / `human.outro`, CapCut sign-off (`evf ypp --signoff`) | `ypp_human` (error for flagships by default), `ypp_hook_missing`, `ypp_hook` |
| 2 | **Visual & template variety** | engines used (Manim, Manim-OpenGL, shader, WebGL, Blender, screen, camera, B-roll), longest single-engine run, same-layout runs, longest stretch without a visual change, identical scene structure across lessons | `ypp_engines`, `ypp_engine_run`, `ypp_layout_run`, `ypp_interrupt`, `ypp_template_repeat`, `ypp_series_template` |
| 3 | **Teaching depth & originality** | Study → Revise → Practice (scene `stage:` or recap/quiz), worked examples, distinct narration lines, word-3-gram overlap with sibling lessons (word-swap detector), reused quiz questions | `ypp_structure`, `ypp_worked`, `ypp_repetitive`, `ypp_near_duplicate` (error ≥ 60 %), `ypp_similar_script` (≥ 40 %), `ypp_quiz_reuse` |
| 4 | **Audio clarity & pronunciation** | TTS placeholders where your voice belongs, missing/empty audio, low-match/WER takes, TTS not listened to (`evf review --approve`), acronyms without a `say:` override | `ypp_audio_placeholder`, `ypp_audio_missing`, `ypp_audio_unclear`, `ypp_tts_unreviewed`, `ypp_pronounce` |
| 5 | **Upload pacing** | `publish_at` / course `release.schedule`: > 5 long uploads per ISO week or > 2 per day | `ypp_burst_week`, `ypp_burst_day`, `ypp_schedule` |
| 6 | **Shorts discipline** | > 2 Shorts per long video, any Short in a course playlist, 1:1 Short-per-video patterns | `ypp_shorts_count`, `ypp_short_in_playlist` (error), `ypp_shorts_ratio`, `ypp_shorts_pattern` |
| 7 | **Flagship packaging & mascots** | flagship 15–60 min (Complete Chapter / Full Course / Sample Paper), chapters (3+, 5+ for flagships), custom and distinct thumbnail text, worksheet/PDF present, summary; mascot vs spoken language (Mithu only for Hindi/Marathi; Bella the Bunny or another distinct mascot for English) | `ypp_flagship_length`, `ypp_chapters`, `ypp_thumbnail`, `ypp_thumbnail_dup`, `ypp_worksheet`, `ypp_worksheet_missing`, `ypp_mascot` (error) |

Score: 100 − 15 per error − 5 per warning. Status `fail` (errors), `warn`, `pass`.

### Gate

`studio.yaml` → `ypp.gate`:

* `warn` (default): YPP errors show up in the review as one `ypp_gate` warning; packaging continues.
* `strict`: YPP errors become review errors, so `evf package` / `evf all` stop until they are fixed (or `--force`).

All thresholds live under `ypp:` in `studio.yaml` and can be overridden per course (`defaults: {ypp: ...}`) or lesson
(`config: {ypp: ...}`).

### Lesson fields the audit reads

```yaml
format: complete-chapter          # flagship | complete-chapter | full-course | sample-paper | compilation (or flagship: true)
publish_at: 2027-01-04            # or course.yaml release.schedule: {lesson-id: date}
spoken_language: en               # en | hi | mr ... (course-level too); mascot rule
mascot: bella                     # Mithu the Parrot: hi/mr only
hook: "Why does the Sun 'rise' if it never moves?"
human: {hook: recordings/hook.mov, outro: recordings/outro.mov, edit_signoff: "Waqar, CapCut pass"}
worksheet: worksheets/solar-system.pdf   # or an https:// link
thumbnail: {text: "Why Day Turns Night", highlight: "Night"}
shorts: [{title: "Which planet is fastest? #shorts", scene: s04, playlist: none}]
scenes:
  - type: concept
    stage: study                  # study | revise | practice (default: recap=revise, quiz=practice, others=study)
    worked_example: true          # counts as a worked example
```

## How each guardrail maps to the studio

1. **Upload pacing: no bulk bursts.** Render in batches if you like (`evf course build`), but schedule releases:
   3–5 strong long videos a week, no same-day bursts. `evf course ypp` turns bursts into series errors.
2. **Visual and template variation.** A consistent intro/outro is fine; the bulk must differ. Mix engines per
   lesson (`type: webgl`, `type: shader`, `type: blender` with camera/lighting presets, `renderer: opengl`, OBS
   captures and face-cam PiP) and vary scene structure across the series. `evf mix <lesson>` prints the engine
   timeline and where to add a pattern interrupt. See [VISUAL_ENGINES.md](VISUAL_ENGINES.md).
3. **Teaching depth and originality.** Every lesson needs its own beginning, middle and end: Study → Revise →
   Practice with its own examples and quiz. No word-swap episodes: the near-duplicate detector compares each
   script with its siblings.
4. **Audio clarity and pronunciation.** Listen once end to end; fix words with a per-line `say:` override or an
   own-voice pickup (`voice/pickups/<line>.wav`); then `evf review <lesson> --approve`.
5. **Shorts discipline.** 1–2 Shorts per long video, chosen by moment quality (the reach pack suggests them),
   each linking the full lesson; never in a course playlist.
6. **Thumbnails and educational material.** Custom, distinct thumbnail (the reach pack rotates layout and colour
   across siblings), accurate title, chapters, and a real worksheet/PDF.
7. **Flagship videos get the highest bar.** Reviewers open the most-viewed, newest and highest-watch-time videos
   first. Flagships (15–60 min Complete Chapter / Full Course / Sample Paper) must have a human hook, varied
   visuals, clear audio, chapters and a worksheet; `require_human: flagship` makes a missing human an error there.

## Human-in-the-loop: the 2-minute human layer

Full workflow in [HUMAN_IN_THE_LOOP.md](HUMAN_IN_THE_LOOP.md). In short, per lesson:

1. `evf prep` writes `recording/human_hooks.md` (15–30 s hook, pop-ins, outro) and an OBS collection with
   **Human Hook**, **PiP Webcam + Canvas**, **Live WebGL + Face PiP**, **Split-Screen Worked Example** and
   **Human Outro + Worksheet CTA** scenes.
2. Record the hook and outro (about 2 minutes on camera in total), optionally drive the WebGL scene live.
3. `evf all` → open `edit/capcut/RETENTION.md`, do the 10-minute CapCut pass using `markers.srt` as a cue track.
4. `evf ypp <lesson> --signoff "10-min CapCut pass"` records the human edit.

## Pre-publish checklist

- [ ] `evf ypp <lesson>` is PASS/WARN with no errors; `export/YPP.md` read.
- [ ] Human presence: OBS hook (15–30 s) recorded, own-voice pickups or a camera segment, CapCut pass signed off.
- [ ] Visuals differ from neighbouring episodes (engine mix, layouts, 3D/WebGL where it fits); `evf mix` shows no flat stretch over 90 s.
- [ ] Study → Revise → Practice with this episode's own worked example and quiz; not a word-swap of a neighbour.
- [ ] Audio listened to end to end; no garbled or mispronounced words; `evf review --approve` done.
- [ ] Scheduled (3–5 long videos/week, no same-day bursts); `evf course ypp` has no burst errors.
- [ ] Correct mascot for the language (Mithu only for Hindi/Marathi; Bella the Bunny for English phonics).
- [ ] Custom, distinct thumbnail; accurate search-led title; chapters; worksheet/PDF linked (`export/reach.md`).
- [ ] At most 1–2 Shorts for this video, linking the full lesson, not in the course playlist.
- [ ] Flagship (15–60 min) gets the highest bar: human hook, recap, chapters, worksheet.

## Existing videos

You do not need to delete or recreate earlier playlists. Inauthentic content is reviewed channel-wide at YPP
application/review time; what matters is what dominates the channel then (most-viewed, newest, most watch time).
Make new flagships pass these guardrails, unlist only episodes with genuinely broken audio, and let the new,
richer videos define the channel.

## Production mode and human-made work (manual / assist / auto)

`evf ypp` now records the production mode and credits your own work (see [MANUAL_MODE.md](MANUAL_MODE.md)):

* `ypp_mode`: `manual` (no AI: your script, voice, slides, drawings, Manim and edit), `assist` (assembled only from your assets) or `auto` (existing pipeline).
* `ypp_human_assets`: human-made work credited: own voice, slides, tablet drawings, hand-written Manim, screen/pen recordings, camera, CapCut edit, edit sign-off.
* `ypp_no_human_assets` (warning): manual/assist mode but none of your assets were found yet.
* `ypp_voice_missing` (error): narration lines with no recording in manual/assist mode (silent placeholder; TTS is never substituted).
* `ypp_assist_review`: assist mode, check `export/ASSIST_REVIEW.md` and approve every machine-made piece.
* `ypp_manual_tts` (warning): manual mode ran with the `allow_tts` opt-in; listen to every line.

`export/provenance.json` stores the same information for each video. Manual mode is the strongest signal of original, human-made teaching: your voice, your slides, your handwriting and your edit.
