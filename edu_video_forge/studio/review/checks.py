"""Review gate: automatic checks on the rendered lesson. Writes review.json + review.md; `fail` blocks packaging.

Levels: error (blocks), warn (shown, not blocking), info.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from ..util import ffprobe, run, write_json


def loudness(path: Path) -> dict:
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], check=False)
    tail = r.stderr[r.stderr.rfind("Summary:"):]
    get = lambda k: float(m.group(1)) if (m := re.search(k + r":\s+(-?[\d.]+|-inf)", tail)) and m.group(1) != "-inf" else None
    return {"lufs": get("I"), "lra": get("LRA"), "true_peak": get("Peak")}


def black_segments(path: Path, min_d: float = 1.0) -> list[tuple[float, float]]:
    r = run(["ffmpeg", "-hide_banner", "-i", path, "-vf", f"blackdetect=d={min_d}:pix_th=0.02", "-an", "-f", "null", "-"], check=False)
    return [(float(a), float(b)) for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", r.stderr)]


def run_checks(lesson, cfg: dict, plan: dict, man: dict, exec_results: dict, video: Path, srt: Path) -> dict:
    items = []
    add = lambda level, code, msg, **kw: items.append({"level": level, "code": code, "msg": msg, **kw})
    target = lesson.target
    mins = plan["total"] / 60
    lo, hi = cfg.get("lesson_minutes", [2, 20])
    if not lo <= mins <= hi:
        add("warn", "length", f"{mins:.1f} min is outside the {target} guidance {lo}-{hi} min")
    for s in plan["scenes"]:
        if s["duration"] > cfg.get("scene_seconds_max", 300):
            add("warn", "scene_long", f"{s['id']} is {s['duration']:.0f}s; consider splitting", scene=s["id"])
    if plan.get("estimated"):
        add("error", "no_voice", "timeline uses estimated durations; run `evf voice` first")
    pickups = []
    for lid, info in (man or {}).get("lines", {}).items():
        if info.get("placeholder"):
            if info.get("missing"):
                add("warn", "placeholder", f"{lid} has no recording yet (silent placeholder, manual mode never uses TTS)",
                    line=lid)
            else:
                add("warn", "placeholder", f"{lid} uses a TTS placeholder (mode own/camera, not recorded yet)", line=lid)
            pickups.append(lid)
        if info.get("coverage") is not None and info["coverage"] < 0.8:
            add("warn", "low_match", f"{lid} matched only {info['coverage']:.0%} of the script; re-record?", line=lid)
            pickups.append(lid)
        if info.get("wer") is not None and info["wer"] > 0.25:
            add("warn", "pickup_wer", f"pickup {lid} differs from script (WER {info['wer']:.0%})", line=lid)
            pickups.append(lid)
        if info.get("seconds", 1) < 0.3:
            add("error", "empty_line", f"{lid} audio is empty", line=lid)
    for sid, res in exec_results.items():
        for c in res.get("commands", []):
            if c.get("skipped_long_run"):
                add("warn", "long_run_skipped", f"{sid}: `{c['cmd']}` was not executed. {c['output']}", scene=sid)
            elif c.get("simulated"):
                add("warn", "simulated_run", f"{sid}: `{c['cmd']}` shown from expected_output (tool missing here)", scene=sid)
            elif c.get("code", 0) not in (0,) and not c.get("expect_fail"):
                add("error", "run_failed", f"{sid}: `{c['cmd']}` exited {c['code']}: {c['output'][-200:]}", scene=sid)
    meta = {}
    if video and Path(video).exists():
        pr = ffprobe(video)
        v = next(s for s in pr["streams"] if s["codec_type"] == "video")
        a = next((s for s in pr["streams"] if s["codec_type"] == "audio"), None)
        meta = {"width": int(v["width"]), "height": int(v["height"]), "codec": v["codec_name"],
                "fps": v.get("r_frame_rate"), "audio_rate": int(a["sample_rate"]) if a else None,
                "duration": float(pr["format"]["duration"]), "size_mb": round(int(pr["format"]["size"]) / 2**20, 1)}
        if abs(meta["duration"] - plan["total"]) > 0.25:
            add("warn", "av_length", f"video {meta['duration']:.2f}s vs plan {plan['total']:.2f}s")
        if not a:
            add("error", "no_audio", "no audio stream")
        L = loudness(video)
        meta["loudness"] = L
        tgt = cfg["audio"]["lufs"]
        if L["lufs"] is None or abs(L["lufs"] - tgt) > 1.5:
            add("warn", "loudness", f"integrated {L['lufs']} LUFS vs target {tgt}")
        if L["true_peak"] is not None and L["true_peak"] > -0.5:
            add("warn", "true_peak", f"true peak {L['true_peak']} dBTP")
        bl = black_segments(video)
        if bl:
            add("warn", "black", f"black frames at {', '.join(f'{a:.1f}-{b:.1f}s' for a, b in bl)}")
        if target == "udemy":
            u = cfg.get("udemy", {})
            if meta["height"] < u.get("min_height", 720):
                add("error", "udemy_res", f"Udemy needs >= {u.get('min_height', 720)}p, got {meta['height']}p")
            if meta["audio_rate"] and meta["audio_rate"] < 44100:
                add("error", "udemy_audio", f"audio {meta['audio_rate']} Hz; use 48 kHz")
    if srt and Path(srt).exists():
        n = Path(srt).read_text(encoding="utf-8").count("-->")
        if n < len(plan["lines"]):
            add("warn", "captions", f"{n} cues for {len(plan['lines'])} lines")
    else:
        add("warn", "captions", "no SRT")
    status = "fail" if any(i["level"] == "error" for i in items) else ("warn" if items else "pass")
    return {"status": status, "items": items, "pickups": sorted(set(pickups)), "media": meta,
            "minutes": round(mins, 2), "voice_sources": _sources(man)}


def _sources(man):
    out = {}
    for info in (man or {}).get("lines", {}).values():
        out[info["source"]] = out.get(info["source"], 0) + 1
    return out


def write(review: dict, out_dir: Path, frames: list[Path] | None = None) -> Path:
    write_json(out_dir / "review.json", review)
    icon = {"error": "✗", "warn": "!", "info": "·"}
    md = [f"# Review — {review['status'].upper()}", "", f"* length {review['minutes']} min · media {json.dumps(review['media'])}",
          f"* voice sources {review['voice_sources']}", ""]
    md += [f"* {icon[i['level']]} **{i['code']}** {i['msg']}" for i in review["items"]] or ["* all checks passed"]
    if review["pickups"]:
        md += ["", "## Suggested pickups", ""] + [f"* `{p}`" for p in review["pickups"]]
    if frames:
        md += ["", "## Contact frames", ""] + [f"![]({f.name})" for f in frames]
    md += ["", "Approve with `uv run evf review <lesson> --approve` (recorded in the package metadata)."]
    p = out_dir / "review.md"
    p.write_text("\n".join(md), encoding="utf-8")
    return p
