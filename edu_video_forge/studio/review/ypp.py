"""YPP safety audit: measurable anti-"AI slop" signals checked before export/upload.

Grounded in YouTube's channel monetization policies (inauthentic content, formerly "repetitious content", updated
15 July 2025: https://support.google.com/youtube/answer/1311392), TeamYouTube's July 2025 answers
(https://support.google.com/youtube/thread/356734251: AI tools are fine; mass-produced, templated content with
minimal variation is not, channel-wide) and the Kids & Family quality principles
(https://support.google.com/youtube/?p=best_practices_kids). Policy summary + checklist: docs/YPP_SAFETY.md.

Seven guardrails, one check group each (codes start with `ypp_`):
  1. human     human presence: own voice / camera / OBS hook / screen capture / CapCut sign-off
  2. visual    engine + layout variety in the lesson and across the series (no single-template look)
  3. teach     Study -> Revise -> Practice, worked examples, distinct quizzes, no near-duplicate scripts
  4. audio     no placeholders, TTS listened to and approved, pronunciation overrides for acronyms
  5. pacing    no bulk bursts (<= 5 long uploads / ISO week, <= 2 a day by default)
  6. shorts    <= 2 Shorts per flagship, never in a course playlist, not 1:1 Short spam
  7. package   flagship 15-60 min, >= 3 chapters (5 for flagships), custom distinct thumbnail, worksheet/PDF,
               mascot rule (Mithu only for Hindi/Marathi; a distinct mascot such as Bella the Bunny for English)

Levels: error (blocks `package` when `ypp.gate: strict`), warn, info. `evf ypp <lesson>` / `evf course ypp <course>`.
"""
from __future__ import annotations

import datetime as _dt
import json
import re
from pathlib import Path

from ..util import read_json, write_json

DEFAULTS = {
    "enabled": True,
    "gate": "warn",                 # warn | strict (strict: YPP errors block `evf package`)
    "max_uploads_per_week": 5,
    "max_uploads_per_day": 2,
    "max_shorts_per_flagship": 2,
    "flagship_minutes": [15, 60],
    "flagship_formats": ["flagship", "complete-chapter", "full-course", "sample-paper", "compilation"],
    "min_chapters": 3,
    "min_chapters_flagship": 5,
    "min_engines": 2,
    "max_same_engine_run": 4,
    "interrupt_max_s": 90,
    "near_duplicate": 0.6,          # word 3-gram Jaccard vs a sibling lesson: error at/above this
    "similar_script": 0.4,          # warn at/above this
    "require_human": "flagship",    # always | flagship | never   (error level when required, else warn)
    "mascots": {"mithu": ["hi", "mr"], "bella": ["en"], "bella the bunny": ["en"]},
}
STAGE_OF = {"recap": "revise", "quiz": "practice", "title": None, "agenda": None, "outro": None}
WORKED = {"dsa", "code", "ide", "terminal", "colab", "jupyter", "capture"}
ICON = {"error": "✗", "warn": "!", "info": "·"}


def conf(cfg: dict | None) -> dict:
    return {**DEFAULTS, **((cfg or {}).get("ypp") or {})}


def is_flagship(lesson, c: dict) -> bool:
    fmt = str(lesson.meta.get("format", "")).lower()
    return bool(lesson.meta.get("flagship")) or fmt in c["flagship_formats"]


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9\u0900-\u097f]+", text.lower())


def shingles(text: str, n: int = 3) -> set:
    w = _words(text)
    return {tuple(w[i:i + n]) for i in range(max(0, len(w) - n + 1))}


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def narration(lesson) -> str:
    return " ".join(l.text for l in lesson.lines)


def fingerprint(lesson) -> tuple:
    return tuple(s.type for s in lesson.scenes)


def _date(v) -> _dt.date | None:
    if isinstance(v, _dt.datetime):
        return v.date()
    if isinstance(v, _dt.date):
        return v
    try:
        return _dt.date.fromisoformat(str(v)[:10])
    except (TypeError, ValueError):
        return None


def publish_date(lesson) -> _dt.date | None:
    d = _date(lesson.meta.get("publish_at"))
    if d is None and lesson.course:
        sched = (lesson.course.meta.get("release") or {}).get("schedule") or {}
        d = _date(sched.get(lesson.id))
    return d


# ------------------------------------------------------------------------------------------------ checks
def check_human(lesson, c, signals, add, work: Path | None, flagship: bool):
    h = lesson.meta.get("human") or {}
    voice = [l for l in lesson.lines if l.voice in ("own", "camera")]
    cams = [s for s in lesson.scenes if s.type == "facecam" or s.camera != "off"]
    screens = [s for s in lesson.scenes if s.type in ("capture", "ide", "colab", "jupyter")]
    hook = h.get("hook") and (lesson.dir / h["hook"]).exists()
    outro = h.get("outro") and (lesson.dir / h["outro"]).exists()
    signoff = bool(h.get("edit_signoff")) or bool(work and (work / "human_signoff.json").exists())
    signals["human"] = {"own_or_camera_lines": len(voice), "camera_scenes": len(cams), "screen_scenes": len(screens),
                        "obs_hook": bool(hook), "obs_outro": bool(outro), "edit_signoff": signoff}
    present = bool(voice or cams or hook or outro or signoff or screens)
    need = c["require_human"] == "always" or (c["require_human"] == "flagship" and flagship)
    if not present:
        add("error" if need else "warn", "ypp_human",
            "no human presence (own voice, camera, OBS hook/outro, screen capture or CapCut sign-off). Record the "
            "15-30 s hook in OBS ('Human Hook' scene) and set human.hook, or `evf ypp <lesson> --signoff` after your edit pass")
    if h.get("hook") and not hook:
        add("warn", "ypp_hook_missing", f"human.hook {h['hook']} not recorded yet (OBS 'Human Hook' scene)")
    if present and not (hook or any(s.type == "facecam" for s in lesson.scenes[:2])):
        add("info", "ypp_hook", "no on-camera hook in the first 15 s: a real face/voice up front lifts retention and reads as authentic")


def check_visual(lesson, c, signals, add, segs, siblings):
    from ..visuals import mixer
    if not segs:
        return
    st = mixer.stats(segs)
    signals["visual"] = {k: st[k] for k in ("engines", "share", "longest_engine_run", "longest_same_layout_run", "max_gap_s",
                                              "human_share", "switches")}
    if len(st["engines"]) < c["min_engines"] and st["total_s"] > 180:
        add("warn", "ypp_engines", f"one visual engine only ({st['engines'][0]}); mix Manim with WebGL / shader / Blender / "
                                   "OBS segments (`evf mix` shows where)")
    if st["longest_engine_run"] > c["max_same_engine_run"]:
        add("warn", "ypp_engine_run", f"{st['longest_engine_run']} scenes in a row on one engine (until {st['longest_run_at']})")
    if st["longest_same_layout_run"] >= 3:
        add("warn", "ypp_layout_run", f"{st['longest_same_layout_run']} consecutive scenes share one layout (slide-template look)")
    if st["max_gap_s"] > c["interrupt_max_s"]:
        add("warn", "ypp_interrupt", f"{st['max_gap_s']:.0f} s without a visual change; add a pattern interrupt every "
                                     f"45-{c['interrupt_max_s']} s (CapCut markers list them)")
    fp = fingerprint(lesson)
    same = [s.id for s in siblings if fingerprint(s) == fp]
    if len(fp) >= 4 and len(same) >= 2:
        add("warn", "ypp_template_repeat", f"identical scene structure as {len(same)} other lessons ({', '.join(same[:4])}); "
                                           "vary the structure so the series does not look mass-produced")


def check_teaching(lesson, c, signals, add, siblings, flagship: bool):
    stages = set()
    for s in lesson.scenes:
        st = s.data.get("stage") or STAGE_OF.get(s.type, "study")
        if st:
            stages.add(st)
    worked = [s.id for s in lesson.scenes if s.type in WORKED or s.data.get("worked_example")]
    quizzes = [s for s in lesson.scenes if s.type == "quiz"]
    signals["teaching"] = {"stages": sorted(stages), "worked_examples": len(worked), "quizzes": len(quizzes)}
    missing = [x for x in ("study", "revise", "practice") if x not in stages]
    if missing:
        add("warn" if not flagship else "error", "ypp_structure",
            f"missing {' + '.join(missing)} (Study -> Revise -> Practice): add a recap and a quiz/practice scene")
    if not worked and not quizzes:
        add("warn", "ypp_worked", "no worked example or practice problem; add one solved step by step")
    lines = [l.text.strip().lower() for l in lesson.lines]
    if len(lines) >= 6 and len(set(lines)) / len(lines) < 0.8:
        add("warn", "ypp_repetitive", f"only {len(set(lines))}/{len(lines)} narration lines are distinct")
    mine = shingles(narration(lesson))
    worst = (0.0, None)
    for s in siblings:
        j = jaccard(mine, shingles(narration(s)))
        worst = max(worst, (j, s.id), key=lambda x: x[0])
    signals["teaching"]["max_similarity"] = {"to": worst[1], "jaccard": round(worst[0], 3)}
    if worst[0] >= c["near_duplicate"]:
        add("error", "ypp_near_duplicate", f"script is {worst[0]:.0%} the same as {worst[1]} (word-swap risk); rewrite with "
                                           "its own examples and explanations")
    elif worst[0] >= c["similar_script"]:
        add("warn", "ypp_similar_script", f"script overlaps {worst[0]:.0%} with {worst[1]}; make examples distinct")
    qs = {str(q.data.get("question", "")).strip().lower() for q in quizzes if q.data.get("question")}
    for s in siblings:
        dup = qs & {str(q.data.get("question", "")).strip().lower() for q in s.scenes if q.type == "quiz"}
        if dup:
            add("warn", "ypp_quiz_reuse", f"quiz question reused from {s.id}: {sorted(dup)[0][:80]}")


ACRONYM = re.compile(r"\b[A-Z]{2,}[A-Za-z0-9]*\b")


def check_audio(lesson, c, signals, add, man: dict | None, review: dict | None, work: Path | None,
                cfg: dict | None = None):
    tts_lines = [l for l in lesson.lines if l.voice == "tts"]
    lines = (man or {}).get("lines", {})
    placeholders = [k for k, v in lines.items() if v.get("placeholder")]
    approved = bool(work and (work / "approved.json").exists())
    spoken = {str(k) for k in ((cfg or {}).get("pronunciation") or {})}
    need_say = sorted({m for l in tts_lines if not l.say for m in ACRONYM.findall(l.text) if m not in spoken})
    signals["audio"] = {"tts_lines": len(tts_lines), "placeholders": len(placeholders), "approved": approved,
                        "acronyms_without_say": need_say[:20]}
    if not lesson.lines:
        add("warn", "ypp_no_narration", "no narration at all: add a voice track (silent slideshows read as low effort)")
    if placeholders:
        add("error", "ypp_audio_placeholder", f"{len(placeholders)} line(s) still use TTS placeholders for your voice "
                                              f"({', '.join(placeholders[:5])})")
    for i in (review or {}).get("items", []):
        if i.get("code") in ("no_audio", "empty_line"):
            add("error", "ypp_audio_missing", f"audio problem from review: {i['msg']}")
        elif i.get("code") in ("low_match", "pickup_wer"):
            add("warn", "ypp_audio_unclear", f"unclear take: {i['msg']}")
    if tts_lines and not approved:
        add("warn", "ypp_tts_unreviewed", "TTS not signed off: listen once end to end (mispronounced or garbled words), then "
                                          "`evf review <lesson> --approve`")
    if need_say:
        add("info", "ypp_pronounce", f"acronyms read by TTS without a `say:` override: {', '.join(need_say[:8])}")


def pacing_items(dates: list[tuple[str, _dt.date]], c: dict, level: str = "warn") -> list[dict]:
    out = []
    by_week, by_day = {}, {}
    for lid, d in dates:
        by_week.setdefault(d.isocalendar()[:2], []).append(lid)
        by_day.setdefault(d, []).append(lid)
    for (y, w), ids in sorted(by_week.items()):
        if len(ids) > c["max_uploads_per_week"]:
            out.append({"level": level, "code": "ypp_burst_week", "msg": f"{len(ids)} long uploads in {y}-W{w:02d} "
                        f"(max {c['max_uploads_per_week']}): spread them, 3-5 a week"})
    for d, ids in sorted(by_day.items()):
        if len(ids) > c["max_uploads_per_day"]:
            out.append({"level": level, "code": "ypp_burst_day", "msg": f"{len(ids)} uploads on {d.isoformat()} "
                        f"(max {c['max_uploads_per_day']}): {', '.join(ids[:6])}"})
    return out


def check_pacing(lesson, c, signals, add, siblings):
    mine = publish_date(lesson)
    signals["pacing"] = {"publish_at": mine.isoformat() if mine else None}
    if not mine:
        add("info", "ypp_schedule", "no publish date (lesson publish_at or course release.schedule): schedule 3-5 long "
                                    "videos a week instead of bulk uploads")
        return
    dates = [(lesson.id, mine)] + [(s.id, d) for s in siblings if (d := publish_date(s))]
    wk = mine.isocalendar()[:2]
    for it in pacing_items(dates, c):
        if (it["code"] == "ypp_burst_week" and f"{wk[0]}-W{wk[1]:02d}" in it["msg"]) or \
                (it["code"] == "ypp_burst_day" and mine.isoformat() in it["msg"]):
            add(it["level"], it["code"], it["msg"])


def check_shorts(lesson, c, signals, add, flagship: bool):
    shorts = lesson.meta.get("shorts") or []
    course_title = lesson.course.title if lesson.course else None
    in_pl = [s.get("title", f"short {i + 1}") for i, s in enumerate(shorts)
             if isinstance(s, dict) and (s.get("in_playlist") or (s.get("playlist") and s.get("playlist") != "none")
                                         or (course_title and s.get("playlist") == course_title))]
    signals["shorts"] = {"count": len(shorts), "in_playlist": len(in_pl)}
    if len(shorts) > c["max_shorts_per_flagship"]:
        add("warn", "ypp_shorts_count", f"{len(shorts)} Shorts planned; keep 1-{c['max_shorts_per_flagship']} per long video")
    if in_pl:
        add("error", "ypp_short_in_playlist", f"Shorts must never go in a course playlist: {', '.join(in_pl)}")
    if shorts and not all(isinstance(s, dict) and (s.get("links_to_full", True)) for s in shorts):
        add("info", "ypp_short_link", "each Short should link the full lesson (related video / pinned comment)")


def check_package(lesson, c, signals, add, plan: dict | None, segs, siblings, flagship: bool):
    from .. import plan as P
    minutes = (plan or {}).get("total", sum(s["duration"] for s in segs)) / 60
    chs = P.chapters(plan) if plan else []
    th = lesson.meta.get("thumbnail") or {}
    ws = lesson.meta.get("worksheet") or lesson.meta.get("resources")
    ws_list = ws if isinstance(ws, list) else [ws] if ws else []
    ws_ok = [w for w in ws_list if str(w).startswith(("http://", "https://")) or (lesson.dir / str(w)).exists()]
    signals["package"] = {"format": lesson.meta.get("format", "flagship" if flagship else "lesson"), "minutes": round(minutes, 1),
                          "chapters": len(chs), "thumbnail_text": th.get("text"), "worksheets": len(ws_ok)}
    lo, hi = c["flagship_minutes"]
    if flagship and not lo <= minutes <= hi:
        add("warn", "ypp_flagship_length", f"flagship is {minutes:.1f} min; aim for {lo}-{hi} min (Complete Chapter / "
                                           "Full Course / Sample Paper)")
    if not flagship:
        add("info", "ypp_flagship_hint", f"{minutes:.1f} min lesson: bundle related lessons into a {lo}-{hi} min Complete "
                                         "Chapter / Full Course flagship (format: complete-chapter)")
    need = c["min_chapters_flagship"] if flagship else c["min_chapters"]
    if plan and len(chs) < need:
        add("warn", "ypp_chapters", f"{len(chs)} chapters; {need}+ make the video searchable and easy to navigate")
    if not th.get("text"):
        add("warn", "ypp_thumbnail", "no custom thumbnail text (thumbnail.text): every video needs its own thumbnail idea")
    else:
        dup = [s.id for s in siblings if ((s.meta.get("thumbnail") or {}).get("text") or "").strip().lower() == th["text"].strip().lower()]
        if dup:
            add("warn", "ypp_thumbnail_dup", f"thumbnail text '{th['text']}' also used by {', '.join(dup[:3])}")
    if ws_list and not ws_ok:
        add("warn", "ypp_worksheet_missing", f"worksheet not found: {ws_list[0]}")
    elif not ws_list:
        add("warn" if flagship else "info", "ypp_worksheet", "no companion worksheet/PDF (worksheet: path or URL): a real "
                                                             "educational artifact viewers can download")
    if not (lesson.meta.get("summary") or lesson.meta.get("description")):
        add("info", "ypp_description", "add a summary: it becomes the search-optimised first lines of the description")


def spoken_language(lesson, cfg) -> str:
    return str(lesson.meta.get("spoken_language") or (lesson.course.meta.get("spoken_language") if lesson.course else None)
               or ((cfg or {}).get("asr") or {}).get("language") or "en").lower()[:2]


def check_mascot(lesson, c, signals, add, cfg):
    m = lesson.meta.get("mascot") or (lesson.course.meta.get("mascot") if lesson.course else None)
    lang = spoken_language(lesson, cfg)
    signals["mascot"] = {"mascot": m, "language": lang}
    if not m:
        return
    rules = {k.lower(): [x.lower() for x in v] for k, v in (c.get("mascots") or {}).items()}
    allowed = rules.get(str(m).lower())
    if allowed is not None and lang not in allowed:
        add("error", "ypp_mascot", f"mascot '{m}' is reserved for {', '.join(allowed)} series; this one is '{lang}' "
                                   "(Mithu the Parrot only for Hindi/Marathi; use Bella the Bunny or another distinct mascot for English)")


def check_mode(lesson, c, signals, add, work: Path | None, man: dict | None, cfg: dict | None):
    """Production mode + human-made assets: credit your own voice, slides, tablet drawings, hand-written Manim
    scenes and CapCut edits; flag AI pieces in assist mode for review."""
    from .. import modes
    cfg = cfg or {}
    mode = cfg.get("mode") or "auto"
    pv = modes.provenance(lesson, {**cfg, "mode": mode}, Path(work) if work else Path("."), man)
    a = pv["human_assets"]
    signals["mode"] = {"mode": mode, "human_kinds": pv["human_kinds"], "ai_pieces": pv["ai_pieces"],
                       "assets": a}
    label = {"manual": "manual (no AI: your script, voice, slides, drawings, Manim and edit)",
             "assist": "assist (assembled only from your assets)", "auto": "auto (existing pipeline)"}[mode]
    add("info", "ypp_mode", f"production mode: {label}")
    if pv["human_kinds"]:
        add("info", "ypp_human_assets", "human-made work credited: " + ", ".join(pv["human_kinds"]))
    if mode in ("manual", "assist") and not pv["human_kinds"]:
        add("warn", "ypp_no_human_assets", f"{mode} mode but no human assets found yet (record your voice, import slides "
                                           "or drawings, add your Manim scenes, or sign off your CapCut edit)")
    missing = [k for k, v in ((man or {}).get("lines") or {}).items() if v.get("missing")]
    if missing:
        add("error", "ypp_voice_missing", f"{len(missing)} narration line(s) have no recording (silent placeholder): "
                                          f"{', '.join(missing[:6])}")
    if mode == "assist":
        add("info", "ypp_assist_review", "assist mode: check export/ASSIST_REVIEW.md and approve every machine-made piece")
    if mode == "manual" and any(p.get("piece") == "tts narration" for p in pv["ai_pieces"]):
        add("warn", "ypp_manual_tts", "manual mode used TTS (allow_tts opt-in): listen to every line before publishing")


# ------------------------------------------------------------------------------------------------ entry points
def audit(lesson, cfg: dict | None = None, plan: dict | None = None, man: dict | None = None, review: dict | None = None,
          siblings: list | None = None, work: Path | None = None, index: dict | None = None) -> dict:
    """Run every guardrail on one lesson. siblings = the other specced lessons of the series (cross-checks)."""
    from ..visuals import mixer
    c = conf(cfg)
    items: list[dict] = []
    add = lambda level, code, msg, **kw: items.append({"level": level, "code": code, "msg": msg, **kw})
    siblings = [s for s in (siblings or []) if s.id != lesson.id]
    flagship = is_flagship(lesson, c)
    segs = mixer.timeline(lesson, plan, index)
    signals = {"flagship": flagship}
    check_human(lesson, c, signals, add, work, flagship)
    check_visual(lesson, c, signals, add, segs, siblings)
    check_teaching(lesson, c, signals, add, siblings, flagship)
    check_audio(lesson, c, signals, add, man, review, work, cfg)
    check_pacing(lesson, c, signals, add, siblings)
    check_shorts(lesson, c, signals, add, flagship)
    check_package(lesson, c, signals, add, plan, segs, siblings, flagship)
    check_mascot(lesson, c, signals, add, cfg)
    check_mode(lesson, c, signals, add, work, man, cfg)
    errs = sum(i["level"] == "error" for i in items)
    warns = sum(i["level"] == "warn" for i in items)
    return {"lesson": lesson.id, "status": "fail" if errs else ("warn" if warns else "pass"),
            "score": max(0, 100 - 15 * errs - 5 * warns), "gate": c["gate"], "items": items, "signals": signals,
            "suggestions": mixer.suggestions(segs, {"mixer": {"interrupt_max_s": c["interrupt_max_s"],
                                                              "max_same_engine_run": c["max_same_engine_run"],
                                                              "min_engines": c["min_engines"]}})}


def audit_course(course, cfg: dict | None = None, work_root: Path | None = None) -> dict:
    """Batch audit of every specced lesson + series-level pacing and Shorts ratio (no rendering needed)."""
    from ..spec import load_lesson
    c = conf(cfg)
    lessons = [load_lesson(d, course, m.id) for m, d in course.lesson_dirs() if (d / "lesson.yaml").exists()]
    results = []
    for l in lessons:
        work = (work_root / l.id) if work_root else None
        results.append(audit(l, cfg, read_json(work / "plan.json") if work else None,
                             read_json(work / "voice" / "manifest.json") if work else None,
                             read_json(work / "export" / "review.json") if work else None, lessons, work))
    series = []
    dates = [(l.id, d) for l in lessons if (d := publish_date(l))]
    series += pacing_items(dates, c, level="error")
    longs = len(lessons)
    shorts = sum(len(l.meta.get("shorts") or []) for l in lessons)
    if longs and shorts >= longs * c["max_shorts_per_flagship"] + 1:
        series.append({"level": "warn", "code": "ypp_shorts_ratio", "msg": f"{shorts} Shorts for {longs} long videos"})
    if longs and shorts and shorts >= longs and shorts / longs >= 1 and all(len(l.meta.get("shorts") or []) == 1 for l in lessons):
        series.append({"level": "info", "code": "ypp_shorts_pattern", "msg": "exactly one Short per video everywhere: pick "
                       "Shorts by moment quality, not 1:1"})
    fps = {}
    for l in lessons:
        fps.setdefault(fingerprint(l), []).append(l.id)
    for fp, ids in fps.items():
        if len(ids) >= 3 and len(fp) >= 4:
            series.append({"level": "warn", "code": "ypp_series_template", "msg": f"{len(ids)} lessons share one scene structure: "
                           f"{', '.join(ids[:5])}"})
    errs = sum(r["status"] == "fail" for r in results) + sum(i["level"] == "error" for i in series)
    warn = any(r["status"] == "warn" for r in results) or any(i["level"] == "warn" for i in series)
    return {"course": course.id, "status": "fail" if errs else ("warn" if warn else "pass"), "series": series,
            "lessons": results, "score": round(sum(r["score"] for r in results) / len(results)) if results else 0}


def to_markdown(r: dict) -> str:
    md = [f"# YPP safety audit — {r['lesson']} — {r['status'].upper()} (score {r['score']}/100, gate {r['gate']})", "",
          "Policy: inauthentic / mass-produced content (July 2025) + Kids & Family quality principles. See docs/YPP_SAFETY.md.", ""]
    m = (r.get("signals") or {}).get("mode") or {}
    if m:
        md += [f"Production mode: **{m.get('mode')}** · human-made work: "
               + (", ".join(m.get("human_kinds") or []) or "none recorded"), ""]
    md += [f"* {ICON[i['level']]} **{i['code']}** {i['msg']}" for i in r["items"]] or ["* all guardrails pass"]
    if r.get("suggestions"):
        md += ["", "## Visual variety suggestions", ""] + [f"* {s}" for s in r["suggestions"]]
    md += ["", "## Signals", "", "```json", json.dumps(r["signals"], indent=2, default=str), "```", "",
           "## Pre-publish checklist", ""] + [f"- [ ] {x}" for x in CHECKLIST]
    return "\n".join(md) + "\n"


CHECKLIST = [
    "Human presence: OBS hook (15-30 s) recorded, own-voice pickups or a camera segment, CapCut pass signed off",
    "Visuals differ from neighbouring episodes (engine mix, layouts, 3D/WebGL where it fits); `evf mix` shows no long flat stretch",
    "Study -> Revise -> Practice with this episode's own worked examples and quiz",
    "Audio listened to end to end; no garbled or mispronounced words; `evf review --approve` done",
    "Scheduled: 3-5 long videos a week, no same-day bursts",
    "1-2 Shorts at most, linking the full lesson, not in the course playlist",
    "Custom, distinct thumbnail; accurate search-led title; chapters; worksheet/PDF linked",
    "Correct mascot for the language (Mithu only for Hindi/Marathi)",
    "Flagship (15-60 min Complete Chapter / Full Course / Sample Paper) gets the highest bar",
]


def course_markdown(r: dict) -> str:
    md = [f"# YPP safety audit — course {r['course']} — {r['status'].upper()} (avg score {r['score']}/100)", ""]
    md += ["## Series", ""] + ([f"* {ICON[i['level']]} **{i['code']}** {i['msg']}" for i in r["series"]] or ["* series checks pass"])
    md += ["", "## Lessons", "", "| lesson | status | score | errors | warnings |", "|---|---|---|---|---|"]
    for x in r["lessons"]:
        md.append(f"| {x['lesson']} | {x['status']} | {x['score']} | {sum(i['level'] == 'error' for i in x['items'])} | "
                  f"{sum(i['level'] == 'warn' for i in x['items'])} |")
    for x in r["lessons"]:
        bad = [i for i in x["items"] if i["level"] != "info"]
        if bad:
            md += ["", f"### {x['lesson']}", ""] + [f"* {ICON[i['level']]} **{i['code']}** {i['msg']}" for i in bad]
    return "\n".join(md) + "\n"


def write(r: dict, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    write_json(out_dir / "ypp.json", r)
    p = out_dir / "YPP.md"
    p.write_text(to_markdown(r), encoding="utf-8")
    return p


def signoff(work: Path, note: str, by: str = "") -> Path:
    """Record the human edit pass (CapCut/Resolve) for this lesson."""
    return write_json(work / "human_signoff.json", {"at": _dt.datetime.now().isoformat(timespec="seconds"), "by": by, "note": note})


def merge_into_review(rev: dict, yr: dict) -> dict:
    """Attach the audit to the review gate: strict gate turns YPP errors into blocking review errors."""
    rev["ypp"] = {"status": yr["status"], "score": yr["score"], "gate": yr["gate"]}
    errs = [i for i in yr["items"] if i["level"] == "error"]
    if errs:
        lvl = "error" if yr["gate"] == "strict" else "warn"
        rev["items"].append({"level": lvl, "code": "ypp_gate", "msg": f"YPP audit: {len(errs)} error(s) — "
                             + "; ".join(e["code"] for e in errs) + " (see YPP.md)"})
        rev["status"] = "fail" if any(i["level"] == "error" for i in rev["items"]) else ("warn" if rev["items"] else "pass")
    return rev
