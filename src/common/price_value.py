"""Price judgement authority (price-sweep 2026-12-26;
dual338 A).

One place decides whether a price may be used for routing,
costing or quoting. Unknown/garbage price is None -- never 0,
never NaN (NaN comparisons are False, so a NaN price wins
``min`` races unpredictably and poisons totals), never bool
(True is not a 1-unit price), never negative.

Numeric verdicts (token price, per-1m normalisation) live
in the TS core ``price.value``
(sidecar/src/price-value-judgement.ts); this module keeps
probes only (kind + float() repr; provider names never
cross IPC, the flat-price table lookup stays local).
Core unavailable reads fail closed: unknown price None,
never a fabricated 0. Former Python verdicts deleted.
"""
from __future__ import annotations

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

_PRICING_KEYS = (
    "input_per_1m", "input_per_1k",
    "output_per_1m", "output_per_1k",
    "per_1k", "cost_per_1k",
)


def _judge(method: str, params: dict):
    from src.dual_engine.price_value_judgement import judge

    try:
        verdict = judge(method, "global_legacy", params)
    except Exception:
        return None
    return verdict if isinstance(verdict, dict) else None


def _num_fact(value: Any) -> dict:
    """Probe: kind + float() repr string; verdict in TS."""
    if value is None:
        return {"kind": "none", "value": None}
    if isinstance(value, bool):
        return {"kind": "bool_true" if value else "bool_false",
                "value": None}
    if isinstance(value, str):
        return {"kind": "str", "value": None}
    if not isinstance(value, (int, float)):
        return {"kind": "invalid", "value": None}
    try:
        return {"kind": "value", "value": repr(float(value))}
    except (TypeError, ValueError, OverflowError):
        return {"kind": "invalid", "value": None}


def _verdict_number(method: str, params: dict) -> Optional[float]:
    verdict = _judge(method, params)
    raw = verdict.get("value") if verdict else None
    if not isinstance(raw, str):
        return None
    try:
        return float(raw)
    except ValueError:
        return None


def token_price_or_none(value: Any) -> Optional[float]:
    """Strict numeric price >= 0 finite, else None."""
    return _verdict_number("token", {"value": _num_fact(value)})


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
        params = {"pricing_kind": "invalid", "fields": {}}
    else:
        params = {
            "pricing_kind": "dict",
            "fields": {key: _num_fact(pricing.get(key))
                       for key in _PRICING_KEYS},
        }
    return _verdict_number("per_1m", params)
