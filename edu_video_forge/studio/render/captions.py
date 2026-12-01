"""SRT captions from the narration timeline (line timing is exact; words inside a line are spread by length)."""
from __future__ import annotations

import re
import textwrap
from pathlib import Path

from ..util import fmt_ts

MAX_CHARS = 42      # per caption row (YouTube/Udemy friendly)
MAX_ROWS = 2


def chunks(text: str, limit: int = MAX_CHARS * MAX_ROWS) -> list[str]:
    parts = re.split(r"(?<=[,.;:!?])\s+", text)
    out, cur = [], ""
    for p in parts:
        if len(cur) + len(p) + 1 <= limit:
            cur = (cur + " " + p).strip()
        else:
            if cur:
                out.append(cur)
            while len(p) > limit:
                cut = p.rfind(" ", 0, limit)
                cut = cut if cut > 0 else limit
                out.append(p[:cut])
                p = p[cut:].strip()
            cur = p
    if cur:
        out.append(cur)
    return out


def cues(plan: dict) -> list[dict]:
    res = []
    for ln in plan["lines"]:
        cs = chunks(ln["text"])
        total = sum(len(c) for c in cs) or 1
        t = ln["start"]
        span = ln["end"] - ln["start"]
        for c in cs:
            d = span * len(c) / total
            res.append({"start": round(t, 3), "end": round(t + d, 3), "text": c})
            t += d
    return res


def write_srt(plan: dict, out: Path) -> Path:
    rows = []
    for i, c in enumerate(cues(plan), 1):
        body = "\n".join(textwrap.wrap(c["text"], MAX_CHARS)[:MAX_ROWS + 1])
        rows.append(f"{i}\n{fmt_ts(c['start'], True)} --> {fmt_ts(c['end'], True)}\n{body}\n")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(rows), encoding="utf-8")
    return out
