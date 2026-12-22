"""Visual-variety mixer: the engine timeline of a lesson (Manim, OpenGL, shader, WebGL, Blender, OBS screen/camera,
B-roll), how varied it is, and where to add a pattern interrupt so the lesson never reads as one flat slide template.

Used by `evf mix`, the YPP audit (review/ypp.py), the OBS human-hook planner and the CapCut retention markers.
"""
from __future__ import annotations

from .engines import ENGINES, HUMAN, engine_for

DEFAULTS = {"interrupt_min_s": 45, "interrupt_max_s": 90, "max_same_engine_run": 4, "min_engines": 2}

# What to suggest when a stretch is too long without a visual change (rotates so advice is not itself a template).
SUGGEST = [
    ("camera", "pop in on camera (PiP, 5-10 s): ask the viewer to pause and try it"),
    ("webgl", "switch to a WebGL/Three.js view of the same idea (rotate, zoom, interact)"),
    ("blender", "cut to a short Blender 3D shot of the object/concept"),
    ("shader", "show a GPU shader visual (field, wave, f(x, y) surface)"),
    ("screen", "show the real thing: an OBS screen capture or a worked example on the whiteboard"),
]


def _cfg(cfg: dict | None) -> dict:
    return {**DEFAULTS, **((cfg or {}).get("mixer") or {})}


def timeline(lesson, plan: dict | None = None, index: dict | None = None) -> list[dict]:
    """One segment per scene: {id, type, engine, human, start, duration, camera}. Times from the plan when given,
    else estimated from the narration (so the audit works before anything is rendered)."""
    from .. import plan as P
    segs, t = [], 0.0
    by_id = {s["id"]: s for s in (plan or {}).get("scenes", [])}
    for sc in lesson.scenes:
        ps = by_id.get(sc.id)
        if ps:
            start, dur = float(ps["start"]), float(ps["duration"])
        else:
            dur = max(P.MIN_SCENE.get(sc.type, 3.0), sum(P.estimate_seconds(l.text, l.voice) + 0.45 for l in sc.lines),
                      float(sc.data.get("seconds") or 0))
            start = t
        t = start + dur
        route = (index or {}).get(sc.id, {}).get("route")
        eng = engine_for(sc, route)
        cam = sc.camera if sc.camera != "off" else None
        segs.append({"id": sc.id, "type": sc.type, "engine": eng, "camera": cam,
                     "human": eng in HUMAN or bool(cam) or any(l.voice in ("own", "camera") for l in sc.lines),
                     "start": round(start, 3), "duration": round(dur, 3)})
    return segs


def _look(seg: dict) -> tuple:
    """What the viewer sees: engine + scene type + whether a face is on screen."""
    return (seg["engine"], seg["type"], bool(seg["camera"]))


def stats(segs: list[dict]) -> dict:
    total = sum(s["duration"] for s in segs) or 1.0
    share: dict[str, float] = {}
    for s in segs:
        share[s["engine"]] = share.get(s["engine"], 0.0) + s["duration"]
    run = best = 1
    best_at = segs[0]["id"] if segs else None
    for a, b in zip(segs, segs[1:]):
        run = run + 1 if a["engine"] == b["engine"] and not b["camera"] else 1
        if run > best:
            best, best_at = run, b["id"]
    type_run = tbest = 1
    for a, b in zip(segs, segs[1:]):
        type_run = type_run + 1 if _look(a) == _look(b) else 1
        tbest = max(tbest, type_run)
    # visual changes: engine switch, camera on/off, or scene type change (new layout)
    changes = [0.0] + [b["start"] for a, b in zip(segs, segs[1:]) if _look(a) != _look(b)]
    ends = changes[1:] + [segs[-1]["start"] + segs[-1]["duration"]] if segs else []
    gaps = [(round(e - s, 1), s) for s, e in zip(changes, ends)]
    human_s = sum(s["duration"] for s in segs if s["human"])
    return {"engines": sorted(share, key=lambda k: -share[k]), "share": {k: round(v / total, 3) for k, v in share.items()},
            "longest_engine_run": best, "longest_run_at": best_at, "longest_same_layout_run": tbest,
            "max_gap_s": max((g for g, _ in gaps), default=0.0), "gaps": gaps,
            "human_share": round(human_s / total, 3), "total_s": round(total, 1), "switches": len(changes) - 1}


def interrupts(segs: list[dict], cfg: dict | None = None) -> list[dict]:
    """Pattern-interrupt plan: existing visual switches, plus suggested inserts wherever a stretch runs longer than
    interrupt_max_s (default 90 s) with no change. Suggestions rotate through engines the lesson uses least."""
    if not segs:
        return []
    c = _cfg(cfg)
    st = stats(segs)
    out, k = [], 0
    order = sorted(SUGGEST, key=lambda x: st["share"].get(x[0], 0.0))
    for gap, start in st["gaps"]:
        if start > 0:
            out.append({"t": round(start, 2), "kind": "switch", "note": "visual switch (whoosh / zoom punch-in)"})
        if gap <= c["interrupt_max_s"]:
            continue
        n = int(gap // c["interrupt_max_s"])
        step = gap / (n + 1)
        for i in range(1, n + 1):
            eng, what = order[k % len(order)]
            k += 1
            out.append({"t": round(start + step * i, 2), "kind": "insert", "engine": eng, "note": what})
    return out


def suggestions(segs: list[dict], cfg: dict | None = None) -> list[str]:
    c = _cfg(cfg)
    if not segs:
        return []
    st = stats(segs)
    tips = []
    if len(st["engines"]) < c["min_engines"]:
        tips.append(f"only {', '.join(st['engines'])}: turn one concept scene into `type: webgl` / `shader` / `blender`, "
                    "or add a facecam/PiP moment")
    if st["longest_engine_run"] > c["max_same_engine_run"]:
        tips.append(f"{st['longest_engine_run']} scenes in a row on one engine (ends at {st['longest_run_at']}): break the run")
    if st["longest_same_layout_run"] >= 3:
        tips.append(f"{st['longest_same_layout_run']} scenes in a row with the same layout: vary it (split screen, PiP, 3D, whiteboard)")
    if st["max_gap_s"] > c["interrupt_max_s"]:
        tips.append(f"{st['max_gap_s']:.0f} s without a visual change (target every {c['interrupt_min_s']}-{c['interrupt_max_s']} s)")
    if st["human_share"] == 0:
        tips.append("no human moment: record a 15-30 s OBS hook (Human Hook scene) and a PiP outro")
    return tips


def report(lesson, segs: list[dict], cfg: dict | None = None) -> str:
    st = stats(segs)
    lines = [f"{lesson.id}: {len(segs)} scenes · {st['total_s']:.0f}s · engines " +
             ", ".join(f"{e} {st['share'][e]:.0%}" for e in st["engines"]) + f" · human {st['human_share']:.0%}"]
    for s in segs:
        lab = ENGINES.get(s["engine"], {}).get("label", s["engine"])
        lines.append(f"  {s['start']:7.1f}s +{s['duration']:5.1f}s  {s['id']:<6} {s['type']:<9} {lab}"
                     + (f"  + face {s['camera']}" if s["camera"] else ""))
    tips = suggestions(segs, cfg)
    if tips:
        lines += ["", "suggestions:"] + [f"  - {t}" for t in tips]
    ins = [i for i in interrupts(segs, cfg) if i["kind"] == "insert"]
    if ins:
        lines += ["", "pattern interrupts to add:"] + [f"  - {i['t']:.0f}s  {i['note']}" for i in ins]
    return "\n".join(lines)
