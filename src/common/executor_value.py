"""Executor shape judgement sole authority (executor-check 20261226).

The kernel ActionExecutor is the last gate before a capability really
runs.  A wrong shape reading there is fail-open in the worst places:
an executor returning ``{"success": "false"}`` bool()-read as a
successful action, a garbage scope raising out of ``execute()``
instead of an honest failed result, non-mapping inputs handed to the
capability anyway, ``agent_claimed="false"`` truthy-flagging
attribution, and timeout garbage crashing or reading as 1 second.
This module only judges shapes, fail-closed, delegating label/bool
judgement to ``catalog_value``/``policy_value``: containers are never
str()-ified into repr identities and only the true boolean ``True``
reports success.  Scope/ledger/attribution policy stays with the
execution kernel.
"""
from __future__ import annotations

import copy
from typing import Any, Dict, Optional

from .catalog_value import label_or_empty, label_or_none
from .policy_value import strict_bool, strict_int, true_bool

MAX_LABEL = 200
MAX_ERROR = 2000
SCOPES = ("L0", "L1", "L2", "L3", "L4", "L5", "L6", "L7")
DEFAULT_TIMEOUT = 300
MAX_TIMEOUT = 86400
MAX_ATTEMPT = 10000


def executor_label_or_none(value: Any) -> Optional[str]:
    """Action/task/capability/agent id shape or None (never repr)."""
    return label_or_none(value, MAX_LABEL)


def executor_label_or_empty(value: Any) -> str:
    """Read-surface label: garbage reads empty, never repr."""
    return label_or_empty(value, MAX_LABEL)


def optional_label_or_none(value: Any) -> Optional[str]:
    """Absent (None/empty) reads None; garbage label is the sentinel
    ``False`` so callers can refuse instead of silently dropping it."""
    if value is None:
        return None
    if isinstance(value, str) and not value.strip():
        return None
    label = executor_label_or_none(value)
    return label if label is not None else False  # type: ignore[return-value]


def scope_or_none(value: Any) -> Optional[str]:
    """Capability scope L0-L7 (enum value or exact string) or None."""
    text = getattr(value, "value", value)
    if isinstance(text, str) and text.strip() in SCOPES:
        return text.strip()
    return None


def timeout_or_none(value: Any) -> Optional[int]:
    """Action timeout seconds.

    Absent/0 keeps the historical default; a true int in
    [1, MAX_TIMEOUT] passes; bool/str/float/negative/huge is garbage
    (None), never int()-truncated or read as 1 second.
    """
    if value is None or value == 0 and not isinstance(value, bool):
        return DEFAULT_TIMEOUT
    number = strict_int(value)
    if number is None or not 1 <= number <= MAX_TIMEOUT:
        return None
    return number


def inputs_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Capability inputs: a str-keyed mapping, deep-copied.

    The copy breaks the live alias so an executor mutating its inputs
    cannot rewrite the caller's action (and vice versa mid-flight).
    Content size is not capped here: file-write payloads are legitimately
    large; shape, not size, is this gate.
    """
    if not isinstance(value, dict):
        return None
    if any(not isinstance(k, str) for k in value):
        return None
    try:
        return copy.deepcopy(value)
    except Exception:
        return None


def action_shape_or_none(action: Any) -> Optional[Dict[str, Any]]:
    """Judged Action fields or None when any shape is garbage.

    Refusing here means the capability never runs on a shape nobody
    can attribute, scope-check or time out honestly.
    """
    if action is None:
        return None
    fields: Dict[str, Any] = {}
    for name in ("id", "task_id", "capability_id",
                 "capability_namespace", "correlation_id"):
        label = executor_label_or_none(getattr(action, name, None))
        if label is None:
            return None
        fields[name] = label
    scope = scope_or_none(getattr(action, "scope", None))
    if scope is None:
        return None
    fields["scope"] = scope
    inputs = inputs_or_none(getattr(action, "inputs", None))
    if inputs is None:
        return None
    fields["inputs"] = inputs
    timeout = timeout_or_none(getattr(action, "timeout_seconds", None))
    if timeout is None:
        return None
    fields["timeout_seconds"] = timeout
    claimed = strict_bool(getattr(action, "agent_claimed", False), False)
    if claimed is None:
        return None
    fields["agent_claimed"] = claimed
    for name in ("assigned_agent", "execution_id", "avatar_agent_id"):
        label = optional_label_or_none(getattr(action, name, None))
        if label is False:
            return None
        fields[name] = label
    return fields


def success_verdict(value: Any) -> Optional[bool]:
    """Executor success verdict: only true True/False judge; anything
    else (``"false"``, 1, a list) is unconfirmed, never bool()-read."""
    if isinstance(value, bool):
        return value
    return None


def error_text_or_none(value: Any) -> Optional[str]:
    """Bounded error text; containers read None, never repr."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None
    return text[:MAX_ERROR]


def error_code_or_none(value: Any) -> Optional[str]:
    """Structured error code label or None (never repr)."""
    return executor_label_or_none(value)


def attempt_or_zero(value: Any) -> int:
    """Idempotency attempt counter: true int in range, else 0."""
    number = strict_int(value)
    if number is None or not 0 <= number <= MAX_ATTEMPT:
        return 0
    return number


def non_negative_int_or_zero(value: Any) -> int:
    """Duration/retry read surface: true non-negative int or 0."""
    number = strict_int(value)
    if number is None or number < 0:
        return 0
    return number


def retryable_or_none(value: Any) -> Optional[bool]:
    """Retryable flag: true bool passes, absent/garbage reads None."""
    return value if isinstance(value, bool) else None


def flag_or_false(value: Any) -> bool:
    """Only the true boolean True is on."""
    return true_bool(value)


# --- execution-check residual faces (2026-12-27) ---------------------
# Ledger gate / attribution / result text / Goal-Task-Plan shapes.
# Same rule as above: garbage never bool()-reads as on, a bare string
# is one entry (never its characters / a substring claim), containers
# never repr-ride, secret-named keys never ride stored shapes.

import math as _math
from datetime import datetime as _datetime

from .log_value import judged_jsonable as _judged_jsonable
from .redaction import contains_secret as _contains_secret
from .redaction import redact_text as _redact_text_raw

MAX_TEXT = 20000
MAX_NAME = 500
MAX_DESCRIPTION = 10000
MAX_ENTRIES = 10000


def _redact_text(text: str) -> str:
    """Redact only secret-shaped text; benign text stays verbatim.

    redact_text normalises full-width punctuation and masks emails --
    right for diagnostics, wrong for a user-visible task result
    ("三条要点：" must not become "三条要点:").
    """
    return _redact_text_raw(text) if _contains_secret(text) else text


def bounded_text_or_empty(value: Any, cap: int = MAX_TEXT) -> str:
    """Bounded exact text; containers/evil hooks read empty."""
    if not isinstance(value, str):
        return ""
    return str.__getitem__(value, slice(cap))


def redacted_text_or_empty(value: Any, cap: int = MAX_ERROR) -> str:
    """Bounded redacted text for error/feedback read surfaces."""
    text = bounded_text_or_empty(value, cap * 4).strip()
    if not text:
        return ""
    return _redact_text(text)[:cap]


def clean_mapping_or_empty(value: Any) -> Dict[str, Any]:
    """Stored metadata/details: secret keys drop, shapes bounded."""
    if not isinstance(value, dict):
        return {}
    cleaned = _judged_jsonable(value, _redact_text)
    return cleaned if isinstance(cleaned, dict) else {}


def clean_value_or_none(value: Any) -> Any:
    """Replay/result payload: secret keys drop, garbage reads None."""
    return _judged_jsonable(value, _redact_text)


def label_list_or_empty(value: Any) -> list:
    """Dependency/id list: a bare string is ONE entry, never split."""
    if isinstance(value, str):
        label = executor_label_or_none(value)
        return [label] if label else []
    if not isinstance(value, (list, tuple, set, frozenset)):
        return []
    out: list = []
    for item in list(value)[:MAX_ENTRIES]:
        label = executor_label_or_none(item)
        if label and label not in out:
            out.append(label)
    return out


def label_set_or_empty(value: Any) -> set:
    return set(label_list_or_empty(value))


def enum_or_default(value: Any, enum_cls: Any, default: Any) -> Any:
    """Exact enum member or exact value text; garbage reads default.

    A stored ``"completed"`` is a real status; ``"bogus"``/containers
    must never read as a finished/verified state, so callers pass the
    fail-closed member (pending/draft/unverified) as ``default``.
    """
    if isinstance(value, enum_cls):
        return value
    if isinstance(value, str):
        text = str.__getitem__(value, slice(64)).strip()
        for member in enum_cls:
            if member.value == text:
                return member
    return default


def score_or_zero(value: Any) -> float:
    """Verification score: finite number clamped to [0, 1], else 0."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0.0
    number = float.__float__(value) if isinstance(value, float) else float(value)
    if not _math.isfinite(number):
        return 0.0
    return min(1.0, max(0.0, number))


def datetime_or_none(value: Any) -> Optional[_datetime]:
    return value if isinstance(value, _datetime) else None


def finite_float_or_none(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float.__float__(value) if isinstance(value, float) else float(value)
    return number if _math.isfinite(number) else None


def bounded_count_or_default(value: Any, default: int,
                             low: int, high: int) -> int:
    number = strict_int(value)
    if number is None or not low <= number <= high:
        return default
    return number


# --- executor-check-b residual faces (2026-12-27) -------------------
# Injected executor/journal/resolver shapes, claim verdict, raw
# output judgement, replay verdict, artifact proof. A truthy garbage
# journal must never read as a wired ledger (hard side effects ran
# with journal=object() when no execution_id meant no claim call),
# an evil dict subclass must never forge success via get(), and raw
# executor output never rides secret/unbounded/spoofed into results.

MAX_ARTIFACT_PATH = 4096
_JOURNAL_METHODS = (
    "claim_idempotency", "idempotent_result",
    "remember_idempotent_result", "release_idempotency",
)
_FAILURE_STATUSES = frozenset({
    "failed", "failure", "error", "timeout", "timed_out",
    "unconfirmed", "unwired", "simulated", "refused", "cancelled",
})
_SUCCESS_STATUSES = frozenset({
    "executed", "success", "succeeded", "ok", "completed", "done",
})


def callable_or_none(value: Any) -> Any:
    """Injected executor/resolver: callable or None (unwired).

    A non-callable injection must read as not wired, never as a
    present executor that only fails when invoked.
    """
    try:
        return value if callable(value) else None
    except Exception:
        return None


def journal_or_none(value: Any) -> Any:
    """Idempotency journal: full ledger interface or None.

    Presence alone proves nothing: ``journal=object()`` / ``"false"``
    satisfied the ledger gate, and with no execution_id (hence no
    claim call to crash on) a hard side effect executed with no
    ledger at all. All four ledger methods must be callable; evil
    property hooks read as no journal.
    """
    if value is None:
        return None
    try:
        for name in _JOURNAL_METHODS:
            if not callable(getattr(value, name, None)):
                return None
    except Exception:
        return None
    return value


def claim_verdict(value: Any) -> Optional[bool]:
    """Journal claim verdict: only true True/False judge.

    ``"false"``/1/a list from a broken journal must never read as
    "claimed, execute the side effect".
    """
    return value if isinstance(value, bool) else None


def judged_output_or_empty(value: Any) -> Dict[str, Any]:
    """Raw executor dict output: cleaned mapping, evil-proof.

    Secret keys drop, secret-shaped text redacts, strings/items
    bound, non-token keys drop, and subclass hooks never run
    (judged_jsonable reads via unbound base-class access), so an
    evil dict cannot forge ``success`` through ``get()``.
    """
    return clean_mapping_or_empty(value)


def reconcile_output_status(output: Dict[str, Any], ok: bool) -> Dict[str, Any]:
    """Output status/executed must not contradict the verdict.

    An executor reporting success with ``status="failed"`` /
    ``executed=False`` (or failure dressed as executed) leaves
    consumers two opposite answers; the judged verdict wins.
    Custom statuses that do not contradict it are kept.
    """
    output["executed"] = bool(ok)
    status = output.get("status")
    text = status.strip().lower() if isinstance(status, str) else ""
    if ok and text in _FAILURE_STATUSES:
        output["status"] = "executed"
    elif not ok and text in _SUCCESS_STATUSES:
        output["status"] = "failed"
    elif not text:
        output["status"] = "executed" if ok else "failed"
    return output


def artifact_path_or_none(value: Any) -> Optional[str]:
    """Declared artifact path: bounded exact text, no controls."""
    if not isinstance(value, str):
        return None
    text = str.__getitem__(value, slice(MAX_ARTIFACT_PATH + 1))
    if not text or len(text) > MAX_ARTIFACT_PATH:
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        return None
    return text
