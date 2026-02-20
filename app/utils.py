from __future__ import annotations

import json
import shlex
from typing import Any


def pretty_json(text: str) -> str:
    try:
        obj = json.loads(text)
        return json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False)
    except Exception:
        return text


def make_replay_curl(*, url: str, method: str, content_type: str | None, body_text: str | None) -> str:
    parts: list[str] = ["curl", "-X", method, url]
    if content_type:
        parts += ["-H", f"content-type: {content_type}"]
    if body_text:
        parts += ["--data-raw", body_text]
    return " \\\n  ".join(shlex.quote(p) for p in parts)


def pick_content_type(headers: dict[str, Any]) -> str | None:
    for k, v in headers.items():
        if k.lower() == "content-type":
            return str(v)
    return None
