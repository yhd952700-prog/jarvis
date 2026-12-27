"""Candidate shape judgement sole authority (candidate-check 20261226).

Model-pick candidates read caller/stored shapes where a wrong reading
turns auto-pick on from the string "false", splits a bare candidate
string into single characters, or rides a container model id/name
into the pick reason as a repr. Shapes only, fail-closed; which
candidate wins stays with the TS model-pick core. Labels delegate
catalog_value, flags delegate bool_value.
"""
from __future__ import annotations
import os
from typing import Any, Optional
from src.common.bool_value import parse_bool
from src.common.catalog_value import label_or_none


def enabled_flag(value: Any) -> bool:
    return parse_bool(value, False)


def path_or_none(value: Any) -> Optional[str]:
    if isinstance(value, os.PathLike):
        try:
            value = os.fspath(value)
        except Exception:
            return None
    if not isinstance(value, str) or not value or "\x00" in value:
        return None
    return value


def text_or_empty(value: Any) -> str:
    return value if isinstance(value, str) else ""


def judged_candidate(value: Any) -> Optional[dict]:
    if not isinstance(value, dict):
        return None
    out = dict(value)
    out["model_id"] = label_or_none(value.get("model_id"))
    out["model_name"] = label_or_none(value.get("model_name"))
    if isinstance(value.get("price_per_1k_tokens"), bool):
        out["price_per_1k_tokens"] = None
    return out


def judged_pool(value: Any) -> list:
    if not isinstance(value, (list, tuple)):
        return []
    return [c for c in (judged_candidate(v) for v in value) if c is not None]


__all__ = ["enabled_flag", "path_or_none", "text_or_empty", "judged_candidate", "judged_pool"]
