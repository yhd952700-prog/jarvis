"""Refresh shape judgement sole authority (refresh-check 2026-12-27).

Probes before fix: health snapshot refresh read a tampered
``snapshot_at=inf`` as fresh forever, crashed on container stamps,
let ``in_flight="false"`` block refresh forever, crashed on
non-dict snapshots/results and left single-flight stuck True;
``failed_at=inf`` backed dependency/build-info refresh off
forever; ``_run_refresh`` garbage timeout crashed ``wait_for``
(NaN/inf read as no timeout); the owner-allowlist cache split a
bare-string ``hosts`` into single characters (and ``entries``
likewise); external-request ``_refresh_flags`` crashed on
container floor/qty/margin/catalog rows and rode a container
``target_currency`` (secret fields included) into flags.

Shape only: a snapshot stamp is a finite epoch not in the future
(garbage/future reads as no snapshot, never fresh); single-flight
is only real True; failure backoff only inside its window from a
judged past stamp; snapshots/results are dicts (dependency
``missing`` a list of dict rows); a refresh timeout is a finite
positive number (garbage reads the caller's default, huge clamps);
allowlist cache hosts are a real collection of text (a bare
string is garbage, never split) and entries dict rows; flag
refresh inputs are judged decimals/rows -- anything unjudgeable
fails closed (below floor), never crashes, never repr-rides.
"""
from __future__ import annotations

import math
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Optional, Set, Tuple

__all__ = [
    "allowlist_cache_or_none",
    "backoff_active",
    "clean_dependency_check",
    "decimal_or_none",
    "in_flight",
    "quantity_or_none",
    "refresh_timeout",
    "snapshot_age",
    "snapshot_dict",
]

MAX_REFRESH_TIMEOUT = 3600.0
_MAX_HOSTS = 4096
_MAX_HOST_LEN = 253


def _finite_number(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    out = float(value)
    return out if math.isfinite(out) else None


def snapshot_age(stamp: Any, now: float) -> Optional[float]:
    """Age of a judged past epoch stamp; garbage/future -> None."""
    at = _finite_number(stamp)
    if at is None or at <= 0 or at > now:
        return None
    return now - at


def in_flight(value: Any) -> bool:
    """Single-flight flag: only real True blocks a refresh."""
    return value is True


def backoff_active(failed_at: Any, now: float, window: float) -> bool:
    """Failure backoff only from a judged past stamp in-window."""
    age = snapshot_age(failed_at, now)
    return age is not None and age <= window


def snapshot_dict(value: Any) -> Dict[str, Any]:
    """Snapshot/result copy: dicts only, garbage reads empty."""
    return dict(value) if isinstance(value, dict) else {}


def clean_dependency_check(value: Any) -> Optional[Dict[str, Any]]:
    """Dependency check copy: dict with dict ``missing`` rows only."""
    if not isinstance(value, dict):
        return None
    copied = dict(value)
    missing = value.get("missing")
    copied["missing"] = (
        [dict(item) for item in missing if isinstance(item, dict)]
        if isinstance(missing, (list, tuple)) else [])
    return copied


def refresh_timeout(value: Any, default: float) -> float:
    """Refresh timeout: finite positive number, else default; clamp."""
    judged = _finite_number(value)
    if judged is None or judged <= 0:
        return default
    return min(judged, MAX_REFRESH_TIMEOUT)


def allowlist_cache_or_none(
        hosts: Any, entries: Any
) -> Optional[Tuple[Set[str], List[Dict[str, Any]]]]:
    """Cleaned allowlist cache, or None when the shape is garbage
    (caller reloads from file, fail-closed). A bare-string hosts
    is garbage -- never split into characters."""
    if isinstance(hosts, (str, bytes)) or not isinstance(
            hosts, (set, frozenset, list, tuple)):
        return None
    if not isinstance(entries, (list, tuple)):
        return None
    clean_hosts = {
        host for host in hosts
        if isinstance(host, str) and host.strip()
        and len(host) <= _MAX_HOST_LEN
    }
    if len(clean_hosts) > _MAX_HOSTS:
        return None
    clean_entries = [dict(item) for item in entries
                     if isinstance(item, dict)]
    return clean_hosts, clean_entries


def decimal_or_none(value: Any) -> Optional[Decimal]:
    """Judged finite decimal from text/number; garbage -> None."""
    if isinstance(value, bool) or isinstance(value, (list, dict, set)):
        return None
    if isinstance(value, Decimal):
        out = value
    elif isinstance(value, (int, float)):
        if isinstance(value, float) and not math.isfinite(value):
            return None
        out = Decimal(str(value))
    elif isinstance(value, str):
        text = value.strip()
        if not text or "_" in text:
            return None
        try:
            out = Decimal(text)
        except InvalidOperation:
            return None
    else:
        return None
    if not out.is_finite() or abs(out) > Decimal("1e15"):
        return None
    return out


def quantity_or_none(value: Any) -> Optional[Decimal]:
    """Judged non-negative quantity (qty/moq); garbage -> None."""
    out = decimal_or_none(value)
    if out is None or out < 0:
        return None
    return out
