"""Human-hook recording plan for OBS: a 15-30 s on-camera intro hook, mid-video pattern-interrupt pop-ins and a
worksheet-CTA outro, written as a short teleprompter so a whole lesson needs only ~2 minutes of camera time.

Files (lesson/recording/, written by `evf prep`):
  human_hooks.md   what to record, when, in which OBS scene, and where it lands on the timeline
  hooks.txt        teleprompter text for the OBS "Human Hook" / "Human Outro + Worksheet CTA" scenes

lesson.yaml (all optional; sensible drafts are generated from the lesson otherwise):
  hook: "Why does the Moon change shape every night?"     # the question/promise you open with
  human: {hook: recordings/hook.mov, outro: recordings/outro.mov}
  worksheet: worksheets/solar-system.pdf                  # or a URL; the outro CTA points to it
"""
from __future__ import annotations

from pathlib import Path

from ..util import fmt_ts, write_json

HOOK_SECONDS = (15, 30)
WPS = 2.5                                  # comfortable on-camera speaking rate (words / second)


def _first(lesson, *types):
    return next((s for s in lesson.scenes if s.type in types), None)


def _agenda(lesson) -> list[str]:
    a = _first(lesson, "agenda")
    return [str(x) for x in (a.data.get("items") or [])] if a else []


def _seconds(text: str) -> float:
    return round(len(text.split()) / WPS, 1)


def intro(lesson) -> dict:
    """15-30 s: question/promise -> what they'll be able to do -> why stay to the end (practice/worksheet)."""
    q = lesson.meta.get("hook") or f"Ever wondered about {lesson.title.split(':')[0].strip()}?"
    ag = _agenda(lesson)
    if ag:
        shown = [x.rstrip(".") for x in ag[:3]]
        promise = "In this video: " + (", ".join(shown[:-1]) + " and " + shown[-1] if len(shown) > 1 else shown[0]) + "."
    else:
        promise = lesson.meta.get("summary") or f"By the end you'll understand {lesson.title}."
    quiz = _first(lesson, "quiz")
    stay = ("Stay till the end: there's a quick quiz to test yourself" + (" and a free worksheet." if lesson.meta.get("worksheet") else ".")) \
        if quiz else ("Grab the free worksheet linked below." if lesson.meta.get("worksheet") else "Let's get started.")
    lines = [q, promise, stay]
    secs = sum(_seconds(x) for x in lines)
    if secs < HOOK_SECONDS[0]:
        lines.insert(2, "I'll show you step by step, with examples you can try yourself.")
        secs = sum(_seconds(x) for x in lines)
    return {"scene": "Human Hook (full-screen, 15-30 s)", "lines": lines, "seconds": round(secs, 1),
            "target": f"{HOOK_SECONDS[0]}-{HOOK_SECONDS[1]} s", "file": (lesson.meta.get("human") or {}).get("hook", "recordings/hook.mov")}


def pop_ins(lesson, interrupts: list[dict], limit: int = 3) -> list[dict]:
    """5-10 s camera pop-ins at the suggested pattern-interrupt points (or quiz starts)."""
    quiz = [s for s in lesson.scenes if s.type == "quiz"]
    prompts = ["Pause here and try it yourself before I show the answer.",
               "Quick check: say the answer out loud, then keep watching.",
               "This is the part most people get wrong, so watch closely."]
    pts = [i for i in interrupts if i.get("kind") == "insert"][:limit]
    if not pts and quiz:
        pts = [{"t": None, "scene": quiz[0].id}]
    out = []
    for k, p in enumerate(pts):
        out.append({"t": p.get("t"), "at": fmt_ts(p["t"]) if p.get("t") is not None else f"start of {p.get('scene')}",
                    "scene": "PiP Webcam + Canvas", "line": prompts[k % len(prompts)], "seconds": "5-10"})
    return out


def outro(lesson) -> dict:
    ws = lesson.meta.get("worksheet")
    nxt = lesson.meta.get("next")
    lines = [f"That's {lesson.title.split(':')[0].strip()}! Try the practice questions again tomorrow; that's how it sticks."]
    if ws:
        lines.append("Download the free worksheet from the link in the description and solve it on paper.")
    lines.append(f"Next up: {nxt}. See you there!" if nxt else "Watch the next lesson in the playlist, see you there!")
    return {"scene": "Human Outro + Worksheet CTA", "lines": lines, "seconds": round(sum(_seconds(x) for x in lines), 1),
            "cta": "Free worksheet in the description" if ws else "Next lesson in the playlist",
            "file": (lesson.meta.get("human") or {}).get("outro", "recordings/outro.mov")}


def build(lesson, plan: dict | None = None, cfg: dict | None = None) -> dict:
    from ..visuals import mixer
    segs = mixer.timeline(lesson, plan)
    ints = mixer.interrupts(segs, cfg)
    return {"intro": intro(lesson), "pop_ins": pop_ins(lesson, ints), "outro": outro(lesson)}


def write(lesson, plan: dict | None, out_dir: Path, cfg: dict | None = None) -> dict:
    h = build(lesson, plan, cfg)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    i, o = h["intro"], h["outro"]
    md = [f"# Human hooks — {lesson.title}", "",
          "About 2 minutes of camera time makes the lesson unmistakably yours (YPP: human presence) and lifts retention.",
          "Import the OBS collection (Scene Collection > Import), pick camera + mic once, then record:", "",
          f"## 1. Intro hook — OBS scene “{i['scene']}” — target {i['target']} (draft ≈ {i['seconds']} s)", "",
          f"Save as `{i['file']}` and set `human.hook` in lesson.yaml. Look into the lens; first sentence = the question.", ""]
    md += [f"> {x}" for x in i["lines"]] + [""]
    md += ["## 2. Pattern-interrupt pop-ins — OBS scene “PiP Webcam + Canvas” (5-10 s each)", ""]
    md += [f"* **{p['at']}** — {p['line']}" for p in h["pop_ins"]] or ["* none needed: the lesson already switches visuals often"]
    md += ["", "Drop these on the PiP track in CapCut at the marker times (capcut/markers.csv).", "",
           f"## 3. Outro — OBS scene “{o['scene']}” (≈ {o['seconds']} s)", "",
           f"Save as `{o['file']}` and set `human.outro`. CTA text on screen: “{o['cta']}”.", ""]
    md += [f"> {x}" for x in o["lines"]] + ["", "Edit pass done in CapCut? Record it: `evf ypp <lesson> --signoff \"trimmed, added pop-ins\"`."]
    (out_dir / "human_hooks.md").write_text("\n".join(md).replace("`", chr(96)) + "\n", encoding="utf-8")
    tele = ["—— HOOK (15-30 s) ——", *i["lines"], "", "—— POP-INS ——", *[p["line"] for p in h["pop_ins"]], "",
            "—— OUTRO ——", *o["lines"]]
    (out_dir / "hooks.txt").write_text("\n".join(tele) + "\n", encoding="utf-8")
    (out_dir / "cta.txt").write_text(o["cta"] + "\n", encoding="utf-8")
    write_json(out_dir / "human_hooks.json", h)
    return h
