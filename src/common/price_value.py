"""Price judgement authority (price-sweep 2026-12-26).

One place decides whether a price may be used for routing,
costing or quoting. Unknown/garbage price is None -- never 0,
never NaN (NaN comparisons are False, so a NaN price wins
``min`` races unpredictably and poisons totals), never bool
(True is not a 1-unit price), never negative.
"""
from __future__ import annotations

import math
from typing import Any, Optional

# Legacy flat provider table, USD per 1k tokens (src.cost).
# Mock/self-host are known-free (0.0), not unknown and never
# priced at a fabricated cloud rate.
PROVIDER_FLAT_PRICE_PER_1K = {
    "openai": 0.002,
    "anthropic": 0.003,
    "google": 0.0025,
    "self_host": 0.0,
    "mock": 0.0,
}


def token_price_or_none(value: Any) -> Optional[float]:
    """Strict numeric price >= 0 finite, else None."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    out = float(value)
    return out if math.isfinite(out) and out >= 0 else None


def provider_flat_price_or_none(provider: Any) -> Optional[float]:
    """Flat per-1k price by provider name/value, else None."""
    name = getattr(provider, "value", provider)
    if not isinstance(name, str):
        return None
    return PROVIDER_FLAT_PRICE_PER_1K.get(name.strip().lower())


def model_price_per_1m_or_none(pricing: Any) -> Optional[float]:
    """Comparable model price normalized to USD per 1m tokens.

    Input/output dimensions are separate; a dimension given in
    both per-1m and per-1k form counts once (per-1m wins), the
    two unit forms are never summed. Any present known key with
    an invalid value makes the whole price unknown.
    """
    if not isinstance(pricing, dict):
        return None
    total = 0.0
    found = False
    for dim in ("input", "output"):
        per_1m = pricing.get(f"{dim}_per_1m")
        per_1k = pricing.get(f"{dim}_per_1k")
        for raw in (per_1m, per_1k):
            if raw is not None and token_price_or_none(raw) is None:
                return None
        if per_1m is not None:
            total += float(per_1m)
            found = True
        elif per_1k is not None:
            total += float(per_1k) * 1000.0
            found = True
    for key in ("per_1k", "cost_per_1k"):
        raw = pricing.get(key)
        if raw is not None:
            if token_price_or_none(raw) is None:
                return None
            if not found:
                total += float(raw) * 1000.0
                found = True
            break
    return total if found and math.isfinite(total) else None
