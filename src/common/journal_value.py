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
MAX_DB_PATH_CHARS = 4096
MAX_ARTIFACT_PATH_CHARS = 4096
MAX_STORED_JSON_CHARS = 1048576
MAX_COMPLETED_NAMES = 100000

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
    # Exact types only: evil subclasses must not run hooks during
    # judgement, dumps, or sqlite binding (journal-check-b).
    if value is None or type(value) is bool:
        return True
    if type(value) is int:
        return abs(value) <= 10 ** 18
    if type(value) is float:
        return math.isfinite(value)
    if type(value) is str:
        return len(value) <= MAX_PAYLOAD_STRING_CHARS
    if depth > 6:
        return False
    if type(value) is list:
        return len(value) <= 1000 and all(
            _json_native(item, depth + 1) for item in value)
    if type(value) is dict:
        return len(value) <= 1000 and all(
            type(k) is str and _single_line(k, 128) is not None
            and _json_native(v, depth + 1)
            for k, v in value.items())
    return False


def _drop_secret_keys(value: Any) -> Any:
    """Copy with credential-named keys dropped at every depth.

    The journal is a durable plaintext ledger replayed on recovery;
    a secret-named payload field must never land in it or ride back
    out of a stored row. Key judgement delegates to redaction.
    """
    from .redaction import _is_secret_key

    if type(value) is dict:
        return {k: _drop_secret_keys(v) for k, v in value.items()
                if not _is_secret_key(k)}
    if type(value) is list:
        return [_drop_secret_keys(item) for item in value]
    return value


def payload_or_none(value: Any) -> Optional[dict]:
    """JSON-native bounded payload mapping, or None (no repr storage)."""
    if type(value) is not dict or not _json_native(value, 0):
        return None
    clean = _drop_secret_keys(value)
    try:
        encoded = json.dumps(clean, ensure_ascii=False)
    except (TypeError, ValueError, RecursionError):
        return None
    return clean if len(encoded) <= MAX_PAYLOAD_CHARS else None


def stored_payload(value: Any) -> dict:
    """Stored payload read: always a dict, garbage reads empty/wrapped."""
    if type(value) is dict:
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
    """Bounded single-line log field text (no forged lines).

    Exact str/number/bool only -- an evil object's ``__str__`` must
    never run inside a log emit -- and secret-shaped text is
    redacted by the redaction authority before it lands.
    """
    if type(value) is str:
        text = value
    elif type(value) in (int, float, bool):
        text = str(value)
    else:
        return ""
    from .redaction import redact_text

    text = redact_text(text[:MAX_LOG_FIELD_CHARS * 2])
    text = "".join(
        ch if ord(ch) >= 0x20 and ord(ch) != 0x7F else " " for ch in text)
    return text[:MAX_LOG_FIELD_CHARS]


def db_path_or_none(value: Any) -> Optional[str]:
    """Journal DB path, or None.

    Empty reads None: sqlite would silently open a throwaway temp
    database and the journal would fake durability. ``:memory:``
    stays for tests. Directory paths are refused by the caller.
    """
    if type(value) is not str:
        # pathlib.Path is the one other legitimate caller shape.
        from pathlib import Path

        if type(value) is not Path:
            return None
        value = str(value)
    if not value.strip() or len(value) > MAX_DB_PATH_CHARS:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value):
        return None
    return value


def artifact_path_or_none(value: Any) -> Optional[str]:
    """Recorded artifact path: bounded single line, or None."""
    return _single_line(value, MAX_ARTIFACT_PATH_CHARS)


def completed_names_or_none(value: Any) -> Optional[list]:
    """Completed-name set for hashing, or None.

    A bare string must not split into per-char names, and a
    newline name must not hash-collide with two names
    (``{"a\\nb"}`` vs ``{"a", "b"}`` under the legacy join).
    """
    if value is None or type(value) in (str, bytes, dict):
        return None
    try:
        names = list(value)
    except TypeError:
        return None
    if len(names) > MAX_COMPLETED_NAMES:
        return None
    out = set()
    for name in names:
        clean = _single_line(name, MAX_ARTIFACT_PATH_CHARS) \
            if type(name) is str else None
        if clean is None:
            return None
        out.add(clean)
    return sorted(out)


def stored_json_or_none(value: Any) -> Optional[Any]:
    """Stored journal JSON: strict parse, bounded, or None.

    Duplicate keys must not flip a stored artifact/result (last
    wins), NaN/Infinity constants are refused, and an unbounded
    stored blob is never parsed. Strictness delegates to
    atomic_value.
    """
    if type(value) is not str or not value \
            or len(value) > MAX_STORED_JSON_CHARS:
        return None
    from .atomic_value import strict_json_loads

    ok, parsed = strict_json_loads(value)
    return parsed if ok else None


def bootstrap_lines_or_none(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return max(0, min(value, MAX_BOOTSTRAP_LINES))


def epoch_or_none(value: Any) -> Optional[float]:
    """Finite epoch seconds in a sane band (2000..2100 UTC)."""
    from .timestamp_value import judged_epoch

    return judged_epoch(value, minimum=946684800.0,
                        maximum=4102444800.0)
