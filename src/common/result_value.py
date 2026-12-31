"""Aggregate-result refill judgement sole authority (result-check).

``orchestration.aggregate()`` refills a TS-core verdict with local
task records. Before this, a tampered verdict crashed the refill
(short/garbage items, garbage usage_total, string error) or rode
verbatim (container status/overall, ``"false"`` counts, bool/str
tokens), and local containers stringified into the result
(``str({'api_key': ...})`` output, container bot_id/error/goal_id,
live by_label with secret fields). Judgement only: the TS core
still decides statuses/counts/overall; this module only refuses
shapes the core never emits and cleans local refill fields.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Any, Optional
from src.common.policy_value import int_in_range_or_none
from src.common.policy_value import CONTROL_FORMAT_CATEGORIES

__all__ = [
    "judged_result_verdict", "result_error_code",
    "clean_result_id", "clean_result_text", "clean_result_output",
    "clean_result_by_label",
]

_STATUSES = frozenset({"completed", "skipped", "failed"})
_OVERALL = frozenset({"completed", "failed", "partial"})
_ERROR_CODES = frozenset(
    {"attribute", "type", "value", "overflow", "key", "runtime"})
_MAX_ID = 512
_MAX_TEXT = 200_000
_MAX_LABELS = 1000
_MAX_INT = 2**63 - 1
_BUCKET_INTS = ("tokens_in", "tokens_out", "tokens_cache_read",
                "tokens_cache_write", "calls")
_SECRET_PARTS = ("api_key", "apikey", "access_token", "refresh_token",
                 "secret", "password", "passwd", "credential",
                 "private_key", "auth_token", "session_key")
_SECRET_EXACT = frozenset({"key", "token", "auth", "cookie"})


def _plain_dict(value: Any) -> bool:
    return type(value) is dict


def _exact_int(value: Any) -> Optional[int]:
    return int_in_range_or_none(value, -_MAX_INT - 1, _MAX_INT)


def _verdict_int(value: Any) -> Optional[int]:
    """TS core emits usage as BigInt decimal strings; exact int or
    canonical bounded decimal string only (bool/'x'/'+5' refuse)."""
    number = _exact_int(value)
    if number is not None:
        return number
    if type(value) is str and len(value) <= 100 and \
            re.fullmatch(r"-?(0|[1-9][0-9]*)", value):
        return int(value)
    return None


def _clean_str(value: Any, cap: int, *, multiline: bool) -> Optional[str]:
    if type(value) is not str:
        return None
    out = []
    for char in value[:cap * 2]:
        code = ord(char)
        if 0xD800 <= code <= 0xDFFF:
            continue
        if multiline is True and char in "\n\t":
            out.append(char)
            continue
        if unicodedata.category(char) in CONTROL_FORMAT_CATEGORIES:
            out.append(" ")
            continue
        out.append(char)
        if len(out) >= cap:
            break
    return "".join(out).strip() if multiline is not True else "".join(out)


def clean_result_id(value: Any) -> Optional[str]:
    """Bounded single-line id/name/model; garbage reads None."""
    cleaned = _clean_str(value, _MAX_ID, multiline=False)
    return cleaned or None


def clean_result_text(value: Any) -> Optional[str]:
    """Bounded multiline text; garbage reads None."""
    if value is None:
        return None
    return _clean_str(value, _MAX_TEXT, multiline=True)


def clean_result_output(value: Any) -> Optional[str]:
    """Task result/error refill: text/scalar only, never container repr."""
    if value is None:
        return None
    if type(value) in (bool, int, float):
        return str(value)
    return clean_result_text(value)


def result_error_code(verdict: Any) -> Optional[str]:
    """Known verdict error code; garbage error reads 'runtime'."""
    if not _plain_dict(verdict):
        return None
    error = verdict.get("error")
    if error is None or error is False or error == "":
        return None
    if _plain_dict(error) and type(error.get("code")) is str \
            and error["code"] in _ERROR_CODES:
        return error["code"]
    return "runtime"


def judged_result_verdict(verdict: Any,
                          expected_items: int) -> Optional[dict]:
    """Verdict shape the TS core emits; anything else reads None."""
    if not _plain_dict(verdict) or type(expected_items) is not int \
            or expected_items < 0:
        return None
    items = verdict.get("items")
    if type(items) is not list or len(items) != expected_items:
        return None
    clean_items = []
    for item in items:
        if not _plain_dict(item) or type(item.get("status")) is not str \
                or item["status"] not in _STATUSES:
            return None
        tokens_in = _verdict_int(item.get("tokens_in"))
        tokens_out = _verdict_int(item.get("tokens_out"))
        if tokens_in is None or tokens_out is None:
            return None
        clean_items.append({"status": item["status"],
                            "tokens_in": tokens_in,
                            "tokens_out": tokens_out})
    if type(verdict.get("overall")) is not str \
            or verdict["overall"] not in _OVERALL:
        return None
    counts = {}
    for key in ("completed", "failed", "skipped"):
        count = _exact_int(verdict.get(key))
        if count is None or not 0 <= count <= expected_items:
            return None
        counts[key] = count
    if sum(counts.values()) != expected_items:
        return None
    total = verdict.get("usage_total")
    if not _plain_dict(total):
        return None
    clean_total = {}
    for key in ("tokens_in", "tokens_out", "calls"):
        number = _verdict_int(total.get(key))
        if number is None:
            return None
        clean_total[key] = number
    return {"items": clean_items, "overall": verdict["overall"],
            **counts, "usage_total": clean_total}


def _secret_key(key: Any) -> bool:
    if type(key) is not str:
        return True
    low = key.strip().lower()
    return low in _SECRET_EXACT or any(p in low for p in _SECRET_PARTS)


def clean_result_by_label(value: Any) -> dict:
    """Cleaned by_label copy: bounded labels, judged buckets only."""
    if not _plain_dict(value):
        return {}
    out: dict[str, dict] = {}
    for key, bucket in list(value.items())[:_MAX_LABELS]:
        label = clean_result_id(key)
        if label is None or _secret_key(key) or not _plain_dict(bucket):
            continue
        clean_bucket: dict[str, Any] = {}
        for field in _BUCKET_INTS:
            if field in bucket:
                number = _exact_int(bucket[field])
                if number is not None:
                    clean_bucket[field] = number
        if "model" in bucket:
            clean_bucket["model"] = clean_result_id(bucket["model"]) or ""
        out[label] = clean_bucket
    return out
