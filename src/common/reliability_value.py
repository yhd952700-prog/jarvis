"""Reliability shape judgement sole authority (reliability-check
2026-12-26, docs/RELIABILITY-CHECK-20261226.md).

Shape judgement for the self-heal watchdog and reliability tracing
faces only: component state/detail/pid/counts, auto-restart state
sets, estop/clock readings, span/tracer names and OTel attribute
values. Circuit/failover/resilience/uptime/metrics/checkpoint/
chaos/deletion/journal judgement stays with its own authority.

Before this, a bare-string ``auto_restart_states="down"`` matched
state ``"d"`` by substring and restarted; a raising estop probe
crashed the whole watchdog and ``"false"`` blocked restarts; a NaN
clock filtered the restart history empty every round so the
bounded-restart budget never exhausted; container state/detail/
pid/counts rode verbatim (repr, token fields) into the report and
ops ledger; unhashable component ids and garbage components
crashed ``check_once``; span attributes as a bare string crashed,
container span/tracer names and non-string attribute keys crashed
span enter/exit, and NaN/inf/unbounded-list attribute values were
fed to the OTel SDK.
"""
from __future__ import annotations

import math
import unicodedata
from typing import Any, Dict, Optional, Tuple

STATES = ("ok", "degraded", "down", "unknown")
MAX_DETAIL_CHARS = 500
MAX_IDENTITY_CHARS = 128
MAX_COMPONENTS = 64
MAX_COUNT_ENTRIES = 64
MAX_ATTR_ENTRIES = 64
MAX_ATTR_SEQ = 32
MAX_ATTR_TEXT = 512


def _clean_text(value: Any, cap: int) -> Optional[str]:
    if type(value) is not str or not value.strip() or len(value) > cap:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value):
        return None
    return value


def _judged_identity(value: Any, cap: int) -> Optional[str]:
    """One identity, never a shadow second one (watchdog-check-d).

    Namespace/reserved/homoglyph/Windows-alias spellings beside
    the bare component id each carried their own restart budget
    (triple restart) and secret/bidi/invisible text rode the
    report and ops ledger. Judgement delegates to the approval
    authority; café/Chinese/space labels keep.
    """
    from .approval_value import (
        _component_identity, _mixed_homoglyph, _reserved_identity,
        subject_or_none,
    )

    if type(value) is not str or len(value) > cap:
        return None
    text = subject_or_none(value)
    if text is None or len(text) > cap or _reserved_identity(text) \
            or _mixed_homoglyph(text):
        return None
    if not any(ch.isspace() for ch in text) \
            and not _component_identity(text):
        return None
    return text


def identity_or(value: Any, fallback: str) -> str:
    """Component/span/tracer identity text, else the fallback."""
    return _judged_identity(value, MAX_IDENTITY_CHARS) or fallback


def state_or_unknown(value: Any) -> str:
    if type(value) is str:
        folded = unicodedata.normalize("NFKC", value).strip().lower()
        if folded in STATES:
            return folded
    return "unknown"


def detail_text(value: Any) -> str:
    """Probe detail: real text only, single line, bounded."""
    from .approval_value import text_or_empty

    return text_or_empty(value, MAX_DETAIL_CHARS)


def auto_states(value: Any) -> Tuple[str, ...]:
    """Auto-restart state set; a bare string is ONE state."""
    if type(value) is str:
        state = state_or_unknown(value)
        return (state,) if state != "unknown" else ()
    if type(value) in (list, tuple, set, frozenset):
        out = []
        for item in value:
            state = state_or_unknown(item)
            if state != "unknown" and state not in out:
                out.append(state)
        return tuple(out)
    return ()


def estop_active(value: Any) -> bool:
    """Only a real True is an active emergency stop."""
    return value is True


def clock_or_none(value: Any) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    out = float(value)
    return out if math.isfinite(out) else None


def components_slice(value: Any) -> list:
    """Exact list/tuple only, capped before materializing.

    An evil list subclass __iter__ crashed the whole watchdog and
    list(components)[:cap] copied an unbounded container first
    (reliability-check-b).
    """
    if type(value) in (list, tuple):
        return list(value[:MAX_COMPONENTS])
    return []


def restart_window_hist(value: Any, now: float,
                        window_s: float) -> list:
    """Restart timestamps truly inside the window, judged.

    Future timestamps (stock/injected history, clock stepped back)
    blocked the bounded budget as if a restart had just happened;
    stale entries were presented as in-window count. Only
    0 <= now - t < window counts; scan is bounded.
    """
    if type(value) not in (list, tuple):
        return []
    out = []
    for item in value[-4096:]:
        t = clock_or_none(item)
        if t is not None and 0 <= now - t < window_s:
            out.append(t)
    return out


def pid_or_none(value: Any) -> Optional[int]:
    if type(value) is not int:
        return None
    return value if 0 < value <= 2 ** 31 - 1 else None


def counts_or_none(value: Any) -> Optional[Dict[str, int]]:
    if type(value) is not dict:
        return None
    from .principal_names import shadow_fold_text

    out: Dict[str, int] = {}
    seen = set()
    for key, item in list(dict.items(value))[:MAX_COUNT_ENTRIES]:
        clean = _judged_identity(key, 64)
        if clean is None or type(item) is not int \
                or not 0 <= item <= 10 ** 9:
            continue
        fold = shadow_fold_text(clean)
        if fold in seen:
            return None  # shadow duplicate: no second count claim
        seen.add(fold)
        out[clean] = item
    return out


def _attr_scalar(value: Any) -> Any:
    if type(value) is bool:
        return value
    if type(value) is int:
        return value if abs(value) <= 10 ** 18 else None
    if type(value) is float:
        return value + 0.0 if math.isfinite(value) else None
    if type(value) is str:
        from .approval_value import text_or_empty

        return text_or_empty(value, MAX_ATTR_TEXT) or None
    return None


def otel_attributes(value: Any) -> Dict[str, Any]:
    """OTel-safe attributes: judged keys, finite bounded values."""
    if type(value) is not dict:
        return {}
    from .principal_names import shadow_fold_text

    out: Dict[str, Any] = {}
    seen = set()
    for key, item in list(dict.items(value))[:MAX_ATTR_ENTRIES]:
        clean = _judged_identity(key, MAX_IDENTITY_CHARS)
        if clean is None or shadow_fold_text(clean) in seen:
            continue
        seen.add(shadow_fold_text(clean))
        scalar = _attr_scalar(item)
        if scalar is not None:
            out[clean] = scalar
        elif type(item) in (list, tuple) and len(item) <= MAX_ATTR_SEQ:
            seq = [_attr_scalar(x) for x in item]
            if all(x is not None for x in seq):
                out[clean] = seq
    return out
