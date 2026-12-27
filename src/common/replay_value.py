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
    "judged_result", "judged_reversibility", "judged_sha256",
    "judged_str_tuple", "judged_verdict_steps",
    "judged_warnings", "verdict_flag",
]

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_RESULTS = ("pending", "rejected", "executed", "failed",
            "rolled_back", "rollback_failed")


def judged_sha256(value: Any) -> Optional[str]:
    if isinstance(value, dict):
        value = value.get("sha256")
    if isinstance(value, str) and _SHA256.match(value):
        return value
    return None


def judged_result(value: Any) -> str:
    return value if value in _RESULTS else "pending"


def judged_reversibility(value: Any) -> Optional[str]:
    return value if value in ("reversible", "irreversible") else None


def judged_str_tuple(value: Any, cap: int = 256) -> Tuple[str, ...]:
    """Bare strings never split; garbage items drop."""
    if isinstance(value, (str, bytes)) or not isinstance(
            value, (list, tuple)):
        return ()
    out = []
    for item in value[:cap]:
        label = clean_label(item, 64)
        if label:
            out.append(label)
    return tuple(out)


def judged_warnings(value: Any) -> List[str]:
    return list(judged_str_tuple(value, 64))


def clean_replay_params(value: Any) -> Dict[str, Any]:
    if not isinstance(value, dict):
        return {}
    try:
        return clean_context(value)
    except ValueError:
        return {}


def judged_limit_or_none(value: Any,
                         cap: int = 100000) -> Optional[int]:
    if value is None:
        return None
    count = clean_count_or_zero(value)
    # garbage/bool/float/str read 0 in clean_count; only a
    # true positive int is a real limit, else no limit.
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return min(cap, count) if count > 0 else None


def judged_history(value: Any) -> List[Any]:
    """Bare-string history is not a row list."""
    if isinstance(value, (list, tuple)):
        return list(value)
    return []


def judged_metric_or_none(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(
            value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def judged_verdict_steps(
        value: Any, rows: int) -> List[Tuple[int, int]]:
    """(step, index) pairs from a verdict; garbage drops,
    out-of-range index never crashes the read face."""
    if not isinstance(value, (list, tuple)):
        return []
    out: List[Tuple[int, int]] = []
    for kept in value[:10000]:
        if not isinstance(kept, dict):
            continue
        step = kept.get("step")
        index = kept.get("index")
        if isinstance(step, bool) or not isinstance(step, int):
            continue
        if isinstance(index, bool) or not isinstance(index, int):
            continue
        if not 0 <= index < rows:
            continue
        out.append((step, index))
    return out
