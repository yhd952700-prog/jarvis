"""Candidate shape judgement sole authority (candidate-check 20261226,
pick-check 20261227 residual).

Model-pick candidates read caller/stored shapes where a wrong reading
turns auto-pick on from the string "false", splits a bare candidate
string into single characters, rides a container model id/name into
the pick reason as a repr, picks an identity-less candidate at a
negative price, or rides extra secret keys through the pool. Shapes
only, fail-closed; which candidate wins stays with the TS model-pick
core. Labels delegate catalog_value.
"""
from __future__ import annotations
import math
from pathlib import Path
from typing import Any, Optional
from src.common.catalog_value import label_or_none

MAX_CANDIDATES = 256
MAX_TEXT = 200_000
_PRICE_SOURCES = ("registry", "catalog_proxy", "unknown")


def enabled_flag(value: Any) -> bool:
    """Write-side switch: only exact True turns auto-pick on."""
    return value is True


def stored_enabled(value: Any) -> bool:
    """Stored switch: exact True or legacy integer 1 only."""
    return value is True or (type(value) is int and value == 1)


def path_or_none(value: Any) -> Optional[str]:
    if type(value) is Path:
        value = str(value)
    if type(value) is not str or not value or len(value) > 4096:
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        return None
    return value


def text_or_empty(value: Any) -> str:
    if type(value) is not str:
        return ""
    return value[:MAX_TEXT]


def price_or_none(value: Any) -> Optional[float]:
    """Exact finite non-negative price; garbage reads unknown."""
    if type(value) not in (int, float):
        return None
    price = float(value)
    if not math.isfinite(price) or price < 0:
        return None
    return price


def judged_candidate(value: Any) -> Optional[dict]:
    if type(value) is not dict:
        return None
    model_id = value.get("model_id")
    model_name = value.get("model_name")
    if type(model_id) is not str or type(model_name) is not str:
        return None
    model_id = label_or_none(model_id)
    model_name = label_or_none(model_name)
    if model_id is None or model_name is None:
        return None
    source = value.get("price_source")
    return {
        "model_id": model_id,
        "model_name": model_name,
        "price_per_1k_tokens": price_or_none(value.get("price_per_1k_tokens")),
        "price_source": source if source in _PRICE_SOURCES else "unknown",
    }


def judged_pool(value: Any) -> list:
    if type(value) not in (list, tuple):
        return []
    out: list = []
    seen: set = set()
    for item in value[:MAX_CANDIDATES * 4]:
        candidate = judged_candidate(item)
        if candidate is None or candidate["model_id"] in seen:
            continue
        seen.add(candidate["model_id"])
        out.append(candidate)
        if len(out) >= MAX_CANDIDATES:
            break
    return out


__all__ = ["MAX_CANDIDATES", "enabled_flag", "stored_enabled",
           "path_or_none", "text_or_empty", "price_or_none",
           "judged_candidate", "judged_pool"]
