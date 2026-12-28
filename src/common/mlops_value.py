"""MLOps residual shape judgement sole authority (mlops-check).

Judges the Python-side shapes of the mlops faces not covered by
eval-check (experiment identity) or latency-check (monitoring
latency/SLA): experiment tracker, feature store, model registry,
and the lightweight experiment/trainer/feedback registry. Before
this, container names/tags rode into records (bare-string tags
widened to single characters), unhashable ids crashed lookups,
NaN/string/bool metrics poisoned comparisons, garbage stage/status
strings crashed ``.value`` reads, a parent cycle hung the run
hierarchy forever, feature validation accepted NaN/bool/string
numerics, and container metadata (sensitive fields riding) was
stored and echoed. This module only judges shapes, fail-closed.

Experiment-check-b residual: every judgement is exact-type (evil
str/float/int/list/dict subclass hooks never run and never fake a
metric/status), secret-shaped and bidi/control text never rides
identity/text/params (embedded secret in a path counts), camelCase
credential keys (privateKey/apiKey/authToken) are sensitive, huge
ints read non-finite instead of OverflowError, and cleaning carries
a node budget so a shared-DAG params blob cannot hang traversal.

Mlops-check-b residual: feature type shapes (text/embedding/list/
map) judge exact and secret-free here too; terminal-state and
stage-uniqueness rules live with their registries, reading enum
state only through ``enum_or`` identity, never ``==`` hooks.
"""
from __future__ import annotations

import math
import re
import unicodedata
from typing import Any, Optional

from src.common.redaction import contains_secret

MAX_ITEMS = 1000
MAX_TEXT = 10000
MAX_DEPTH = 4
MAX_NODES = 10000
MAX_SCAN = 10000
_SENSITIVE_NORM = {
    "token", "password", "passwd", "secret", "apikey", "xapikey",
    "authorization", "credential", "credentials", "privatekey",
    "accesstoken", "refreshtoken", "authtoken", "bearertoken",
    "clientsecret", "cookie", "cookies", "session", "sessionid",
    "bearer",
}
_SENSITIVE_SUFFIXES = (
    "apikey", "privatekey", "clientsecret", "accesstoken",
    "refreshtoken", "authtoken", "bearertoken", "password",
    "passwd", "secret", "credential", "credentials",
)


def _bad_text(value: str) -> bool:
    if any(unicodedata.category(ch) in ("Cc", "Cf", "Cs")
           and ch not in "\n\t" for ch in value):
        return True
    try:  # nosemgrep: jarvis-swallow-exception-return-success
        value.encode("utf-8")
    except UnicodeEncodeError:
        return True
    return len(value) >= 8 and contains_secret(value)


def identity(value: Any) -> str:
    """Real identity text or '' (exact str, no secret/bidi/control)."""
    if type(value) is not str or len(value) > 500:
        return ""
    cleaned = value.strip()
    if not cleaned or len(cleaned) > 500 or _bad_text(cleaned):
        return ""
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in cleaned):
        return ""
    return cleaned


def identity_or_raise(value: Any, name: str) -> str:
    text = identity(value)
    if not text:
        raise ValueError(f"{name} must be real text")
    return text


def lookup_key(value: Any) -> Optional[str]:
    """Judged lookup key or None (unhashable/garbage reads missing)."""
    return identity(value) or None


def text(value: Any, default: str = "") -> str:
    """Real text (exact, bounded, secret/bidi-free) or the default."""
    if type(value) is not str or len(value) > MAX_TEXT:
        return default
    return default if _bad_text(value) else value


def text_list(value: Any) -> list:
    """Judged text list; a bare string is ONE item, never widened."""
    if value is None:
        return []
    if type(value) is str:
        raw = [value]
    elif type(value) in (list, tuple):
        raw = value[:MAX_SCAN]
    elif type(value) in (set, frozenset):
        raw = list(value)[:MAX_SCAN]
    else:
        return []
    out = []
    seen = set()
    for item in raw:
        item_text = identity(item)
        if item_text and item_text not in seen:
            seen.add(item_text)
            out.append(item_text)
        if len(out) >= MAX_ITEMS:
            break
    return out


def enum_or_raise(value: Any, enum_cls: Any, name: str) -> Any:
    """Enum member, or an exact value string naming one; else raise."""
    if type(value) is enum_cls:
        return value
    if type(value) is str:
        for member in enum_cls:
            if type(member.value) is str and member.value == value:
                return member
    raise ValueError(f"{name} must be a valid {enum_cls.__name__}")


def enum_or(value: Any, enum_cls: Any, default: Any) -> Any:
    try:
        return enum_or_raise(value, enum_cls, "value")
    except ValueError:
        return default


def enum_text(value: Any, enum_cls: Any) -> str:
    """Stored enum read: member/value-string -> value, else unknown."""
    member = enum_or(value, enum_cls, None)
    return member.value if member is not None else "unknown"


def finite_or_none(value: Any) -> Optional[float]:
    """Finite exact number (never bool/string/subclass/huge) or None."""
    if type(value) not in (int, float):
        return None
    try:
        number = float(value)
    except (OverflowError, ValueError):
        return None
    return number if math.isfinite(number) else None


def metric_or_raise(value: Any, name: str = "metric value") -> float:
    number = finite_or_none(value)
    if number is None:
        raise ValueError(f"{name} must be a finite number")
    return number


def metric_map(value: Any) -> dict:
    """Judged metric map; non-dict raises, garbage entries drop."""
    if value is None:
        return {}
    if type(value) is not dict:
        raise TypeError("metrics must be a mapping")
    out = {}
    for key, item in list(dict.items(value))[:MAX_SCAN]:
        key_text = identity(key)
        number = finite_or_none(item)
        if key_text and number is not None:
            out[key_text] = number
        if len(out) >= MAX_ITEMS:
            break
    return out


def _sensitive_key(key: str) -> bool:
    norm = re.sub(r"[^a-z0-9]", "", key.strip().lower())
    return norm in _SENSITIVE_NORM or norm.endswith(_SENSITIVE_SUFFIXES)


class _MlopsDrop:
    pass


_DROP = _MlopsDrop()


def clean_value(value: Any, depth: int = 0,
                _budget: Optional[list] = None) -> Any:
    """Bounded JSON-like copy, or the _DROP sentinel for garbage.

    Exact types only; non-finite/huge numbers, secret/bidi text,
    sensitive keys and over-deep/over-wide/shared-DAG containers
    never store, echo, or hang traversal (node budget).
    """
    if _budget is None:
        _budget = [MAX_NODES]
    if _budget[0] <= 0:
        return _DROP
    _budget[0] -= 1
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        return value if abs(value) <= 10 ** 18 else _DROP
    if type(value) is float:
        return value if math.isfinite(value) else _DROP
    if type(value) is str:
        cleaned = text(value, "\x00drop")
        return cleaned if cleaned != "\x00drop" else _DROP
    if depth >= MAX_DEPTH:
        return _DROP
    if type(value) is dict:
        out = {}
        for key, item in list(dict.items(value))[:MAX_ITEMS]:
            key_text = identity(key)
            if not key_text or _sensitive_key(key_text):
                continue
            cleaned = clean_value(item, depth + 1, _budget)
            if cleaned is not _DROP:
                out[key_text] = cleaned
            if _budget[0] <= 0:
                break
        return out
    if type(value) in (list, tuple):
        out = []
        for item in value[:MAX_ITEMS]:
            cleaned = clean_value(item, depth + 1, _budget)
            if cleaned is not _DROP:
                out.append(cleaned)
            if _budget[0] <= 0:
                break
        return out
    return _DROP


def params_map(value: Any) -> dict:
    """Judged params/metadata map; non-dict raises."""
    if value is None:
        return {}
    if type(value) is not dict:
        raise TypeError("params must be a mapping")
    cleaned = clean_value(value)
    return cleaned if type(cleaned) is dict else {}


def step_int(value: Any, name: str) -> int:
    if type(value) is not int:
        raise TypeError(f"{name} must be an integer")
    if value < 0 or value > 10 ** 9:
        raise ValueError(f"{name} out of range")
    return value


def count_or(value: Any, default: int, *, maximum: int = 10 ** 7) -> int:
    """Exact int count in [0, maximum], else the default."""
    if type(value) is not int:
        return default
    return value if 0 <= value <= maximum else default


def valid_range(value: Any) -> Optional[tuple]:
    """Finite (low, high) with low <= high, else None."""
    if type(value) not in (list, tuple) or len(value) != 2:
        return None
    low = finite_or_none(value[0])
    high = finite_or_none(value[1])
    if low is None or high is None:
        return None
    return (min(low, high), max(low, high))


def shape_list(value: Any) -> Optional[list]:
    if value is None:
        return None
    if type(value) not in (list, tuple) or len(value) > 32:
        return None
    out = []
    for item in value:
        if type(item) is not int or item < -1 or item > 10 ** 9:
            return None
        out.append(item)
    return out


def text_ok(value: Any) -> bool:
    """Exact bounded secret/bidi-free text (empty allowed)."""
    return type(value) is str and len(value) <= MAX_TEXT \
        and not _bad_text(value)


def embedding_ok(value: Any) -> bool:
    """Exact bounded list/tuple of finite numbers, non-empty."""
    if type(value) not in (list, tuple) \
            or not 1 <= len(value) <= MAX_SCAN:
        return False
    return all(finite_or_none(item) is not None for item in value)


def clean_equal(value: Any) -> bool:
    """Value survives bounded cleaning unchanged (no secret ride).

    Sensitive keys, secret/bidi text, non-finite/huge numbers and
    over-deep/shared-DAG containers clean to something else (or
    drop), so equality is the fail-closed shape judgement for
    list/map feature values.
    """
    if type(value) not in (list, tuple, dict):
        return False
    cleaned = clean_value(value)
    if cleaned is _DROP:
        return False
    if type(value) is tuple:
        return cleaned == list(value)
    return cleaned == value
