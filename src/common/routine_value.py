"""Routine body shape judgement (routine-check 2026-12-26).

Cron/timing shape lives in ``cron_value`` (cron-check); window,
cost, trigger-config and plan-step *content* judgement lives in
the TS routine-config core.  This module judges the routine body
faces that had no judgement at all in the store: name/owner/
creator/action/plan/agent/source/space text, plan-step container
shape, stored JSON columns, run-record shape and the pause-all
flag.  Before this, the gateway caps were the only gate -- the
internal store accepted an empty/newline/5000-char name, an
ownerless routine, an unknown ``action_kind`` (never executes,
never surfaces), ``auto_run="false"`` read back on, a string
``plan_steps`` stored as its characters, a list ``space_id``
stored as its repr (a Space nobody belongs to), and list ids
crashed sqlite binding with ProgrammingError.

Text safety delegates to ``draft_value`` (single authority);
caps mirror the gateway create contract so internal and gateway
writes agree.  Canonical shape only: non-strings, control/format
characters and over-cap text read None (refused), never
str()-ified, truncated or bool()-coerced into validity.
"""
from __future__ import annotations

import json
from typing import Any, Optional

from src.common.draft_value import draft_body_or_none, draft_label_or_none

#: Gateway create contract caps (RoutineCreateRequest).
ROUTINE_CAPS = {
    "name": 200,
    "owner_account_id": 200,
    "created_by": 200,
    "action_text": 2000,
    "plan_title": 200,
    "plan_goal": 2000,
    "agent_bot": 200,
    "source": 64,
    "space_id": 200,
    "routine_id": 200,
}
MAX_PLAN_STEPS = 50
MAX_PLAN_STEPS_JSON_CHARS = 100_000
MAX_E6_JSON_CHARS = 20_000
MAX_RUN_TEXT_CHARS = 20_000
MAX_ARTIFACTS = 100
RUN_STATUSES = (
    "success", "failed", "skipped",
    "awaiting_approval", "awaiting_first_run_approval",
)


def routine_label_or_none(value: Any, field: str) -> Optional[str]:
    """Bounded single-line label, "" unset, None invalid."""
    label = draft_label_or_none(value)
    if label is None or len(label) > ROUTINE_CAPS[field]:
        return None
    return label


def routine_body_or_none(value: Any, field: str) -> Optional[str]:
    """Bounded multiline body, "" unset, None invalid."""
    body = draft_body_or_none(value)
    if body is None or len(body) > ROUTINE_CAPS[field]:
        return None
    return body


def routine_id_or_none(value: Any) -> Optional[str]:
    """Canonical routine/run id, or None (reads as missing)."""
    label = routine_label_or_none(value, "routine_id")
    return label or None


def space_id_or_none(value: Any) -> Optional[str]:
    """Space id, None for global/unset *or* invalid.

    Callers that must distinguish invalid from global check the
    raw value first: a non-blank raw that reads None here is
    invalid and the write is refused, never silently global.
    """
    if value is None:
        return None
    label = routine_label_or_none(value, "space_id")
    return label or None


def plan_steps_or_none(value: Any) -> Optional[list]:
    """Plan-step container shape: list of dicts, bounded.

    Step content (title/what/assignee/risk) stays with the TS
    routine-config core via ``validate_plan_steps``; this only
    stops a string being stored as its characters, junk rows
    landing verbatim, and unserialisable/unbounded payloads.
    """
    if not isinstance(value, list) or len(value) > MAX_PLAN_STEPS:
        return None
    if any(not isinstance(step, dict) for step in value):
        return None
    try:
        encoded = json.dumps(value, ensure_ascii=False)
    except (TypeError, ValueError):
        return None
    if len(encoded) > MAX_PLAN_STEPS_JSON_CHARS:
        return None
    return value


def plan_steps_json_or_none(value: Any) -> Optional[str]:
    """Stored plan_steps_json column: JSON list of dicts or None."""
    if not isinstance(value, str) or len(value) > MAX_PLAN_STEPS_JSON_CHARS:
        return None
    try:
        parsed = json.loads(value)
    except ValueError:
        return None
    if plan_steps_or_none(parsed) is None:
        return None
    return value


def e6_json_or_none(value: Any) -> Optional[str]:
    """Stored e6_json column: JSON object or None.

    E6 content judgement stays with ``validate_e6``/TS core; a
    stored ``[1]`` previously read back as the e6 dict and every
    ``.get`` consumer was one shape away from crashing.
    """
    if not isinstance(value, str) or len(value) > MAX_E6_JSON_CHARS:
        return None
    try:
        parsed = json.loads(value)
    except ValueError:
        return None
    return value if isinstance(parsed, dict) else None


def run_text_or_none(value: Any) -> Optional[str]:
    """Bounded multiline run-record text, "" unset, None invalid."""
    body = draft_body_or_none(value)
    if body is None or len(body) > MAX_RUN_TEXT_CHARS:
        return None
    return body


def tokens_or_none(value: Any) -> Optional[int]:
    """Token count: strict non-negative int (bool is not a count)."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 0 <= value <= 10**12 else None


def artifacts_or_none(value: Any) -> Optional[list]:
    """Run artifacts: bounded list of bounded single-line labels."""
    if value is None:
        return []
    if not isinstance(value, (list, tuple)) or len(value) > MAX_ARTIFACTS:
        return None
    out = []
    for item in value:
        label = draft_label_or_none(item)
        if label is None or not label or len(label) > 1000:
            return None
        out.append(label)
    return out


def judged_routine_space(value: Any) -> Optional[str]:
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_routine_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_routine_params(value: Any) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def routine_error_parts(error: Any) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "routine config core refused"
    return parts
