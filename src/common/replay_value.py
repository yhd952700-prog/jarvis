"""Replay surface shape judgement sole authority
(replay-check 20261226).

Automation replay rows were cleaned on the rebuild path
(automation-check) but direct construction rode garbage:
bare-string stages split per character, container action/
target, banana sha/result, NaN timestamps and token params
all rode into to_dict, SessionReplay steps="abc" crashed
derive, AuditReplay passed a garbage limit to the store,
read chain_verified="false" as verified for the warning,
and params token/approval_id rode out.  Evolution replay
folded a container approver to ok=True and counted a
bare-string history per character; ops task replay repr'd
a container task id and rode container event fields (and
crashed on garbage verdict steps).  Read faces clean;
generic judgement delegates to automation/memory/action
authorities, sensitive-key stripping to memory_value.

replay-check-b: evil-eq result/reversibility counted as every
outcome (fake frozen), evil dict forged a sha, evil int verdict
index escaped its range, evil float metric read finite, giant
int metric crashed, history/errors/steps were unbounded, and a
tampered ReplayStep subclass property crashed derive echoing.
Exact types only, canonical literals, bounded scans.
"""
from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Optional, Tuple

from .automation_value import (
    clean_count_or_zero, clean_label, clean_timestamp,
    identity_or_none, verdict_flag,
)
from .memory_value import clean_context

__all__ = [
    "clean_count_or_zero", "clean_label", "clean_replay_params",
    "clean_timestamp", "identity_or_none", "judged_history",
    "judged_limit_or_none", "judged_metric_or_none",
    "judged_errors", "judged_result", "judged_reversibility",
    "judged_sha256",
    "judged_str_tuple", "judged_verdict_steps",
    "judged_warnings", "verdict_flag",
]

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_RESULTS = ("pending", "rejected", "executed", "failed",
            "rolled_back", "rollback_failed")


def judged_sha256(value: Any) -> Optional[str]:
    if type(value) is dict:
        value = value.get("sha256")
    if type(value) is str and _SHA256.match(value):
        return value
    return None


def judged_result(value: Any) -> str:
    if type(value) is not str:
        return "pending"
    for result in _RESULTS:
        if value == result:
            return result
    return "pending"


def judged_reversibility(value: Any) -> Optional[str]:
    if type(value) is not str:
        return None
    for item in ("reversible", "irreversible"):
        if value == item:
            return item
    return None


def _cap(value: Any, default: int, high: int) -> int:
    if type(value) is not int or type(high) is not int:
        return default
    return max(0, min(high, value))


def judged_str_tuple(value: Any, cap: int = 256) -> Tuple[str, ...]:
    """Bare strings never split; garbage items drop."""
    if type(value) not in (list, tuple):
        return ()
    out = []
    for item in value[:_cap(cap, 256, 10000)]:
        label = clean_label(item, 64)
        if label:
            out.append(label)
    return tuple(out)


def judged_errors(value: Any) -> Tuple[str, ...]:
    if type(value) not in (list, tuple):
        return ()
    return tuple(
        sha for sha in (judged_sha256(e) for e in value[:256])
        if sha)


def judged_warnings(value: Any) -> List[str]:
    return list(judged_str_tuple(value, 64))


def clean_replay_params(value: Any) -> Dict[str, Any]:
    if type(value) is not dict:
        return {}
    try:
        return clean_context(value)
    except ValueError:
        return {}


def judged_limit_or_none(value: Any,
                         cap: int = 100000) -> Optional[int]:
    if value is None or type(value) is not int:
        return None
    count = clean_count_or_zero(value)
    return min(_cap(cap, 100000, 1000000), count) \
        if count > 0 else None


def judged_history(value: Any) -> List[Any]:
    """Bare-string history is not a row list; bounded scan."""
    if type(value) in (list, tuple):
        return list(value[:10000])
    return []


def judged_metric_or_none(value: Any) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    try:
        number = float(value)
    except (OverflowError, ValueError):
        return None
    return number if math.isfinite(number) else None


def judged_verdict_steps(
        value: Any, rows: int) -> List[Tuple[int, int]]:
    """(step, index) pairs from a verdict; garbage drops,
    out-of-range index never crashes the read face."""
    if type(value) not in (list, tuple) or type(rows) is not int:
        return []
    out: List[Tuple[int, int]] = []
    for kept in value[:10000]:
        if type(kept) is not dict:
            continue
        step = kept.get("step")
        index = kept.get("index")
        if type(step) is not int or type(index) is not int:
            continue
        if not 0 <= index < rows:
            continue
        out.append((step, index))
    return out
