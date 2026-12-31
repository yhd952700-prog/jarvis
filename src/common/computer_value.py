"""Computer-control shape judgement sole authority (computer-check).

Guard/backend decisions stay with ``src.computer.guard`` and the
backends; this module only judges shapes at their boundaries.
Before this, a bare-string allowlist split per character (target
``n`` allowed by ``"notepad"``), ``allow_fake="false"`` created the
fake backend, NaN failure/observation limits silently disabled the
circuit breaker and freshness gate, forbidden-param scans hung on
cyclic params, and fake/browser surfaces echoed typed plaintext.
Label/flag/time judgement delegates to ``action_value``; rate
limits stay with ``rate_value``.
"""
from __future__ import annotations

import math
from typing import Any, Callable, Optional, Tuple

from .action_value import clean_text, finite_time_or_none, flag_or_false
from src.common.policy_value import exact_dict_copy

MAX_LABEL = 512
MAX_TEXT = 100000


def label_or_empty(value: Any, high: int = MAX_LABEL) -> str:
    """Single-line bounded label; containers/garbage read empty."""
    if type(high) is not int:
        return ""
    if not isinstance(value, str):
        return ""
    text = value.strip()
    if not text or len(text) > high or "\x00" in text:
        return ""
    if any(ord(ch) < 32 and ch not in "\t" for ch in text):
        return ""
    return text


def normalized_labels(value: Any) -> Tuple[str, ...]:
    """Bare string is ONE label; list/tuple/set items judged.

    Never iterate a string per character and never ``str()`` a
    container into a repr identity.
    """
    if isinstance(value, str):
        items = [value]
    elif type(value) in (list, tuple, set, frozenset):
        items = list(value)
    else:
        return ()
    out = []
    for item in items:
        label = label_or_empty(item).lower()
        if label and label not in out:
            out.append(label)
    return tuple(out)


def markers_or_default(value: Any,
                       default: Tuple[str, ...]) -> Tuple[str, ...]:
    """Forbidden markers: explicit empty stays empty (configured),
    garbage/None falls back to the shipped default (fail-closed)."""
    if type(value) in (list, tuple, set, frozenset) and not value:
        return ()
    markers = normalized_labels(value)
    return markers if markers else tuple(default)


def positive_int_or_default(value: Any, default: int, *,
                            high: int = 100000) -> int:
    if type(value) is not int:
        return default
    return value if type(high) is int and 1 <= value <= high \
        else default


def finite_seconds_or_default(value: Any, default: float, *,
                              low: float = 0.1, high: float = 86400.0) -> float:
    number = finite_time_or_none(value)
    lo_n, hi_n = finite_time_or_none(low), finite_time_or_none(high)
    if number is None or lo_n is None or hi_n is None \
            or not lo_n <= number <= hi_n:
        judged = finite_time_or_none(default)
        return judged if judged is not None else 0.0
    return number


def clock_reading(clock: Any, fallback: Callable[[], float]) -> Optional[float]:
    """Finite clock reading or None; garbage clock uses fallback."""
    fn = clock if callable(clock) else fallback
    try:
        return finite_time_or_none(fn())
    except Exception:
        try:
            return finite_time_or_none(fallback())
        except Exception:
            return None


def strict_coord(value: Any) -> Optional[int]:
    """Real int (or integral float) coordinate; bool/fraction refuse."""
    if type(value) is int:
        return value if abs(value) <= 100000 else None
    if type(value) is float and math.isfinite(value) \
            and value == int(value) and abs(value) <= 100000:
        return int(value)
    return None


def text_or_none(value: Any, high: int = MAX_TEXT) -> Optional[str]:
    if type(high) is not int:
        return None
    if not isinstance(value, str) or len(value) > high or "\x00" in value:
        return None
    return value


clean_mapping = exact_dict_copy


def collect_marker_text(params: Any) -> Optional[str]:
    """Cycle-safe bounded marker haystack, or None for garbage params.

    Keys and string values only; containers are never repr-scanned
    and a cyclic structure cannot hang the approval gate.
    """
    if params is None:
        return ""
    if type(params) is not dict:
        return None
    parts = []
    seen = set()
    stack = [params]
    budget = 10000
    while stack and budget > 0:
        budget -= 1
        node = stack.pop()
        if type(node) is dict:
            if id(node) in seen:
                continue
            seen.add(id(node))
            for key, value in node.items():
                if type(key) is str:
                    parts.append(key)
                stack.append(value)
        elif type(node) in (list, tuple, set, frozenset):
            if id(node) in seen:
                continue
            seen.add(id(node))
            stack.extend(node)
        elif type(node) is str:
            parts.append(node)
    return " ".join(parts).lower()


def forbidden_keys(params: Any, forbidden: frozenset) -> set:
    """Cycle-safe forbidden-key scan incl. sets; keys judged as text."""
    # Garbage forbidden set fails closed: every key reads forbidden.
    match_all = type(forbidden) not in (frozenset, set, tuple, list)
    found = set()
    seen = set()
    stack = [params]
    budget = 10000
    while stack and budget > 0:
        budget -= 1
        node = stack.pop()
        if type(node) is dict:
            if id(node) in seen:
                continue
            seen.add(id(node))
            for key, value in node.items():
                if type(key) is str:
                    normalized = key.strip().lower().lstrip("-")
                    if match_all or normalized in forbidden:
                        found.add(normalized)
                stack.append(value)
        elif type(node) in (list, tuple, set, frozenset):
            if id(node) in seen:
                continue
            seen.add(id(node))
            stack.extend(node)
        elif type(node) is str:
            normalized = node.strip().lower().lstrip("-")
            if match_all or normalized in forbidden:
                found.add(normalized)
    return found


__all__ = [
    "clean_mapping", "clean_text", "clock_reading", "collect_marker_text",
    "finite_seconds_or_default", "flag_or_false", "forbidden_keys",
    "label_or_empty", "markers_or_default", "normalized_labels",
    "positive_int_or_default", "strict_coord", "text_or_none",
]
