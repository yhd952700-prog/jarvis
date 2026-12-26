"""Log/journal shape judgement sole authority (journal-check
2026-12-26, docs/JOURNAL-CHECK-20261226.md).

Shape judgement for the execution journal, bootstrap log,
structured log and log-retention faces only: execution/event/task
identities, idempotency keys, JSON-native bounded payloads,
checkpoint/interval/age numbers, retention limits, and log field
tokens. Audit-chain judgement stays with its own authority and
mascot Event shapes with mascot_value.

Before this, ``ExecutionJournal.record`` crashed sqlite binding on
list ids, accepted empty execution/event identities and unbounded
newline task names, and stored payloads via ``default=str`` repr
without bound; ``make_idempotency_key("a::b", "c")`` collided with
``("a", "b::c")``; stored bad rows rode back as list payloads and
blob task names into recovery; a garbage checkpoint row read as a
checkpoint object; ``interval=True``/``1.5``/NaN and
``older_than_seconds="x"`` crashed or silently mis-filtered;
bootstrap log event/key newlines forged extra log lines and
``read_bootstrap_log(0)`` returned the whole file; structured-log
caller fields spoofed level/ts/logger and a garbage ``exc_info``
crashed the emit; retention saves coerced bool/float/str and
stored 10**30 limits.
"""
from __future__ import annotations

import json
import math
import re
from typing import Any, Optional

MAX_EXECUTION_ID_CHARS = 256
MAX_EVENT_TYPE_CHARS = 128
MAX_TASK_NAME_CHARS = 1000
MAX_IDEMPOTENCY_KEY_CHARS = 1024
MAX_PAYLOAD_CHARS = 65536
MAX_PAYLOAD_STRING_CHARS = 20000
MAX_CHECKPOINT_INTERVAL = 1_000_000
MAX_TOTAL_EXPECTED = 1_000_000_000
MAX_OLDER_THAN_SECONDS = 315_576_000.0  # ten years
MAX_RETENTION_DAYS = 3650
MAX_RETENTION_BYTES = 1024 * 1024 * 1024 * 1024
MAX_LOG_FIELD_CHARS = 2000
MAX_BOOTSTRAP_LINES = 1000

_EVENT_RE = re.compile(r"[A-Za-z0-9_.\-]{1,128}")
_FIELD_KEY_RE = re.compile(r"[A-Za-z0-9_.\-]{1,128}")
_SHA256_RE = re.compile(r"[0-9a-f]{64}")


def _single_line(value: Any, cap: int) -> Optional[str]:
    if not isinstance(value, str) or not value.strip() or len(value) > cap:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value):
        return None
    return value


def execution_id_or_none(value: Any) -> Optional[str]:
    """Execution id token, or None.

    ``::`` is refused so the legacy idempotency-key format
    ``<execution>::<task>`` stays unambiguous (first ``::`` is the
    separator) without changing keys already claimed on disk.
    """
    text = _single_line(value, MAX_EXECUTION_ID_CHARS)
    if text is None or "::" in text or any(ch.isspace() for ch in text):
        return None
    return text


def event_type_or_none(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    return value if _EVENT_RE.fullmatch(value) else None


def task_name_or_none(value: Any) -> Optional[str]:
    """Task name: single line (checkpoint hash join stays unambiguous)."""
    return _single_line(value, MAX_TASK_NAME_CHARS)


def idempotency_key_or_none(value: Any) -> Optional[str]:
    return _single_line(value, MAX_IDEMPOTENCY_KEY_CHARS)


def _json_native(value: Any, depth: int) -> bool:
    if value is None or isinstance(value, bool):
        return True
    if isinstance(value, int):
        return abs(value) <= 10 ** 18
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, str):
        return len(value) <= MAX_PAYLOAD_STRING_CHARS
    if depth > 6:
        return False
    if isinstance(value, list):
        return len(value) <= 1000 and all(
            _json_native(item, depth + 1) for item in value)
    if isinstance(value, dict):
        return len(value) <= 1000 and all(
            _single_line(k, 128) is not None
            and _json_native(v, depth + 1)
            for k, v in value.items())
    return False


def payload_or_none(value: Any) -> Optional[dict]:
    """JSON-native bounded payload mapping, or None (no repr storage)."""
    if not isinstance(value, dict) or not _json_native(value, 0):
        return None
    try:
        encoded = json.dumps(value, ensure_ascii=False)
    except (TypeError, ValueError):
        return None
    return value if len(encoded) <= MAX_PAYLOAD_CHARS else None


def stored_payload(value: Any) -> dict:
    """Stored payload read: always a dict, garbage reads empty/wrapped."""
    if isinstance(value, dict):
        return payload_or_none(value) or {}
    if _json_native(value, 0):
        wrapped = {"value": value}
        return payload_or_none(wrapped) or {}
    return {}


def checkpoint_interval_or_none(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= MAX_CHECKPOINT_INTERVAL else None


def total_expected_or_none(value: Any) -> Optional[int]:
    """None input reads None; garbage also None -- callers that must
    distinguish use :func:`total_expected_valid`."""
    if value is None or isinstance(value, bool) \
            or not isinstance(value, int):
        return None
    return value if 0 <= value <= MAX_TOTAL_EXPECTED else None


def total_expected_valid(value: Any) -> bool:
    return value is None or total_expected_or_none(value) is not None


def older_than_or_none(value: Any) -> Optional[float]:
    if value is None or isinstance(value, bool) \
            or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number) or not 0 <= number <= MAX_OLDER_THAN_SECONDS:
        return None
    return number


def checkpoint_row_valid(row: Any) -> bool:
    """Stored checkpoint row shape (id/eid/watermark/count/sha/total/ts)."""
    try:
        cid, eid, watermark, count, sha, total, created = row
    except (TypeError, ValueError):
        return False
    return (
        isinstance(cid, int) and not isinstance(cid, bool) and cid >= 1
        and execution_id_or_none(eid) is not None
        and isinstance(watermark, int) and not isinstance(watermark, bool)
        and watermark >= 0
        and isinstance(count, int) and not isinstance(count, bool)
        and 0 <= count <= MAX_TOTAL_EXPECTED
        and isinstance(sha, str) and _SHA256_RE.fullmatch(sha) is not None
        and total_expected_valid(total)
        and _single_line(created, 128) is not None
    )


def retention_days_or_none(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 0 <= value <= MAX_RETENTION_DAYS else None


def retention_bytes_or_none(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 0 <= value <= MAX_RETENTION_BYTES else None


def log_event_token(value: Any) -> str:
    """Bootstrap/structured event token; garbage reads ``invalid``."""
    return value if event_type_or_none(value) is not None else "invalid"


def log_field_key_or_none(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    return value if _FIELD_KEY_RE.fullmatch(value) else None


def log_field_text(value: Any) -> str:
    """Bounded single-line log field text (no forged lines)."""
    text = value if isinstance(value, str) else str(value)
    text = "".join(
        ch if ord(ch) >= 0x20 and ord(ch) != 0x7F else " " for ch in text)
    return text[:MAX_LOG_FIELD_CHARS]


def bootstrap_lines_or_none(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return max(0, min(value, MAX_BOOTSTRAP_LINES))


def epoch_or_none(value: Any) -> Optional[float]:
    """Finite epoch seconds in a sane band (2000..2100 UTC)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) and 946684800.0 <= number <= 4102444800.0 else None
