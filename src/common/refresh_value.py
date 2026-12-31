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
from src.common.policy_value import exact_dict_copy, finite_number_or_none
from src.common.policy_value import true_bool as _true_bool
in_flight = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)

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


_finite_number = finite_number_or_none


def snapshot_age(stamp: Any, now: float) -> Optional[float]:
    """Age of a judged past epoch stamp; garbage/future -> None."""
    at = _finite_number(stamp)
    if at is None or _finite_number(now) is None \
            or at <= 0 or at > now:
        return None
    return now - at




def backoff_active(failed_at: Any, now: float, window: float) -> bool:
    """Failure backoff only from a judged past stamp in-window."""
    age = snapshot_age(failed_at, now)
    return age is not None and _finite_number(window) is not None \
        and age <= window


snapshot_dict = exact_dict_copy


def clean_dependency_check(value: Any) -> Optional[Dict[str, Any]]:
    """Dependency check copy: dict with dict ``missing`` rows only."""
    if not type(value) is dict:
        return None
    copied = dict(value)
    missing = value.get("missing")
    copied["missing"] = (
        [dict(item) for item in missing if type(item) is dict]
        if type(missing) in (list, tuple) else [])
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
    if isinstance(hosts, (str, bytes)) or type(hosts) not in (set, frozenset, list, tuple):
        return None
    if type(entries) not in (list, tuple):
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
    if isinstance(value, bool) or type(value) in (list, dict, set):
        return None
    if type(value) is Decimal:
        out = value
    elif type(value) in (int, float):
        if type(value) is float and not math.isfinite(value):
            return None
        out = Decimal(str(value))
    elif type(value) is str:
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
