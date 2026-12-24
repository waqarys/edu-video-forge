"""Parse Markdown or JSON scripts into scene lists."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

_META = re.compile(r"^\*\*(Narration|Title|File|Language|Hook|Kicker):\*\*\s*(.*)$")
_FENCE = re.compile(r"```[^\n`]*\n(.*?)```", re.DOTALL)


def parse_script(path: Path) -> list[dict[str, Any]]:
    text = Path(path).read_text(encoding="utf-8")
    if Path(path).suffix.lower() == ".json":
        import json

        return json.loads(text)

    parts = re.split(r"(?m)^## Scene:\s*", text)
    scenes: list[dict[str, Any]] = []
    for part in parts[1:]:
        header, _, rest = part.partition("\n")
        scene_type = header.strip().lower() or "slides"
        scene: dict[str, Any] = {
            "type": scene_type,
            "narration": "",
            "content": "",
            "title": "",
            "file": "",
            "language": "",
            "kicker": "",
        }
        content_lines: list[str] = []
        for line in rest.splitlines():
            meta = _META.match(line)
            if meta:
                key, value = meta.group(1).lower(), meta.group(2).strip()
                if key == "hook":
                    scene["title"] = scene["title"] or value
                    scene["narration"] = scene["narration"] or value
                elif key == "narration":
                    scene["narration"] = value
                elif key == "title":
                    scene["title"] = value
                elif key == "file":
                    scene["file"] = value
                elif key == "language":
                    scene["language"] = value
                elif key == "kicker":
                    scene["kicker"] = value
                continue
            if line.startswith("**Content:**"):
                continue
            content_lines.append(line)

        raw = "\n".join(content_lines).strip()
        fence_lang = re.search(r"```([^\n`]*)\n", raw)
        if fence_lang and fence_lang.group(1).strip():
            scene["language"] = fence_lang.group(1).strip().lower()
        if scene_type == "diff":
            scene["content"] = _FENCE.sub(lambda m: m.group(1).strip("\n"), raw).strip()
        elif "```" in raw:
            blocks = _FENCE.findall(raw)
            scene["content"] = "\n\n".join(block.strip("\n") for block in blocks).strip() or raw
        else:
            scene["content"] = raw

        if not scene["language"] and scene_type in {"ide", "code", "diff"}:
            scene["language"] = "java"
        scenes.append(scene)

    if scenes:
        return scenes
    return [{"type": "slides", "narration": text[:200], "content": text, "title": "", "file": "", "language": "", "kicker": ""}]
