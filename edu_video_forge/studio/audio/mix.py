"""Audio stage: voice track on the plan timeline + SFX on animation events + music bed ducked under the voice."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import soundfile as sf

from ..config import ROOT
from ..util import LOG, run
from . import music

SR = 48000


def voice_track(plan: dict, man: dict) -> np.ndarray:
    n = int((plan["total"] + 1.0) * SR)
    out = np.zeros(n, np.float32)
    for ln in plan["lines"]:
        info = man["lines"].get(ln["id"])
        if not info:
            continue
        a, sr = sf.read(info["path"], dtype="float32")
        if a.ndim > 1:
            a = a.mean(1)
        s = int(ln["start"] * SR)
        e = min(n, s + len(a))
        out[s:e] += a[: e - s]
    return out[: int(plan["total"] * SR)]


def sfx_track(plan: dict, events: dict) -> np.ndarray:
    ev = []
    for s in plan["scenes"]:
        for e in events.get(s["id"], []):
            if e["t"] <= s["duration"] + s["pad"]:
                ev.append({**e, "t": s["start"] + e["t"]})
        if s["transition"] != "none":
            ev.append({"t": s["start"] + s["duration"] - 0.15, "type": "whoosh"})
    ev = [e for e in ev if e["type"] != "whoosh" or e["t"] > 0.05] + [{"t": 0.0, "type": "whoosh"}]
    return music.sfx(ev, plan["total"])


def music_track(cfg: dict, seconds: float, seed: int) -> np.ndarray | None:
    m = cfg["audio"].get("music", "auto")
    if m == "none":
        return None
    from ..visuals import theme as T
    files = sorted([*T.MUSIC.glob("*.mp3"), *T.MUSIC.glob("*.wav")]) if m == "auto" else [Path(m)]
    if files:
        f = files[seed % len(files)]
        import tempfile
        tmp = Path(tempfile.gettempdir()) / f"evf_music_{seed}.wav"
        run(["ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-i", f, "-t", f"{seconds:.3f}", "-ac", "1", "-ar", str(SR),
             "-af", f"afade=in:d=1.5,afade=out:st={max(0, seconds - 2.5):.2f}:d=2.5", tmp])
        a, _ = sf.read(tmp, dtype="float32")
        return a
    return music.bed("warm_pad", seconds, seed)


def mix(plan: dict, man: dict, events: dict, cfg: dict, out_dir: Path, seed: int = 0) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    total = plan["total"]
    stems = {"voice": voice_track(plan, man)}
    if cfg["audio"].get("sfx", True):
        stems["sfx"] = sfx_track(plan, events)[: len(stems["voice"])]
    m = music_track(cfg, total, seed)
    if m is not None:
        stems["music"] = m[: len(stems["voice"])]
    paths = {}
    for k, a in stems.items():
        p = out_dir / f"{k}.wav"
        a = np.pad(a, (0, max(0, len(stems["voice"]) - len(a))))
        sf.write(p, a.astype(np.float32), SR, subtype="FLOAT")
        paths[k] = p
    a = cfg["audio"]
    mdb, lufs, tp = float(a.get("music_db", -26)), float(a.get("lufs", -16)), float(a.get("true_peak", -1.5))
    inputs, graph = ["-i", paths["voice"]], ["[0:a]asplit=2[v][vsc]"]
    mix_in = ["[v]"]
    idx = 1
    if "music" in paths:
        inputs += ["-i", paths["music"]]
        graph.append(f"[{idx}:a]volume={mdb + 14}dB[m];[m][vsc]sidechaincompress=threshold=0.02:ratio=8:attack=20:release=400:makeup=1[md]")
        mix_in.append("[md]")
        idx += 1
    else:
        graph[0] = "[0:a]anull[v]"
    if "sfx" in paths:
        inputs += ["-i", paths["sfx"]]
        graph.append(f"[{idx}:a]volume=-6dB[s]")
        mix_in.append("[s]")
    graph.append(f"{''.join(mix_in)}amix=inputs={len(mix_in)}:normalize=0:duration=first,aformat=channel_layouts=stereo[out]")
    pre = out_dir / "premix.wav"
    run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(graph), "-map", "[out]", "-c:a", "pcm_f32le", pre])
    # two-pass loudnorm (single pass under-shoots on short lessons)
    r = run(["ffmpeg", "-hide_banner", "-i", pre, "-af", f"loudnorm=I={lufs}:TP={tp}:LRA=11:print_format=json", "-f", "null", "-"])
    import json as _j
    m = _j.loads(r.stderr[r.stderr.rfind("{"):r.stderr.rfind("}") + 1])
    final = out_dir / "mix.wav"
    run(["ffmpeg", "-y", "-v", "error", "-i", pre, "-af",
         f"loudnorm=I={lufs}:TP={tp}:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
         f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample={SR}", "-c:a", "pcm_s24le", final])
    pre.unlink(missing_ok=True)
    LOG.info("audio mix: %s (%.1fs, stems %s)", final.name, total, ", ".join(paths))
    return {"mix": final, "stems": paths}
