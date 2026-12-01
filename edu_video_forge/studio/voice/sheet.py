"""Recording script, OBS teleprompter (text + scrolling HTML) and pickup list for own-voice / camera modes."""
from __future__ import annotations

import html
import json
from pathlib import Path

from ..util import write_json

HOW = {
    "own": ["Record in OBS (audio-only profile) or QuickTime > New Audio Recording, 48 kHz.",
            "EITHER one long take top to bottom -> `voice/take.wav`, OR per scene -> `voice/<scene>.wav` (e.g. voice/s03.wav).",
            "Leave ~1 s between lines. Fluffed a line? Just read it again; the aligner keeps the last good read.",
            "Re-record any single line later as `voice/pickups/<line id>.wav` (works on TTS lessons too).",
            "Then: `uv run evf voice <lesson>` and `uv run evf all <lesson>` - visuals re-time to your delivery."],
    "camera": ["Import obs/edu-video-forge.json (or recording/obs-scene-collection.json) in OBS (Scene Collection > Import). Pick camera + mic once.",
               "Scene 'Face + Teleprompter' shows the script; record `recordings/take.mov` or one file per scene `recordings/<scene>.mov`.",
               "Pause naturally between lines; the pause is kept so lips stay in sync.",
               "Layouts per scene come from the lesson (`camera: pip | full | side | off`).",
               "Then: `uv run evf all <lesson>`."],
}


def write(lesson, plan: dict, out_dir: Path) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    modes = sorted({l.voice for l in lesson.lines})
    md = [f"# Recording script — {lesson.title}", "",
          f"Lesson `{lesson.id}` · target **{lesson.target}** · voice modes: {', '.join(modes)}", ""]
    for m in ("own", "camera"):
        if m in modes:
            md += [f"## How to record ({m})", ""] + [f"* {x}" for x in HOW[m]] + [""]
    tele, rows = [], []
    for sc in lesson.scenes:
        ps = next(s for s in plan["scenes"] if s["id"] == sc.id)
        md += [f"## {sc.id} · {sc.type} · {sc.title}  (voice: {sc.voice}, camera: {sc.camera}, ~{ps['duration']:.0f}s)", ""]
        tele.append(f"—— {sc.id} · {sc.title} ——")
        for l in sc.lines:
            tag = "" if l.voice == sc.voice else f"  _[{l.voice}]_"
            md.append(f"* `{l.id}` {l.text}{tag}")
            tele.append(f"[{l.id}]  {l.text}")
            rows.append({"id": l.id, "scene": sc.id, "voice": l.voice, "text": l.text})
        md.append("")
        tele.append("")
    (out_dir / "recording_script.md").write_text("\n".join(md), encoding="utf-8")
    (out_dir / "teleprompter.txt").write_text("\n".join(tele), encoding="utf-8")
    (out_dir / "teleprompter.html").write_text(teleprompter_html(lesson.title, rows), encoding="utf-8")
    write_json(out_dir / "lines.json", rows)
    return {"script": str(out_dir / "recording_script.md"), "teleprompter": str(out_dir / "teleprompter.html")}


def teleprompter_html(title: str, rows: list[dict]) -> str:
    body = "\n".join(f'<p data-id="{r["id"]}"><span class="id">{r["id"]}</span>{html.escape(r["text"])}</p>' for r in rows)
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>Teleprompter · {html.escape(title)}</title>
<style>
body{{background:#070C18;color:#F3F6FB;font:600 54px/1.45 Inter,-apple-system,sans-serif;margin:0;padding:40vh 12vw}}
p{{margin:0 0 .9em;opacity:.45;transition:opacity .2s}} p.on{{opacity:1}}
.id{{display:block;font:500 18px 'Geist Mono',monospace;color:#2EE8D0;letter-spacing:.06em}}
#hud{{position:fixed;top:0;left:0;right:0;padding:10px 20px;font:500 16px 'Geist Mono',monospace;color:#8A94A7;background:#040B1Bcc}}
#mark{{position:fixed;top:38vh;left:0;width:8px;height:80px;background:#2EE8D0}}
body.mirror{{transform:scaleX(-1)}}
</style></head><body><div id="hud">SPACE play/pause · ↑/↓ speed · ←/→ line · M mirror · speed <b id="sp">40</b></div><div id="mark"></div>
{body}
<script>
let run=false,sp=40,last=performance.now();const ps=[...document.querySelectorAll('p')];
function tick(t){{if(run)window.scrollBy(0,sp*(t-last)/1000);last=t;
 const y=innerHeight*.4;ps.forEach(p=>{{const r=p.getBoundingClientRect();p.classList.toggle('on',r.top<y+60&&r.bottom>y-20)}});requestAnimationFrame(tick)}}
requestAnimationFrame(tick);
addEventListener('keydown',e=>{{if(e.code==='Space'){{run=!run;e.preventDefault()}}
 if(e.key==='ArrowUp')sp+=8;if(e.key==='ArrowDown')sp=Math.max(0,sp-8);
 if(e.key==='ArrowRight'||e.key==='ArrowLeft'){{const y=innerHeight*.4;let i=ps.findIndex(p=>p.getBoundingClientRect().bottom>y);
  i=Math.max(0,Math.min(ps.length-1,i+(e.key==='ArrowRight'?1:-1)));scrollTo(0,ps[i].offsetTop-y)}}
 if(e.key==='m')document.body.classList.toggle('mirror');document.getElementById('sp').textContent=sp}});
</script></body></html>"""


def pickup_list(lesson, review: dict, out: Path) -> Path | None:
    ids = review.get("pickups") or []
    if not ids:
        return None
    by = {l.id: l for l in lesson.lines}
    out.write_text("# Pickups to re-record\n\nSave each as `voice/pickups/<id>.wav`.\n\n" +
                   "\n".join(f"* `{i}` {by[i].text}" for i in ids if i in by), encoding="utf-8")
    return out
