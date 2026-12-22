# Human in the loop: OBS + CapCut with minimal editing time

edu-video-forge does the repeatable work (script → voice → visuals → render → packaging). This page is the small,
high-leverage human layer on top: about **2 minutes on camera** and a **10-minute CapCut pass** per lesson. That layer
is what makes a channel read as a real teacher (YPP guardrail 1, [YPP_SAFETY.md](YPP_SAFETY.md)) and it is also what
holds attention (faces, live interaction, pattern interrupts).

```
evf prep  ──►  recording/human_hooks.md + hooks.txt + cta.txt + webgl/*.html + obs-scene-collection.json
   │                 (hook 15-30 s · pop-ins · outro CTA)        (OBS presets below)
   ▼
OBS: record hook + outro (+ optional live WebGL / split-screen worked example)   ~2 min on camera
   ▼
evf all  ──►  export/  YPP.md · reach.md · edit/capcut/{markers.csv, markers.srt, RETENTION.md, export_presets.json}
   ▼
CapCut: 10-minute retention pass with markers.srt as a cue track  ──►  evf ypp <lesson> --signoff "..."
```

## 1. OBS presets

Import `recording/obs-scene-collection.json` (or `export/edit/obs/edu-video-forge.json`) via *Scene Collection →
Import*; pick camera, mic and display once. Existing scenes (Face + Teleprompter, Screen + Face PiP, IntelliJ /
Colab / Terminal capture, Own voice) are unchanged. New human-in-the-loop scenes:

| OBS scene | Layout | Use it for |
|---|---|---|
| **Human Hook (full-screen, 15-30 s)** | face cam full frame, hook prompts (`hooks.txt`) at the top | the opening question/promise; save as `recordings/hook.mov` |
| **PiP Webcam + Canvas** | rendered lesson clip (looping media source) in the reserved canvas + face PiP in the free corner | 5–10 s pop-ins at the pattern-interrupt marks, reacting to your own animation |
| **Live WebGL + Face PiP** | the lesson's Three.js page as a 60 fps Browser Source + face PiP | right-click → *Interact*, orbit/zoom the 3D model live while explaining |
| **Split-Screen Worked Example** | display/whiteboard left 2/3, face right 1/3 | solving a problem live (pen tablet, OneNote, IDE) |
| **Human Outro + Worksheet CTA** | face cam + CTA lower third (`cta.txt`) | the outro; save as `recordings/outro.mov` |

The PiP rectangles use the same `layout.pip_geometry` as the renderer, so the face never covers template text. Set
`human.hook` / `human.outro` in lesson.yaml once the files exist (the YPP audit checks them), or make the hook a
`type: facecam` scene with `voice: camera` so it is cut in automatically.

## 2. Human-hook teleprompter

`evf prep` drafts `recording/human_hooks.md` from the lesson (override with `hook:`):

* **Intro hook (15–30 s)**: the question → what they'll be able to do → why stay (quiz, worksheet).
* **Pop-ins (5–10 s)**: one line each at the mixer's pattern-interrupt points ("Pause here and try it yourself...").
* **Outro**: recap nudge + worksheet CTA + next lesson.

`hooks.txt` feeds the OBS hook text source; read it once, record, done.

## 3. CapCut retention pass (10 minutes)

`evf package` writes, next to the existing per-scene clips/WAVs/EDL/FCPXML:

* `edit/capcut/markers.csv`: every cue with time, kind, what to do, suggested SFX.
* `edit/capcut/markers.srt`: the same cues as captions. In CapCut: *Text → Local captions → Import* on a separate
  track, and every cue appears on the timeline at the right time. Delete that track before export.
* `edit/capcut/RETENTION.md`: the step-by-step recipe for this lesson.
* `edit/capcut/export_presets.json`: YouTube 1080p30, 1080p60 (shader/WebGL-heavy), 4K HEVC, Shorts 1080×1920.
* `edit/retention.json`: machine-readable plan + hook check.

Cue kinds:

| Cue | When | What to do |
|---|---|---|
| HOOK 0-15s | 0:00 | question + promise in the first sentence; face or the most striking visual; logo ≤ 3 s. Flagged if a long sting/title delays content past 15 s |
| CHAPTER | each chapter | 1.5 s title card + riser |
| SWITCH | each engine/layout change | 6-frame zoom punch-in + soft whoosh |
| INSERT … | stretches > 90 s with no visual change | drop a camera pop-in / WebGL / Blender / screen clip (5–10 s) |
| QUIZ 5s COUNTDOWN | quiz scenes | countdown sticker, "pause the video", ding on reveal |
| B-ROLL | Blender / B-roll scenes | let it breathe, music +3 dB |
| CTA | outro | worksheet lower third + end screen (last 20 s) |

Then `evf ypp <lesson> --signoff "10-min CapCut pass"` records the human edit (YPP evidence; `work/.../human_signoff.json`).

## 4. Keep it fast

* Everything above is generated; the only manual steps are recording ~2 minutes and one short CapCut pass.
* Re-running `evf all` is idempotent and cached per scene; the markers re-time automatically when narration changes.
* For a lesson you are happy with as rendered, skip CapCut entirely: record the hook as a `facecam` scene and the
  studio cuts it in.
