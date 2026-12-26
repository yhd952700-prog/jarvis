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
"""
from __future__ import annotations

import math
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


def _single_line(value: Any, cap: int) -> Optional[str]:
    if not isinstance(value, str) or not value.strip() \
            or len(value) > cap:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value):
        return None
    return value


def positive_int_or_none(value: Any, *, high: int) -> Optional[int]:
    """True int in ``1..high``; bool/float/str never coerced."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= high else None


def count_or_zero(value: Any) -> int:
    """Stored/reported count: garbage or negative reads 0."""
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return value if 0 <= value <= MAX_COUNT else 0


def count_clean_zero(value: Any) -> bool:
    """Coverage count proves zero only as true 0/None; garbage or
    negative never proves completeness."""
    return value is None or (
        isinstance(value, int) and not isinstance(value, bool)
        and value == 0)


def item_id_or_none(value: Any) -> Optional[str]:
    """Batch item id: single-line text only (no str() identity)."""
    return _single_line(value, MAX_ITEM_ID_CHARS)


def scope_or_none(value: Any) -> Optional[str]:
    return _single_line(value, MAX_SCOPE_CHARS)


def lock_timeout_or_none(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number) \
            or not 0 <= number <= MAX_LOCK_TIMEOUT_SECONDS:
        return None
    return number


def result_or_none(value: Any) -> Optional[dict]:
    """Work result: JSON-native bounded mapping (journal payload)."""
    return payload_or_none(value)


def checkpoint_payload_or_none(
        value: Any, *, scope: str) -> Optional[dict]:
    """Stored batch-checkpoint file shape, bound to its scope."""
    if not isinstance(value, dict):
        return None
    version = value.get("version")
    if isinstance(version, bool) or version != 1:
        return None
    if scope_or_none(value.get("scope")) != scope:
        return None
    if checkpoint_interval_or_none(value.get("interval")) is None:
        return None
    if count_or_zero(value.get("completed_count")) \
            != value.get("completed_count") \
            or isinstance(value.get("completed_count"), bool):
        return None
    sha = value.get("completed_ids_sha256")
    if not isinstance(sha, str) or _SHA256_RE.fullmatch(sha) is None:
        return None
    last_id = value.get("last_id")
    if last_id is not None and item_id_or_none(last_id) is None:
        return None
    output_bytes = value.get("output_bytes")
    if isinstance(output_bytes, bool) \
            or not isinstance(output_bytes, int) \
            or not 0 <= output_bytes <= MAX_OUTPUT_BYTES:
        return None
    if _single_line(value.get("updated_at"), 128) is None:
        return None
    return value


def status_or_failed(value: Any) -> str:
    """Tick status vocabulary; garbage reads failed, never a new key."""
    return value if value in STATUSES else "failed"


def rooted_flag(value: Any) -> bool:
    """Coverage rooted flag: only true True roots (no bool() read)."""
    return value is True


def estimate_seconds(events: Any, us_per_event: Any) -> float:
    """Verify-time estimate; garbage/negative reads 0, never crashes."""
    count = count_or_zero(events)
    if isinstance(us_per_event, bool) \
            or not isinstance(us_per_event, (int, float)):
        return 0.0
    rate = float(us_per_event)
    if not math.isfinite(rate) or rate < 0:
        return 0.0
    return count * rate / 1_000_000.0
