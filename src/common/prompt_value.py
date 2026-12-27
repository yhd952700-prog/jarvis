"""Prompt judgement sole authority (prompt-check 2026-12-27).

Residual prompt-assembly surfaces took tampered shapes straight
into model instructions: a few-shot block with ``used="false"``
and a container context injected the container repr (secret
fields included) into the system prompt and a non-mapping block
crashed; the tool-prompt builder crashed on a bare-string tool
list and let a newline in a tool name forge extra tool lines
while a container description rode in via f-string repr;
skill-prompt application returned non-text prompts unchanged and
disabled-skill loading stringified container entries. Garbage
now fails closed: only bounded real text enters a prompt, only
real True enables injection, single-line fields cannot forge
lines, nothing echoes.
"""
from __future__ import annotations

import re
from typing import Any, Mapping

__all__ = [
    "MAX_PROMPT_CHARS",
    "prompt_flag",
    "prompt_mapping",
    "prompt_single_line",
    "prompt_text",
    "prompt_tools",
]

MAX_PROMPT_CHARS = 100000
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def prompt_text(value: Any, limit: int = MAX_PROMPT_CHARS) -> str:
    """Bounded real prompt text only; garbage reads empty."""
    if not isinstance(value, str) or not value.strip():
        return ""
    if isinstance(limit, bool) or not isinstance(limit, int) or limit <= 0:
        limit = MAX_PROMPT_CHARS
    return _CONTROL_RE.sub("", value)[: min(limit, MAX_PROMPT_CHARS)]


def prompt_single_line(value: Any, limit: int = 500) -> str:
    """One bounded line; newlines collapse, containers read empty."""
    text = prompt_text(value, limit)
    return " ".join(text.split()) if text else ""


def prompt_flag(value: Any) -> bool:
    """Only real True enables prompt injection."""
    return value is True


def prompt_mapping(value: Any) -> Mapping:
    """Real mapping only; anything else reads empty."""
    return value if isinstance(value, Mapping) else {}


def prompt_tools(value: Any) -> list:
    """Real sequence of tool objects only; bare text is no tools."""
    if isinstance(value, (str, bytes, Mapping)):
        return []
    if not isinstance(value, (list, tuple)):
        return []
    return [item for item in value if hasattr(item, "name")]
