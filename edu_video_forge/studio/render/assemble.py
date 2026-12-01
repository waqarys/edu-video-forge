"""Assemble: per-scene camera composite -> cross-faded timeline -> watermark -> NVENC/VideoToolbox/x264 encode + mixed audio."""
from __future__ import annotations

import platform
from pathlib import Path

from ..layout import pip_geometry
from ..util import LOG, run
from ..visuals import theme as T

_ENC_CACHE: set | None = None
_WORKS: dict = {}


def encoders() -> set:
    global _ENC_CACHE
    if _ENC_CACHE is None:
        s = run(["ffmpeg", "-hide_banner", "-encoders"]).stdout
        _ENC_CACHE = {l.split()[1] for l in s.splitlines() if len(l.split()) > 1 and l.startswith(" V")}
    return _ENC_CACHE


def encoder_works(name: str) -> bool:
    """ffmpeg lists h264_nvenc even without an NVIDIA GPU/driver, so try a 1-frame encode before trusting it."""
    if name not in _WORKS:
        if name not in encoders():
            _WORKS[name] = False
        else:
            r = run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=256x256:d=0.1", "-frames:v", "1",
                     "-c:v", name, "-f", "null", "-"], check=False, timeout=60)
            _WORKS[name] = r.returncode == 0
    return _WORKS[name]


# Preference per codec when video.encoder: auto. NVENC first (Windows RTX laptop), then VideoToolbox (Mac),
# Intel QSV / AMD AMF, then software.
HW_ORDER = {"h264": ["h264_nvenc", "h264_videotoolbox", "h264_qsv", "h264_amf"],
            "hevc": ["hevc_nvenc", "hevc_videotoolbox", "hevc_qsv", "hevc_amf"]}


def pick_encoder(cfg: dict) -> str:
    v = cfg["video"]
    codec = v.get("codec", "h264")
    want = v.get("encoder", "auto")
    soft = "libx265" if codec == "hevc" else "libx264"
    if want in ("software", "cpu", soft):
        return soft
    order = HW_ORDER[codec] if want == "auto" else [want]
    for e in order:
        if encoder_works(e):
            return e
    if want != "auto":
        LOG.warning("encoder %s not usable here; falling back to %s", want, soft)
    return soft


def video_codec_args(cfg: dict, enc_name: str | None = None) -> list[str]:
    v = cfg["video"]
    e = enc_name or pick_encoder(cfg)
    scale = 4 if v["height"] >= 2160 else (2 if v["height"] >= 1440 else 1)
    br = v.get("bitrate", "12M")
    br = f"{int(br.rstrip('M')) * scale}M" if br.endswith("M") else br
    maxr = f"{int(br.rstrip('M')) * 2}M" if br.endswith("M") else br
    tag = ["-tag:v", "hvc1"] if v.get("codec") == "hevc" else []
    if e.endswith("_nvenc"):
        # VBR + constant-quality target, capped; p5 preset is a good speed/quality balance on Ampere laptop GPUs.
        prof = ["-profile:v", "main"] if e.startswith("hevc") else ["-profile:v", "high"]
        return ["-c:v", e, "-preset", "p5", "-tune", "hq", "-rc", "vbr", "-cq", str(v.get("nvenc_cq", 19)),
                "-b:v", br, "-maxrate", maxr, "-bufsize", maxr, "-spatial-aq", "1", "-bf", "3", *prof, *tag]
    if e.endswith("_videotoolbox"):
        prof = [] if e.startswith("hevc") else ["-profile:v", "high"]
        return ["-c:v", e, "-b:v", br, *prof, "-allow_sw", "1", *tag]
    if e.endswith("_qsv"):
        return ["-c:v", e, "-global_quality", str(v.get("crf", 18) + 4), "-preset", "slow", *tag]
    if e.endswith("_amf"):
        return ["-c:v", e, "-quality", "quality", "-rc", "cqp", "-qp_i", "18", "-qp_p", "20", *tag]
    if e == "libx265":
        return ["-c:v", "libx265", "-crf", str(v.get("crf", 18) + 2), "-preset", "medium", "-tag:v", "hvc1"]
    return ["-c:v", "libx264", "-crf", str(v.get("crf", 18)), "-preset", "medium", "-profile:v", "high"]


def camera_segments(lesson, plan: dict, man: dict) -> dict:
    """scene id -> {file, src_start, src_end, offset} for scenes whose lines came from a camera take."""
    out = {}
    for s in plan["scenes"]:
        infos = [man["lines"].get(b["line"]) for b in s["beats"]]
        infos = [i for i in infos if i and i.get("video") and i.get("source") == "camera"]
        if not infos or s["camera"] == "off":
            continue
        files = {i["video"] for i in infos}
        if len(files) > 1:
            LOG.warning("%s: camera lines come from several files; using the first", s["id"])
        first = next(b for b in s["beats"] if man["lines"].get(b["line"], {}).get("video"))
        out[s["id"]] = {"file": infos[0]["video"], "src_start": infos[0]["src_start"], "src_end": infos[-1]["src_end"],
                        "offset": first["t"], "layout": s["camera"]}
    return out


def composite_camera(scene_clip: Path, seg: dict, dur: float, out: Path, W: int, H: int, fps: int,
                     cam: dict | None = None) -> Path:
    a, b, off, lay = seg["src_start"], seg["src_end"], seg["offset"], seg["layout"]
    face = (f"[1:v]trim={a}:{b},setpts=PTS-STARTPTS+{off}/TB,fps={fps}")
    if lay == "full":
        g = (f"{face},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}[f];"
             f"[0:v][f]overlay=0:0:eof_action=pass[v]")
    elif lay == "side":
        fw = int(W * 0.36) // 2 * 2
        g = (f"[0:v]scale={W - fw}:-2,pad={W}:{H}:0:(oh-ih)/2:color={T.INK}[bg];"
             f"{face},scale=-2:{H},crop={fw}:{H}[f];[bg][f]overlay={W - fw}:0:eof_action=pass[v]")
    else:   # pip: rounded face cam in a reserved bottom-right corner with an accent border
        geo = pip_geometry(W, H, cam)
        fx, fy, pw, ph = geo["face"]
        bd = geo["border"]
        r = max(8, int(ph * 0.08))
        if geo["scene"]:
            sx, sy, sw, sh = geo["scene"]
            bg = f"[0:v]scale={sw}:{sh},pad={W}:{H}:{sx}:{sy}:color={T.INK}[bg];"
        else:
            bg = "[0:v]null[bg];"
        g = (f"{bg}{face},scale={pw}:{ph}:force_original_aspect_ratio=increase,crop={pw}:{ph},format=yuva420p,"
             f"geq=lum='lum(X,Y)':cb='cb(X,Y)':cr='cr(X,Y)':a='if(gt(abs(X-{pw}/2),{pw}/2-{r})*gt(abs(Y-{ph}/2),{ph}/2-{r})*"
             f"gt(hypot(abs(X-{pw}/2)-({pw}/2-{r}),abs(Y-{ph}/2)-({ph}/2-{r})),{r}),0,255)',"
             f"pad={pw + 2 * bd}:{ph + 2 * bd}:{bd}:{bd}:color={T.TEAL}@1[f];"
             f"[bg][f]overlay={fx - bd}:{fy - bd}:eof_action=pass[v]")
    run(["ffmpeg", "-y", "-v", "error", "-i", scene_clip, "-i", seg["file"], "-filter_complex", g, "-map", "[v]",
         "-t", f"{dur:.3f}", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-an", out])
    return out


def watermark_windows(plan: dict, cams: dict) -> list[tuple[float, float]]:
    """Time ranges for the corner watermark: the body of the video minus scenes that show a face cam."""
    sc = plan["scenes"]
    body = [s for s in sc if s["type"] not in ("blender", "title", "outro", "facecam")]
    if not body:
        return []
    t0, t1 = body[0]["start"], body[-1]["start"] + body[-1]["duration"]
    wins, cur = [], t0
    for s in sc:
        if s["id"] in cams and s["start"] < t1 and s["start"] + s["duration"] > t0:
            a, b = max(t0, s["start"]), min(t1, s["start"] + s["duration"] + s["pad"])
            if a > cur:
                wins.append((cur, a))
            cur = max(cur, b)
    if cur < t1:
        wins.append((cur, t1))
    return wins


def assemble(lesson, cfg: dict, plan: dict, visuals: dict, man: dict, audio: Path, out: Path, work: Path,
             watermark: bool = True) -> Path:
    W, H, fps = cfg["video"]["width"], cfg["video"]["height"], cfg["video"]["fps"]
    cams = camera_segments(lesson, plan, man)
    clips = []
    for s in plan["scenes"]:
        p = Path(visuals[s["id"]]["path"])
        if s["id"] in cams:
            p = composite_camera(p, cams[s["id"]], s["duration"] + s["pad"], work / "visuals" / f"{s['id']}_cam.mp4", W, H, fps,
                                 cfg.get("camera"))
            LOG.info("camera %s: %s layout", s["id"], cams[s["id"]]["layout"])
        clips.append(p)
    inputs, g = [], []
    for i, p in enumerate(clips):
        inputs += ["-i", p]
        g.append(f"[{i}:v]fps={fps},scale={W}:{H},setsar=1,format=yuv420p,settb=AVTB[s{i}]")
    acc = "s0"
    for i in range(1, len(clips)):
        prev = plan["scenes"][i - 1]
        nxt = f"x{i}"
        if prev["transition"] == "none" or prev["pad"] <= 0:
            g.append(f"[{acc}][s{i}]concat=n=2:v=1:a=0[{nxt}]")
        else:
            g.append(f"[{acc}][s{i}]xfade=transition={prev['transition']}:duration={prev['pad']}:offset={plan['scenes'][i]['start']}[{nxt}]")
        acc = nxt
    if watermark and cfg["video"].get("watermark", True) and T.WATERMARK.exists():
        wm = int(H * 0.075)
        wins = watermark_windows(plan, cams)
        if wins:
            en = "+".join(f"between(t,{a:.3f},{b:.3f})" for a, b in wins)
            inputs += ["-i", T.WATERMARK]
            g.append(f"[{len(clips)}:v]scale={wm}:{wm},format=rgba,colorchannelmixer=aa=0.55[wm]")
            g.append(f"[{acc}][wm]overlay=W-w-{int(W * 0.022)}:H-h-{int(H * 0.035)}:enable='{en}'[vw]")
            acc = "vw"
    inputs += ["-i", audio]
    out.parent.mkdir(parents=True, exist_ok=True)
    enc = pick_encoder(cfg)
    run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(g), "-map", f"[{acc}]",
         "-map", f"{len(inputs) // 2 - 1}:a", "-t", f"{plan['total']:.3f}", *video_codec_args(cfg, enc), "-pix_fmt", "yuv420p",
         "-r", str(fps), "-c:a", "aac", "-b:a", "256k", "-ar", str(cfg["audio"]["sample_rate"]), "-movflags", "+faststart", out],
        timeout=4 * 3600)
    LOG.info("assembled %s (encoder %s)", out, enc)
    return out
