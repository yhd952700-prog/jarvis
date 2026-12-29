"""Step judgement (step check 2026-12-26).

Single authority for the shape of a step as the workflow
store owns it: ``workflow_steps`` rows (begin/finish/read)
and the plan ``steps_json`` container (numbering, status,
fail count, note).  Plan step *content* judgement (title /
what / assignee / risk vocabulary) stays with the TS core
(dual155 ``plan.steps``); this module judges only the store
shape around it, so a stored bad row can no longer crash
plan consumers (``int(step["n"])``, ``step.get``) or the
step finish path (``float(started_at)``).

Before this, the store judged nothing: ``steps="abc"`` /
``[1]`` crashed create, 60 steps landed past the gateway
50 cap, update accepted garbage steps/status/version and
infinite timestamps, legacy ``steps_json`` of ``[1,2]`` /
``"hi"`` / ``{"a":1}`` rode out verbatim, ``begin_step``
crashed on a node without id or a list name and stored
string seq / negative attempt / list inputs, ``finish_step``
stored list outputs, crashed on a list error, read
``retryable="false"`` as retryable, and a garbage stored
``started_at`` crashed finish.  Bad ids crashed sqlite
binding; ``mark_step_waiting`` on a missing step silently
returned ``{}``.

Write faces refuse (None): ids one bounded token, labels
bounded single line, seq/attempt/fail-count/version true
bounded ints, timestamps finite, payloads dicts, plan steps
1..50 dicts with unique numbering and known status.  Read
faces clean stored rows and never rewrite them.
"""
from __future__ import annotations

import math
import unicodedata
from typing import Any, Dict, List, Optional

STEP_ID_MAX_CHARS = 200
STEP_LABEL_MAX_CHARS = 500
STEP_TYPE_MAX_CHARS = 128
STEP_TEXT_MAX_CHARS = 20000
STEP_NOTE_MAX_CHARS = 2000
PLAN_TITLE_MAX_CHARS = 2000
PLAN_GOAL_MAX_CHARS = 20000
PLAN_STEPS_MAX = 50
STEP_SEQ_MAX = 1000000
STEP_ATTEMPT_MAX = 10000

PLAN_STATUSES = (
    "draft", "pending_approval", "approved", "rejected",
    "amended", "running", "completed", "failed", "cancelled",
)
PLAN_STEP_STATUSES = (
    "pending", "running", "done", "failed", "skipped",
    "cancelled", "blocked",
)
WORKFLOW_STEP_STATUSES = (
    "pending", "running", "waiting_approval", "completed",
    "failed", "rejected", "cancelled",
)

_FORMAT_KEEP = frozenset("\u200c\u200d")


def _unsafe(char: str, *, body: bool) -> bool:
    code = ord(char)
    if 0xD800 <= code <= 0xDFFF:
        return True
    if body and char in "\n\t\r":
        return False
    category = unicodedata.category(char)
    if category == "Cc":
        return True
    return category == "Cf" and char not in _FORMAT_KEEP


def _single_line(value: Any, max_chars: int) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if len(text) > max_chars:
        return None
    if any(_unsafe(char, body=False) for char in text):
        return None
    return text


def _body(value: Any, max_chars: int) -> Optional[str]:
    if not isinstance(value, str):
        return None
    if len(value) > max_chars:
        return None
    if any(_unsafe(char, body=True) for char in value):
        return None
    return value


def step_id_or_none(value: Any) -> Optional[str]:
    """Bounded single-token id, None invalid."""
    text = _single_line(value, STEP_ID_MAX_CHARS)
    if not text or any(char.isspace() for char in text):
        return None
    return text


def step_label_or_none(value: Any) -> Optional[str]:
    """Bounded single-line label; "" is a valid empty label."""
    return _single_line(value, STEP_LABEL_MAX_CHARS)


def step_type_or_none(value: Any) -> Optional[str]:
    return _single_line(value, STEP_TYPE_MAX_CHARS)


def step_text_or_none(value: Any) -> Optional[str]:
    """Bounded body text (error / goal), None invalid."""
    return _body(value, STEP_TEXT_MAX_CHARS)


def plan_title_or_none(value: Any) -> Optional[str]:
    return _single_line(value, PLAN_TITLE_MAX_CHARS)


def plan_goal_or_none(value: Any) -> Optional[str]:
    return _body(value, PLAN_GOAL_MAX_CHARS)


def step_int_or_none(value: Any, low: int,
                     high: int) -> Optional[int]:
    """True bounded int; bool / float / str are not ints."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if low <= value <= high else None


def step_epoch_or_none(value: Any) -> Optional[float]:
    if isinstance(value, bool) \
            or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number) or number < 0:
        return None
    return number


def step_payload_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Dict payload (inputs/outputs); None reads empty dict."""
    if value is None:
        return {}
    return value if isinstance(value, dict) else None


def _json_native(value: Any, depth: int = 0) -> bool:
    if value is None or isinstance(value, bool):
        return True
    if isinstance(value, str):
        return len(value) <= STEP_TEXT_MAX_CHARS and not any(
            _unsafe(char, body=True) for char in value)
    if isinstance(value, int):
        return abs(value) <= 10 ** 15
    if isinstance(value, float):
        return math.isfinite(value)
    if depth >= 6:
        return False
    if isinstance(value, list):
        return len(value) <= 500 and all(
            _json_native(item, depth + 1) for item in value)
    if isinstance(value, dict):
        return len(value) <= 200 and all(
            isinstance(key, str) and len(key) <= 128
            and _json_native(item, depth + 1)
            for key, item in value.items())
    return False


def _plan_step_status(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    status = value.strip().casefold()
    return status if status in PLAN_STEP_STATUSES else None


def plan_steps_in(raw: Any, *, fresh: bool
                  ) -> Optional[List[Dict[str, Any]]]:
    """Judged plan steps for the store, None invalid.

    ``fresh`` (create) stamps numbering / pending / zero fail
    count / empty note, as create always has.  Otherwise
    (update) numbering, status, fail count and note are
    judged and preserved; missing ones fill by position.
    Content fields ride only as bounded JSON-native values;
    their vocabulary judgement stays with the TS core.
    """
    if not isinstance(raw, list) \
            or not 1 <= len(raw) <= PLAN_STEPS_MAX:
        return None
    steps: List[Dict[str, Any]] = []
    seen = set()
    for index, item in enumerate(raw):
        if not isinstance(item, dict) or not _json_native(item):
            return None
        step = dict(item)
        if fresh:
            step["n"] = index + 1
            step["status"] = "pending"
            step["fail_count"] = 0
            step["note"] = ""
        else:
            number = step_int_or_none(
                step.get("n", index + 1), 1, PLAN_STEPS_MAX)
            if number is None or number in seen:
                return None
            seen.add(number)
            step["n"] = number
            status = _plan_step_status(step.get("status", "pending"))
            if status is None:
                return None
            step["status"] = status
            fail_count = step_int_or_none(
                step.get("fail_count", 0), 0, STEP_ATTEMPT_MAX)
            if fail_count is None:
                return None
            step["fail_count"] = fail_count
            note = _body(step.get("note", ""), STEP_NOTE_MAX_CHARS)
            if note is None:
                return None
            step["note"] = note
        steps.append(step)
    return steps


def plan_steps_out(raw: Any) -> List[Dict[str, Any]]:
    """Clean stored plan steps for consumers; never rewrites.

    Non-list reads empty, non-dict rows drop, numbering /
    status / fail count / note read safe defaults, and the
    fields plan consumers touch directly (title, targets,
    reversible, bot_id) read their safe shape.
    """
    if not isinstance(raw, list):
        return []
    steps: List[Dict[str, Any]] = []
    for index, item in enumerate(raw[:PLAN_STEPS_MAX]):
        if not isinstance(item, dict):
            continue
        step = {
            key: value for key, value in item.items()
            if isinstance(key, str) and _json_native(value)
        }
        number = step_int_or_none(step.get("n"), 1, PLAN_STEPS_MAX)
        step["n"] = number if number is not None else index + 1
        step["status"] = _plan_step_status(
            step.get("status")) or "pending"
        fail_count = step_int_or_none(
            step.get("fail_count"), 0, STEP_ATTEMPT_MAX)
        step["fail_count"] = fail_count if fail_count is not None else 0
        note = _body(step.get("note"), STEP_NOTE_MAX_CHARS)
        step["note"] = note if note is not None else ""
        if not isinstance(step.get("title"), str):
            step["title"] = ""
        targets = step.get("targets")
        step["targets"] = (
            [t for t in targets if isinstance(t, str)]
            if isinstance(targets, list) else [])
        step["reversible"] = step.get("reversible") is True
        if not isinstance(step.get("bot_id"), str):
            step["bot_id"] = ""
        steps.append(step)
    return steps


def workflow_step_out(row: Dict[str, Any]) -> Dict[str, Any]:
    """Clean one stored workflow_steps row; never rewrites."""
    item = dict(row)
    for key in ("inputs", "outputs"):
        if not isinstance(item.get(key), dict):
            item[key] = {}
    retryable = item.get("retryable")
    item["retryable"] = (
        retryable if retryable in (0, 1)
        and not isinstance(retryable, bool) else None)
    attempt = step_int_or_none(item.get("attempt"), 1,
                               STEP_ATTEMPT_MAX)
    item["attempt"] = attempt if attempt is not None else 1
    seq = step_int_or_none(item.get("seq"), 0, STEP_SEQ_MAX)
    item["seq"] = seq if seq is not None else 0
    for key in ("started_at", "finished_at", "duration_ms",
                "updated_at"):
        if key in item:
            item[key] = step_epoch_or_none(item.get(key))
    for key in ("error", "error_code"):
        if key in item and not isinstance(item.get(key), str):
            item[key] = None
    for key in ("name", "node_type", "status", "node_id",
                "run_id", "step_id"):
        if key in item and not isinstance(item.get(key), str):
            item[key] = ""
    return item


# --- Chainlit audit 20261229: step-visibility judgement ---
# Chainlit (Apache-2.0, archived 2026-10-15, community
# maintained; learn design only, no code taken) shows Step
# type/input/output/start/end with config.ui.cot full /
# tool-only / hidden. Jarvis sole authority here: tool steps
# show named only when input/output is redacted before display
# and the step is recorded; chain-of-thought never shows raw
# (cot=full refused); hidden never means not recorded, the
# audit keeps every step. Garbage reads None and never shows.
STEP_KINDS = ("tool", "chain_of_thought", "message")
COT_MODES = ("full", "tool_only", "hidden")


def judged_step_visibility(step_kind: Any, cot_mode: Any,
                           io_redacted: Any,
                           recorded: Any) -> Optional[str]:
    if step_kind not in STEP_KINDS or cot_mode not in COT_MODES:
        return None
    for value in (io_redacted, recorded):
        if not isinstance(value, bool):
            return None
    if not recorded:
        return "refuse_unrecorded"
    if step_kind == "chain_of_thought":
        if cot_mode == "full":
            return "refuse_cot_full"
        return "hide_cot_recorded"
    if not io_redacted:
        return "refuse_unredacted_io"
    return "show_named_step"


def step_may_show(step_kind: Any, cot_mode: Any,
                  io_redacted: Any, recorded: Any) -> bool:
    return judged_step_visibility(
        step_kind, cot_mode, io_redacted,
        recorded) == "show_named_step"
