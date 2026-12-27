"""Simulation shape judgement sole authority (simulation-check 20261226).

Scenario/causal/twin batches judged the Monte-Carlo core, gateway
models and twin rows; the simulated-provider surfaces still read
shapes raw: bare-string messages crashed per character, container
content/prompt crashed on ``split``, embedding dimension
``True``/negative/string read 1/0/crash, embeddings returned one
vector regardless of text count, and the mock provider claimed
every capability and ``healthy`` with unlabelled fabricated
payloads.  This module only judges shapes, fail-closed.
"""
from __future__ import annotations

import math
from typing import Any, List, Optional

MAX_MESSAGES = 256
MAX_TEXTS = 256
MAX_TEXT = 100_000
MAX_DIMENSION = 8192
CAPABILITIES = frozenset({"chat", "generate", "embeddings", "streaming"})


def text_or_none(value: Any) -> Optional[str]:
    if not isinstance(value, str) or len(value) > MAX_TEXT:
        return None
    return value


def last_content_or_none(messages: Any) -> Optional[str]:
    """Last message content, or None for any garbage shape."""
    if not isinstance(messages, (list, tuple)) or not messages:
        return None
    if len(messages) > MAX_MESSAGES:
        return None
    last = messages[-1]
    if not isinstance(last, dict):
        return None
    return text_or_none(last.get("content", ""))


def prompt_or_none(value: Any) -> Optional[str]:
    return text_or_none(value)


def texts_or_none(value: Any) -> Optional[List[str]]:
    if not isinstance(value, (list, tuple)) or not value:
        return None
    if len(value) > MAX_TEXTS:
        return None
    out = []
    for item in value:
        clean = text_or_none(item)
        if clean is None:
            return None
        out.append(clean)
    return out


def dimension_or_none(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if value < 1 or value > MAX_DIMENSION:
        return None
    return value


def temperature_ok(value: Any) -> bool:
    return (not isinstance(value, bool)
            and isinstance(value, (int, float))
            and math.isfinite(value) and 0 <= value <= 2)


def max_tokens_ok(value: Any) -> bool:
    return value is None or (
        not isinstance(value, bool) and isinstance(value, int)
        and 1 <= value <= 1_000_000)


def capability_ok(value: Any) -> bool:
    return isinstance(value, str) and value in CAPABILITIES
