# Reach & growth playbook

How each video is packaged to reach more people without tripping the YPP inauthentic-content review. Built on the
Fun Skill Builders growth strategy (the weekly plan lives in `waqarys/HighSchoolCourses` → `GROWTH_PLAN.md`) and
the guardrails in [YPP_SAFETY.md](YPP_SAFETY.md). `evf package` writes `export/reach.md` + `reach.json` for every
lesson: title options, description, thumbnail brief and a Shorts plan.

## 1. Flagships carry the channel

* Publish **15–60 min flagship videos**: **Complete Chapter**, **Full Course**, **Olympiad / Board Sample Papers
  (solved)**. They earn watch time per upload, rank for chapter-level searches, and are what YPP reviewers open first.
* Mark them in lesson.yaml: `format: complete-chapter | full-course | sample-paper | compilation`. The audit then
  holds them to the highest bar (human hook required, 5+ chapters, worksheet, 15–60 min).
* Build flagships from finished lessons with new intro/recap narration, transitions and practice; never just
  concatenate clips.
* Cadence: 3–5 strong long videos a week, scheduled (`publish_at` / `release.schedule`), not weekend bursts.

## 2. Search-led titles

`reach.md` offers three accurate variants, keyword first, ≤ 70 characters:

* `<Topic> — <Format> | <Class> <Board>`, e.g. "Our Solar System — Complete Chapter | Class 3 ICSE/CBSE"
* `<Keyword> Explained Step by Step | <Class> <Board>`
* `<Topic>: <promise> (<Format>)`

Set `keyword:`, `grade:`, `board:` (course or lesson) and optionally `promise:`. No clickbait: the title must match
what the video teaches.

## 3. Descriptions that rank and help

First two lines = the summary with the main keyword + who it is for; then the worksheet link (`worksheet_url:` or
`worksheet:`), chapters (auto, from the plan), the full playlist (`playlist_url:` in course.yaml), subscribe link and
at most 3 hashtags.

## 4. High-CTR, distinct thumbnails

The thumbnail brief gives 3–4 words with one highlight word, a focal object (mascot, your face, or the best
3D/WebGL frame) and a layout + colour pair that **rotates across sibling lessons** so neighbouring videos never look
mass-produced. Layouts: big keyword left + visual right · giant number/answer · face/mascot reacting · before → after
split · question-mark hook. The audit warns on missing or duplicate thumbnail text.

## 5. Shorts that feed the long video

* 1–2 Shorts per long video, picked by moment quality (quiz, WebGL/Blender/shader visual, worked example), ≤ 55 s,
  end card "Full lesson ▶ linked below", the full lesson as the related video.
* **Never in a course playlist** (`playlist: none`); the audit errors if one is.
* Shorts are a discovery tool, not the watch-time engine: long flagships are.

## 6. Retention = reach

YouTube recommends what people keep watching. The studio bakes in the retention basics: a 0–15 s hook (human face
when possible), a visual change every 45–90 s (engine switches, PiP pop-ins), chapter cards, quiz countdowns,
worksheet CTA. See [HUMAN_IN_THE_LOOP.md](HUMAN_IN_THE_LOOP.md) for the 10-minute CapCut pass.

## 7. Educational artifacts

Every long video links a real worksheet/PDF (practice questions + answers). It is genuine value for students and
parents, it's evidence of original educational work for reviewers, and it gives viewers a reason to come back.

## Weekly loop

1. Pick 3–5 flagship topics from the growth plan.
2. `evf course ypp <course>` → fix errors (pacing, duplicates, mascots).
3. Record hooks/outros in one OBS session (Human Hook / Outro scenes).
4. `evf all` per lesson → CapCut pass → `evf ypp --signoff`.
5. Upload with `reach.md` (title, description, thumbnail brief), schedule, add 1–2 Shorts linking the full lesson.
