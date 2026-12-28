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
import unicodedata
from typing import Any

__all__ = [
    "MAX_PROMPT_CHARS",
    "prompt_attr",
    "prompt_flag",
    "prompt_mapping",
    "prompt_single_line",
    "prompt_text",
    "prompt_tools",
]

MAX_PROMPT_CHARS = 100000
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def prompt_text(value: Any, limit: int = MAX_PROMPT_CHARS) -> str:
    """Bounded real prompt text only; garbage reads empty.

    Exact str only (subclass strip/split hooks never run);
    bidi/invisible controls and lone surrogates are stripped
    so they cannot ride into model instructions or crash
    downstream encoding. Newline/tab/ZWNJ/ZWJ are kept.
    """
    if type(value) is not str or not value.strip():
        return ""
    if type(limit) is not int or limit <= 0:
        limit = MAX_PROMPT_CHARS
    clean = "".join(
        ch for ch in _CONTROL_RE.sub("", value)
        if ch in "\n\t\u200c\u200d"
        or unicodedata.category(ch) not in ("Cc", "Cf", "Cs", "Zl", "Zp")
    )
    return clean[: min(limit, MAX_PROMPT_CHARS)] if clean.strip() else ""


def prompt_single_line(value: Any, limit: int = 500) -> str:
    """One bounded line; newlines collapse, containers read empty."""
    text = prompt_text(value, limit)
    return " ".join(text.split()) if text else ""


def prompt_flag(value: Any) -> bool:
    """Only real True enables prompt injection."""
    return value is True


def prompt_mapping(value: Any) -> dict:
    """Plain exact dict copy only; evil mappings read empty."""
    return dict(value) if type(value) is dict else {}


def prompt_attr(value: Any, name: str) -> Any:
    """Attribute read that never lets a property hook crash."""
    try:
        return getattr(value, name, None)
    except Exception:  # noqa: BLE001 - evil property fails closed
        return None


def prompt_tools(value: Any) -> list:
    """Bounded exact sequence of named tools; bare text is none.

    Evil list iteration and evil name properties fail closed;
    a tool whose judged name is empty is not a tool line.
    """
    if type(value) not in (list, tuple):
        return []
    tools = []
    for item in value[:1000]:
        if prompt_single_line(prompt_attr(item, "name"), 100):
            tools.append(item)
    return tools
