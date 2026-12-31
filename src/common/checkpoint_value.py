"""Checkpoint shape judgement sole authority (checkpoint-check
2026-12-26, docs/CHECKPOINT-CHECK-20261226.md).

Shape judgement for the batch checkpoint file / output rows and the
audit-chain background checkpointer only. Execution-journal
checkpoint rows stay with journal_value (interval/payload judgement
is delegated there, not duplicated); audit-chain verification
itself stays with its own authority.

Before this, ``CheckpointedBatch(interval=True/1.5)`` was accepted
and ``interval="x"`` crashed with TypeError, a list scope and NaN
lock timeout rode into the checkpoint, a bare-string ``items``
iterated characters as items, a non-JSON work result crashed
mid-run after earlier rows were written with no checkpoint (every
later resume then refused as corrupt), stored output ids were
str()-coerced so ``1`` and ``"1"`` collided, and a checkpoint file
with ``version=True``, a foreign scope and garbage interval/last_id
verified as good. The background checkpointer coerced
``segment_events="5000"/1.9/True/-5`` and ``daemon="false"``,
stats crashed on garbage counts and subtracted negative ones, and
coverage ``rooted_at_genesis="false"`` with negative uncovered
counts read as rooted/complete -- a false green.

Numeric verdicts (positive_int/count/count_clean_zero/
lock_timeout/estimate/payload numbers) live in the TS
core ``checkpoint.value``
(sidecar/src/checkpoint-value-judgement.ts, dual345 A);
this module keeps probes only (kind plus int/float
repr). Item/scope/status text stays local. Core
unavailable: positive/lock/payload refuse, count and
estimate read 0, clean-zero reads False, fail closed.
Former Python numeric verdicts deleted.
"""
from __future__ import annotations

import re
from typing import Any, Optional

from src.common.journal_value import (
    checkpoint_interval_or_none, payload_or_none)

MAX_ITEM_ID_CHARS = 1024
MAX_SCOPE_CHARS = 128
MAX_SEGMENT_EVENTS = 1_000_000
MAX_ROLLING_EVERY_N_TICKS = 1_000_000
MAX_LOCK_TIMEOUT_SECONDS = 7 * 86400.0
MAX_COUNT = 1_000_000_000
MAX_OUTPUT_BYTES = 1024 * 1024 * 1024 * 1024
STATUSES = ("ok", "degraded", "failed")

_SHA256_RE = re.compile(r"[0-9a-f]{64}")


def _fact(value: Any) -> dict:
    """Probe: kind + int/float repr only.

    Only true int/float shapes carry facts (bool,
    str and containers are invalid, as before)."""
    if value is None:
        return {"kind": "none", "int": None, "float": None}
    if isinstance(value, bool):
        return {"kind": "bool", "int": None, "float": None}
    if isinstance(value, int):
        text = str(value)
        int_fact = text if len(text.lstrip("-")) <= 19 else (
            "overflow_neg" if value < 0 else "overflow_pos")
        try:
            float_fact = repr(float(value))
        except OverflowError:
            float_fact = "overflow"
        return {"kind": "int", "int": int_fact,
                "float": float_fact}
    if isinstance(value, float):
        return {"kind": "float", "int": None,
                "float": repr(value)}
    if isinstance(value, str):
        return {"kind": "str", "int": None, "float": None}
    return {"kind": "invalid", "int": None, "float": None}


def _judge(method: str, params: dict):
    from src.dual_engine.checkpoint_value_judgement import judge

    try:
        verdict = judge(method, "global_legacy", params)
    except Exception:
        return None
    if not isinstance(verdict, dict) \
            or verdict.get("ok") is not True:
        return None
    raw = verdict.get("value")
    return raw if isinstance(raw, str) else None


def _single_line(value: Any, cap: int) -> Optional[str]:
    if not isinstance(value, str) or not value.strip() \
            or len(value) > cap:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value):
        return None
    return value


def positive_int_or_none(value: Any, *, high: int) -> Optional[int]:
    """True int in ``1..high``; bool/float/str never coerced.

    Judgement in the TS core; core unavailable reads
    None, fail closed."""
    raw = _judge("positive_int",
                 {"value": _fact(value), "high": _fact(high)})
    return None if raw is None else int(raw)


def count_or_zero(value: Any) -> int:
    """Stored/reported count: garbage or negative reads 0.

    Judgement in the TS core; core unavailable reads 0."""
    raw = _judge("count", {"value": _fact(value)})
    return 0 if raw is None else int(raw)


def count_clean_zero(value: Any) -> bool:
    """Coverage count proves zero only as true 0/None; garbage or
    negative never proves completeness."""
    raw = _judge("count_clean_zero", {"value": _fact(value)})
    return raw == "1"


def item_id_or_none(value: Any) -> Optional[str]:
    """Batch item id: single-line text only (no str() identity)."""
    return _single_line(value, MAX_ITEM_ID_CHARS)


def scope_or_none(value: Any) -> Optional[str]:
    return _single_line(value, MAX_SCOPE_CHARS)


def lock_timeout_or_none(value: Any) -> Optional[float]:
    """Finite lock timeout 0..7 days; judgement in the
    TS core, core unavailable reads None, fail closed."""
    raw = _judge("lock_timeout", {"value": _fact(value)})
    return None if raw is None else float(raw)


def result_or_none(value: Any) -> Optional[dict]:
    """Work result: JSON-native bounded mapping (journal payload)."""
    return payload_or_none(value)


def checkpoint_payload_or_none(
        value: Any, *, scope: str) -> Optional[dict]:
    """Stored batch-checkpoint file shape, bound to its scope."""
    if not isinstance(value, dict):
        return None
    if scope_or_none(value.get("scope")) != scope:
        return None
    if checkpoint_interval_or_none(value.get("interval")) is None:
        return None
    if _judge("payload_numbers", {
            "version": _fact(value.get("version")),
            "completed": _fact(value.get("completed_count")),
            "output": _fact(value.get("output_bytes"))}) != "1":
        return None
    sha = value.get("completed_ids_sha256")
    if not isinstance(sha, str) or _SHA256_RE.fullmatch(sha) is None:
        return None
    last_id = value.get("last_id")
    if last_id is not None and item_id_or_none(last_id) is None:
        return None
    if _single_line(value.get("updated_at"), 128) is None:
        return None
    return value


def status_or_failed(value: Any) -> str:
    """Tick status vocabulary; garbage reads failed, never a new key."""
    return value if type(value) is str and value in STATUSES else "failed"


def rooted_flag(value: Any) -> bool:
    """Coverage rooted flag: only true True roots (no bool() read)."""
    return value is True


def estimate_seconds(events: Any, us_per_event: Any) -> float:
    """Verify-time estimate; garbage/negative reads 0, never crashes."""
    raw = _judge("estimate", {"events": _fact(events),
                              "rate": _fact(us_per_event)})
    return 0.0 if raw is None else float(raw)


# --- tick-check: checkpointer tick/record residual shapes ---
# Container coverage/result secret rode snapshot/output,
# failures repr echoed into last_error, evil exception __str__
# crashed record_error (tick must never raise into host),
# non-dict rolling/coverage crashed after partial recording
# (double status / ticks never counted).


MAX_TICK_ERROR_CHARS = 200
_FALSE_FAILURE_TEXT = ("", "false", "0", "[]", "none", "null",
                       "no", "off", "disabled")


def clean_tick_dict(value: Any) -> dict:
    """Store result/coverage -> bounded JSON copy, secret keys
    dropped (log_value sole cleaner); non-dict reads {}."""
    if not isinstance(value, dict):
        return {}
    from src.common.log_value import judged_jsonable

    judged = judged_jsonable(value)
    return judged if isinstance(judged, dict) else {}


def failures_present(value: Any) -> bool:
    """Failures prove failure as a non-empty exact list/tuple,
    a real failure-detail string, or a container shape;
    false-string/empty/None never fabricate a failure."""
    if value is None:
        return False
    if type(value) in (list, tuple):
        return len(value) > 0
    if type(value) is str:
        # flag-check: length first (huge detail copied whole);
        # off/disabled/no fabricated a failure.
        if len(value) > 256:
            return True
        return value.strip().lower() not in _FALSE_FAILURE_TEXT
    if type(value) is bool:
        return value
    return True


def checkpoint_id_present(value: Any) -> bool:
    """Written checkpoint id: exact positive int or bounded
    single-line text; container/bool never counts as written."""
    if type(value) is int:
        return 0 < value <= MAX_COUNT
    return _single_line(value, 128) is not None


def tick_error_label(exc: Any) -> str:
    """Error label: type name + redacted single-line message.

    Type-only labels destroyed the diagnosis (a broken audit
    backend read as bare "RuntimeError"); raw str(exc) echoes
    secrets and an evil __str__ crashes record_error. The
    message therefore crosses only through redact_log_text
    (sole redaction authority), single-lined and capped, and
    any failure in reading/redacting it falls back to the
    type name alone.
    """
    name = type(exc).__name__
    if type(name) is not str or not name:
        name = "Exception"
    name = name[:64]
    try:
        from src.common.redaction import redact_log_text

        message = redact_log_text(str(exc))
    except Exception:  # noqa: BLE001 - evil __str__ must not crash
        return name
    message = " ".join(message.split())[:MAX_TICK_ERROR_CHARS]
    if not message or message == name:
        return name
    return f"{name}: {message}"[:MAX_TICK_ERROR_CHARS]


def rolling_failure_label(failures: Any) -> str:
    """Rolling-failure label with the safe classification kept.

    Failure detail strings are store-authored ("content hash
    mismatch at seq=N"); echoing them raw would ride whatever a
    tampered store put there, but dropping them hid the one
    fact operators need -- the chain no longer re-derives.
    Only the known mismatch classification crosses, never the
    raw detail (no seq, no secret-shaped payload).
    """
    texts = []
    if type(failures) is str:
        texts = [failures]
    elif type(failures) in (list, tuple):
        for entry in list(failures)[:50]:
            if type(entry) is str:
                texts.append(entry)
            elif type(entry) is dict:
                inner = dict.get(entry, "failures")
                if type(inner) in (list, tuple):
                    texts.extend(
                        item for item in list(inner)[:50]
                        if type(item) is str)
    if any("hash mismatch" in text for text in texts):
        return "rolling failures: hash mismatch"
    return "rolling failures"


def clean_tick_counter(value: Any) -> int:
    if type(value) is not int or value < 0:
        return 0
    return min(MAX_COUNT, value)


def clean_last_error(value: Any) -> Optional[str]:
    if type(value) is not str or not value:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value):
        return None
    return value[:MAX_TICK_ERROR_CHARS]


def clean_status_counts(value: Any) -> dict:
    if not isinstance(value, dict):
        return {}
    out = {}
    for status in STATUSES:
        count = clean_tick_counter(
            dict.get(value, status) if type(value) is dict
            else None)
        if count:
            out[status] = count
    return out
