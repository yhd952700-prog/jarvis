"""Evolution experiment shape judgement sole authority
(experiment-check 20261227).

The mlops/eval/replay checks judged the tracker, lightweight
experiment identity and replay folding, but the evolution
experiment lifecycle (propose -> benchmark -> approve ->
deploy) still rode garbage: an infinite observed metric
approved and deployed as a fake improvement, the string
"false" counted as owner approval and as a passed sandbox
rehearsal, container description/proposer/approver rode into
the ledger, a container category crashed tier lookup, an
unhashable id crashed lookup, and stored garbage rows
(container category, string judgement/rehearsal, inf
observed, NaN created_at) crashed list/is_improved/deploy.
This module only judges shapes, fail-closed; generic
secret shape delegates to redaction.
Safety flags count only real True -- "false" never approves.
Experiment-check-b: huge ints read non-finite (never OverflowError
crash on propose/benchmark), and bounded_clean carries a node
budget so a shared-DAG judgement/rehearsal/history blob cannot
hang traversal; huge ints never ride the ledger.
"""
from __future__ import annotations

import math
import time
import unicodedata
from typing import Any, Optional

from src.common.redaction import contains_secret
from src.common.policy_value import true_bool as _true_bool, CONTROL_FORMAT_SURROGATE_CATEGORIES
true_only = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)

__all__ = [
    "bounded_clean", "category_text", "gate_status", "history_rows",
    "identity_or_none", "identity_or_raise", "judgement_or_none",
    "metric_or_raise", "observed_or_none", "rehearsal_or_none",
    "rehearsal_passed", "status_or_raise", "text",
    "text_or_raise", "timestamp_or_now", "true_only",
]

_VERDICTS = ("improved", "regressed", "inconclusive", "insufficient")
_GATE_STATUSES = ("", "pending", "approved", "rejected")
MAX_HISTORY = 10000


def _exact_text(value: Any, maximum: int = 10000) -> Optional[str]:
    """Exact str only: evil strip/lower hooks never run, secret-shaped
    and bidi/control text never rides the ledger."""
    if type(value) is not str or len(value) > maximum:
        return None
    if any(unicodedata.category(ch) in CONTROL_FORMAT_SURROGATE_CATEGORIES
           and ch not in "\n\t" for ch in value):
        return None
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return None
    if len(value) >= 8 and contains_secret(value):
        return None
    return value


_DROP = object()


_SENSITIVE_NORM = {
    "token", "approvalid", "password", "passwd", "secret", "apikey",
    "xapikey", "authorization", "credential", "credentials",
    "privatekey", "accesstoken", "refreshtoken", "cookie", "cookies",
    "session", "sessionid", "bearer", "authtoken", "bearertoken",
    "clientsecret",
}
_SENSITIVE_SUFFIXES = (
    "apikey", "privatekey", "clientsecret", "accesstoken",
    "refreshtoken", "authtoken", "bearertoken", "password",
    "passwd", "secret", "credential", "credentials",
)


def _clean_scalar_text(value: str, cache: dict) -> Optional[str]:
    if value in cache:
        return cache[value]
    text = "".join(
        "\ufffd" if 0xD800 <= ord(ch) <= 0xDFFF else ch
        for ch in value[:100000])
    result = None if len(text) >= 8 and contains_secret(text) else text
    if len(value) <= 256:
        cache[value] = result
    return result


def _clean_key(key: Any, cache: dict) -> Optional[str]:
    if type(key) is not str or len(key) > 256:
        return None
    cache_key = ("key", key)
    if cache_key in cache:
        return cache[cache_key]
    import re
    norm = re.sub(r"[^a-z0-9]", "", key.strip().lower())
    if norm in _SENSITIVE_NORM or norm.endswith(_SENSITIVE_SUFFIXES):
        cache[cache_key] = None
        return None
    cleaned = _clean_scalar_text(key, cache)
    cache[cache_key] = cleaned
    return cleaned


def bounded_clean(value: Any, depth: int = 0,
                  _budget: Optional[list] = None,
                  _cache: Optional[dict] = None) -> Any:
    """Bounded export-cleaned copy: exact types, sensitive keys and
    secret-shaped values stripped, text/int bounded, node budget so
    a shared DAG cannot hang; replay verifies exactly as stored."""
    if _budget is None:
        _budget = [5000]
    if _cache is None:
        _cache = {}
    if _budget[0] <= 0:
        return _DROP
    _budget[0] -= 1
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        return value if abs(value) <= 10 ** 18 else _DROP
    if type(value) is float:
        return value if math.isfinite(value) else None
    if type(value) is str:
        if len(value) > 10000:
            return _DROP
        return _clean_scalar_text(value, _cache)
    if depth >= 8:
        return _DROP
    if type(value) is dict:
        out = {}
        for key, item in list(dict.items(value))[:1000]:
            cleaned_key = _clean_key(key, _cache)
            if cleaned_key is None:
                continue
            item_cleaned = bounded_clean(
                item, depth + 1, _budget, _cache)
            if item_cleaned is not _DROP:
                out[cleaned_key] = item_cleaned
            if _budget[0] <= 0:
                break
        return out
    if type(value) in (list, tuple):
        out = []
        for item in value[:10000]:
            item_cleaned = bounded_clean(
                item, depth + 1, _budget, _cache)
            if item_cleaned is not _DROP:
                out.append(item_cleaned)
            if _budget[0] <= 0:
                break
        return out
    return None


def identity_or_none(value: Any) -> Optional[str]:
    cleaned = _exact_text(value, 256)
    if cleaned is None or not cleaned.strip():
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in cleaned):
        return None
    return cleaned.strip()


def identity_or_raise(value: Any, name: str) -> str:
    cleaned = identity_or_none(value)
    if cleaned is None:
        raise ValueError(f"{name} must be real text")
    return cleaned


def text(value: Any, default: str = "") -> str:
    cleaned = _exact_text(value)
    return cleaned if cleaned is not None else default


def text_or_raise(value: Any, name: str) -> str:
    cleaned = _exact_text(value)
    if cleaned is None or not cleaned.strip():
        raise ValueError(f"{name} must be non-empty real text")
    return cleaned


def category_text(value: Any) -> str:
    """Category label; missing reads skill, garbage reads ''
    (tier lookup fails closed to HIGH, never crashes/low)."""
    if value is None:
        return "skill"
    cleaned = _exact_text(value, 128)
    return cleaned.strip().lower() if cleaned is not None else ""


def metric_or_raise(value: Any, name: str = "metric") -> float:
    number = observed_or_none(value)
    if number is None:
        raise ValueError(f"{name} must be a finite number")
    return number


def observed_or_none(value: Any) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    try:
        number = float(value)
    except (OverflowError, ValueError):
        return None
    return number if math.isfinite(number) else None


def status_or_raise(value: Any, enum_cls: Any) -> Any:
    from enum import Enum, EnumType
    if not (type(enum_cls) is EnumType and issubclass(enum_cls, Enum)):
        raise ValueError('status must be a valid enum')
    if type(value) is enum_cls:
        return value
    if type(value) is str:
        for member in enum_cls:
            if member.value == value:
                return member
    raise ValueError(f"status must be a valid {enum_cls.__name__}")


def gate_status(value: Any) -> str:
    # Exact str + canonical literal: an evil-eq object must never
    # read as "approved" and skip the HIGH deploy gate.
    if type(value) is str:
        for status in _GATE_STATUSES:
            if value == status:
                return status
    return ""


def judgement_or_none(value: Any) -> Optional[dict]:
    """Count judgement; present-but-garbage reads inconclusive
    (never falls back to a bare scalar comparison)."""
    if value is None:
        return None
    if type(value) is not dict \
            or type(value.get("verdict")) is not str \
            or value.get("verdict") not in _VERDICTS:
        return {"verdict": "inconclusive"}
    cleaned = bounded_clean(dict(value))
    if type(cleaned) is not dict \
            or cleaned.get("verdict") not in _VERDICTS:
        return {"verdict": "inconclusive"}
    return cleaned


def rehearsal_or_none(value: Any) -> Optional[dict]:
    if type(value) is not dict:
        return None
    cleaned = bounded_clean(dict(value))
    if type(cleaned) is not dict:
        return None
    cleaned["passed"] = true_only(value.get("passed"))
    return cleaned


def rehearsal_passed(value: Any) -> bool:
    return type(value) is dict and true_only(value.get("passed"))


def history_rows(value: Any) -> list:
    """Ledger rows; a bare string is not a row list."""
    if type(value) not in (list, tuple):
        return []
    out = []
    budget = [20000]
    for row in value[:MAX_HISTORY]:
        if type(row) is dict:
            cleaned = bounded_clean(dict(row), _budget=budget)
            if type(cleaned) is dict:
                out.append(cleaned)
        if budget[0] <= 0:
            break
    return out


def timestamp_or_now(value: Any) -> float:
    number = observed_or_none(value)
    if number is None or number <= 0 or number > 4102444800:
        return time.time()
    return number
