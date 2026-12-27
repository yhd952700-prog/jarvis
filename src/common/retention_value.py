"""Retention shape judgement sole authority (retention-check 20261226).

Retention surfaces are destructive-adjacent: a garbage shape must
never widen what gets deleted, lift a legal hold, or reclassify an
immutable original.  Probes before this module: ``max_delete=-1``
reached SQLite as ``LIMIT -1`` (unlimited), an infinite cutoff
deleted future rows, a briefs verdict index of ``-1`` deleted the
last (future) file, a list-scoped legal hold never matched any
record, and a derivative registration overwrote an original.

Generic text/number/bounded-JSON judgement delegates to
``policy_value``; retention verdict judgement itself stays with
the TS cores (``retention.policy`` / ``retention.planning`` /
``data-retention``).  This module only judges shapes crossing
Python surfaces.
"""
from __future__ import annotations

import copy
import datetime
import re
from typing import Any, Optional

from src.common.policy_value import (
    bounded_value_ok,
    finite_number,
    single_line_text,
    strict_int,
)

MAX_RECORD_ID = 256
MAX_TEXT = 512
MAX_HOLDS = 10_000
MAX_RECORDS = 100_000
MAX_DELETE_CAP = 1_000_000
#: 9999-12-31 epoch; an infinite/far-future cutoff is garbage, not
#: a licence to delete everything including future rows.
MAX_EPOCH = 253_402_300_799.0
MAX_TTL_DAYS = 36_500.0

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_DATETIME_RE = re.compile(r"^\d{4}-\d{2}-\d{2}[ ]\d{2}:\d{2}:\d{2}$")


def record_id_or_none(value: Any) -> Optional[str]:
    """One bounded single-line record/hold identity, else None."""
    if not isinstance(value, str):
        return None
    text = single_line_text(value, MAX_RECORD_ID)
    if not text or len(value.strip()) > MAX_RECORD_ID:
        return None
    return text


def text_or_none(value: Any, cap: int = MAX_TEXT) -> Optional[str]:
    """Bounded single-line text (reason/placed_by/note), else None."""
    if not isinstance(value, str) or len(value) > cap:
        return None
    return single_line_text(value, cap)


def epoch_or_none(value: Any) -> Optional[float]:
    """Finite epoch seconds in [0, MAX_EPOCH], else None."""
    num = finite_number(value)
    if num is None or not 0.0 <= num <= MAX_EPOCH:
        return None
    return num


def ttl_days_or_none(value: Any) -> Optional[float]:
    """Legal-hold TTL: finite, positive, bounded; else None.

    A negative/NaN TTL previously produced a hold that was already
    inactive the moment it was placed -- protection that silently
    never existed.
    """
    num = finite_number(value)
    if num is None or not 0.0 < num <= MAX_TTL_DAYS:
        return None
    return num


def max_delete_or_none(value: Any) -> Optional[int]:
    """Per-round delete cap: strict int in [1, MAX_DELETE_CAP].

    ``-1``/``0``/``True``/``"x"`` are garbage: SQLite reads
    ``LIMIT -1`` as unlimited.
    """
    num = strict_int(value)
    if num is None or not 1 <= num <= MAX_DELETE_CAP:
        return None
    return num


def cutoff_epoch_or_none(value: Any) -> Optional[float]:
    """Deletion cutoff epoch; infinite/NaN cutoffs are garbage."""
    return epoch_or_none(value)


def cutoff_text_or_none(value: Any) -> Optional[str]:
    """``YYYY-MM-DD`` or ``YYYY-MM-DD HH:MM:SS`` real date, else None."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    fmt = None
    if _DATE_RE.match(text):
        fmt = "%Y-%m-%d"
    elif _DATETIME_RE.match(text):
        fmt = "%Y-%m-%d %H:%M:%S"
    if fmt is None:
        return None
    try:
        datetime.datetime.strptime(text, fmt)
    except ValueError:
        return None
    return text


def index_list_or_none(value: Any, length: int) -> Optional[list]:
    """Verdict indexes: list of strict ints inside [0, length).

    A negative index previously deleted the last file; an
    out-of-range index crashed mid-deletion after earlier files
    were already gone.  Duplicates collapse, order is kept.
    """
    if not isinstance(value, (list, tuple)) or len(value) > length:
        return None
    out = []
    seen = set()
    for item in value:
        num = strict_int(item)
        if num is None or not 0 <= num < length:
            return None
        if num not in seen:
            seen.add(num)
            out.append(num)
    return out


def hold_ids_or_none(value: Any) -> Optional[list]:
    """Legal-hold id list; a bare string is one hold, never chars."""
    if value is None:
        return []
    if isinstance(value, str):
        one = record_id_or_none(value)
        return [one] if one else None
    if not isinstance(value, (list, tuple)) or len(value) > MAX_HOLDS:
        return None
    out = []
    for item in value:
        one = record_id_or_none(item)
        if one is None:
            return None
        if one not in out:
            out.append(one)
    return out


def extra_copy_or_none(value: Any) -> Optional[dict]:
    """Bounded JSON-like metadata dict, deep-copied, else None."""
    if value is None:
        return {}
    if not isinstance(value, dict) or not bounded_value_ok(value):
        return None
    return copy.deepcopy(value)


def count_or_none(value: Any, cap: int = 10 ** 15) -> Optional[int]:
    num = strict_int(value)
    if num is None or not 0 <= num <= cap:
        return None
    return num


def ratio_or_none(value: Any) -> Optional[float]:
    num = finite_number(value)
    if num is None or not 0.0 <= num <= 1.0:
        return None
    return num


def warnings_or_none(value: Any) -> Optional[list]:
    """Warning list; a bare string is one warning, never chars."""
    if value is None:
        return []
    if isinstance(value, str):
        one = text_or_none(value)
        return [one] if one is not None else None
    if not isinstance(value, (list, tuple)) or len(value) > 1000:
        return None
    out = []
    for item in value:
        one = text_or_none(item)
        if one is None:
            return None
        out.append(one)
    return out


def payload_bytes_or_none(value: Any) -> Optional[bytes]:
    if isinstance(value, (bytes, bytearray, memoryview)):
        return bytes(value)
    return None


MAX_RETENTION_DAYS = 36_500


def retention_days_or_none(value: Any) -> Optional[int]:
    """Retention horizon: strict int days in [0, MAX_RETENTION_DAYS].

    A negative horizon previously made every record -- including
    future ones -- due for deletion; bool/float/str/huge values
    crashed or silently shortened the horizon.
    """
    num = strict_int(value)
    if num is None or not 0 <= num <= MAX_RETENTION_DAYS:
        return None
    return num


def hold_scope_or_none(value: Any) -> Optional[str]:
    """Legal-hold scope: ``global`` (any case) or one record id.

    ``scope="GLOBAL"`` previously protected only a record literally
    named GLOBAL -- a global hold that silently protected nothing
    else.  Case variants of the reserved word normalize to it; a
    record actually named e.g. ``Global`` cannot be singled out,
    which fails closed (held) rather than open.
    """
    one = record_id_or_none(value)
    if one is None:
        return None
    return "global" if one.casefold() == "global" else one


def nonempty_text_or_none(value: Any, cap: int = MAX_TEXT) -> Optional[str]:
    """Bounded single-line text that must say something."""
    text = text_or_none(value, cap)
    return text if text else None


MAX_SEQ = 10 ** 15
MAX_HASH = 512
_ANCHOR_KEYS = frozenset({
    "kind", "pruned_through_seq", "pruned_through_hash",
    "pruned_through_link_hash", "tail_seq", "tail_hash", "ts"})


def seq_or_none(value: Any) -> Optional[int]:
    """Chain seq: strict int in [0, MAX_SEQ], else None."""
    num = strict_int(value)
    if num is None or not 0 <= num <= MAX_SEQ:
        return None
    return num


def hash_text_or_none(value: Any) -> Optional[str]:
    """One bounded hash token: nonempty, no whitespace/control."""
    if not isinstance(value, str) or not value or len(value) > MAX_HASH:
        return None
    if value != value.strip() or any(
            ch.isspace() or not ch.isprintable() for ch in value):
        return None
    return value


def anchor_record_or_none(value: Any, *, require_ts: bool = False
                          ) -> Optional[dict]:
    """Retention-anchor witness record, cleaned, else None.

    Only the witnessed fields may ride into the anchor file: an
    extra secret field, a bool/negative seq, an empty/giant hash or
    a NaN ts previously poisoned the witness corrupt-forever (or
    read back as valid).  Unknown keys are garbage, not history.
    """
    if not isinstance(value, dict) or set(value) - _ANCHOR_KEYS:
        return None
    floor = seq_or_none(value.get("pruned_through_seq"))
    tail = seq_or_none(value.get("tail_seq"))
    if floor is None or tail is None or floor > tail:
        return None
    out: dict = {"pruned_through_seq": floor, "tail_seq": tail}
    if "kind" in value:
        kind = nonempty_text_or_none(value.get("kind"), 64)
        if kind is None or kind != value.get("kind"):
            return None
        out["kind"] = kind
    for key in ("pruned_through_hash", "pruned_through_link_hash",
                "tail_hash"):
        raw = value.get(key)
        if raw is not None and hash_text_or_none(raw) is None:
            return None
        out[key] = raw
    if "ts" in value or require_ts:
        ts = epoch_or_none(value.get("ts"))
        if ts is None:
            return None
        out["ts"] = ts
    return out


def archive_segment_or_none(value: Any) -> Optional[str]:
    """One dated-archive file segment: no traversal, no repr names.

    ``../escape`` previously wrote/read outside the archive root
    and a container date became a repr filename.
    """
    if not isinstance(value, str):
        return None
    text = value.strip()
    if (not text or len(text) > 128 or text != value
            or text.startswith(".") or "/" in text or "\\" in text
            or "\x00" in text
            or any(not ch.isprintable() for ch in text)):
        return None
    return text


def judged_retention_space(value: Any) -> Optional[str]:
    """Bounded single-token envelope Space; garbage reads None.

    Retention-check-c: the hand-rolled retention planning / backup
    retention contracts stringified a container space (secret fields
    included) into the IPC envelope and accepted astronomic space.
    Delegates to failure_value, no second copy.
    """
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_retention_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_retention_params(value: Any) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def retention_error_parts(error: Any, fallback: str) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = fallback
    return parts
