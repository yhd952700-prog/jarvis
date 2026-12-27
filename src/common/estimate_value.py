"""Estimate judgement authority (estimate-check 20261227).

Sole authority for estimate-surface shapes: routing cost/latency
estimates and training-cost estimates. Delegates token counts to
router_value -- no second copy. Garbage/tampered fields never crash an estimate, never
read NaN/inf/negative/bool-as-number; unknown training cost
reads None (refuse), never a fabricated 0.
"""
from __future__ import annotations

from typing import Any, Optional

import math

from src.common.router_value import MAX_TOKENS_ESTIMATE, count

MAX_EPOCHS = 1000
DEFAULT_LATENCY_MS = 500.0


def token_estimate_or_zero(value: Any) -> int:
    """Judged token estimate; garbage/tampered reads 0."""
    try:
        return count(value, "estimated_tokens", MAX_TOKENS_ESTIMATE)
    except (ValueError, TypeError):
        return 0


def _finite_nonnegative(value: Any) -> Optional[float]:
    # Same shape rule as Pricing.__post_init__: real finite
    # number >= 0, never bool/str/container. Local because an
    # estimate must not collapse to 0/default when the TS money
    # core is unavailable; money judgement for caps/spend stays
    # with money_amount.
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if math.isfinite(value) and value >= 0 else None


def price_or_zero(value: Any) -> float:
    """Judged per-1k price; garbage/NaN/negative/bool reads 0."""
    checked = _finite_nonnegative(value)
    return 0.0 if checked is None else checked


def latency_base_or_default(value: Any) -> float:
    """Judged base latency ms; garbage reads the 500ms default."""
    checked = _finite_nonnegative(value)
    return DEFAULT_LATENCY_MS if checked is None else checked


def context_tokens_or_zero(value: Any) -> int:
    return token_estimate_or_zero(value)


def epochs_or_none(value: Any) -> Optional[int]:
    """Training epochs: bounded int, <=0 clamps to 1 (legacy),
    garbage/bool/float/astronomical reads None (unknown)."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if value > MAX_EPOCHS:
        return None
    return max(1, value)


def snapshot_jsonl_or_none(snapshot: Any) -> Optional[str]:
    """Dataset snapshot jsonl text; garbage shape reads None.
    A dict without jsonl keeps the legacy empty-text reading."""
    if not isinstance(snapshot, dict):
        return None
    jsonl = snapshot.get("jsonl", "")
    return jsonl if isinstance(jsonl, str) else None
