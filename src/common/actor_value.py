"""Actor judgement (actor check 2026-12-27).

Single authority for actor identity on residual faces beyond the
principal surfaces: protected-path human bypass, world-interface
actor kind, dual-engine gate identity, usage grouping names.
Delegates token judgement to ``shell_value``; never str()-ifies
garbage (a ``__str__`` returning "human" must not bypass, a
container repr must not echo or ride into reports/IPC).
"""
from __future__ import annotations

import re
from typing import Any, Optional

from .shell_value import actor_or_none, is_human_actor

_CONTROL = re.compile(r"[\x00-\x1f\x7f]")
WORLD_ACTORS = ("human", "autonomous")


def judged_actor_or_none(value: Any) -> Optional[str]:
    """Bounded single-token actor, or None for garbage."""
    return actor_or_none(value)


def actor_is_human(value: Any) -> bool:
    """Only a real "human" string bypasses; fake __str__ never does."""
    return is_human_actor(value)


def world_actor_or_none(value: Any) -> Optional[str]:
    """World-interface actor kind: exact human/autonomous only."""
    if isinstance(value, str) and value in WORLD_ACTORS:
        return value
    return None


def identity_text_or_empty(value: Any, max_chars: int = 256) -> str:
    """Bounded single-line identity text; garbage reads empty."""
    if not isinstance(value, str):
        return ""
    text = value.strip()
    if not text or len(text) > max_chars or _CONTROL.search(text):
        return ""
    return text
