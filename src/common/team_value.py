"""Team reconcile shape judgement (team-check 2026-12-27).

Single authority for team-task reconcile adapter shapes.  Legacy
rows are read fail-closed: ``apply='false'`` was truthy and really
applied, ``human_hold='false'`` read as manual override, garbage
records/pages/sample limits crashed the whole reconcile, and
container titles/space ids were str()-repr'd (secret-riding).
Flags only accept canonical True/1; text is bounded single-line.
"""
from __future__ import annotations

from typing import Any

MAX_ID = 200
MAX_TEXT = 500
MAX_ARTIFACTS = 200


def team_flag(value: Any) -> bool:
    return value is True or (type(value) is int and value == 1)


def team_sample_limit(value: Any) -> int:
    if type(value) is not int:
        return 20
    return max(0, min(1000, value))


def team_text(value: Any, limit: int = MAX_TEXT) -> str:
    if not isinstance(value, str):
        return ""
    text = value.strip()
    if len(text) > limit or any(ord(c) < 32 or ord(c) == 127 for c in text):
        return ""
    return text


def team_id(value: Any) -> str:
    text = team_text(value, MAX_ID)
    if not text or any(c.isspace() for c in text):
        return ""
    return text


def team_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def team_artifacts(value: Any) -> list[str]:
    if not isinstance(value, (list, tuple)):
        return []
    out = []
    for item in value[:MAX_ARTIFACTS]:
        text = team_text(item)
        if text:
            out.append(text)
    return out


def team_total(value: Any, fallback: int) -> int:
    if type(value) is not int or value < 0:
        return fallback
    return min(value, 10**9)


def judged_team_space(value: Any):
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_team_method(value: Any, methods: Any):
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_team_params(value: Any):
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def team_error_parts(error: Any) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "team summary core refused"
    return parts
