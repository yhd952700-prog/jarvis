"""Reload shape judgement sole authority (reload-check 2026-12-27).

Probes before fix: ModelRegistry.reload never cleared models or
indexes (deleted models stayed, indexes duplicated every reload),
one bad row aborted the rest, garbage cost/status/tags rode into
metadata; PluginManager.reload_all_state kept deleted metadata and
reload_plugin reported success when every stage failed (module-level
reload_plugin returned a coroutine typed as bool); ConfigManager
.reload returned the live final-config dict (caller mutation stuck)
and its failure path called a missing _load_defaults (crash, secret
in the printed warning); ReloadableCache.reload crashed on a
tampered generation; authority_mode served a tampered snapshot
object as the current mode.

Shape only: a model row is a dict with bounded text id/version/
type/name, optional fields judged (finite numbers, real int counts,
text lists -- a bare string is garbage, never split -- metric dicts
of finite floats, whitelisted status); a cache generation is a
non-negative int (garbage reads 0); an authority snapshot is a
whitelisted mode string or nothing.
"""
from __future__ import annotations

import math
import time
from typing import Any, Dict, List, Optional

__all__ = ["clean_model_row", "generation_or_zero", "mode_or_none"]

_MAX_TEXT = 512
_MAX_LIST = 256
_STATUSES = {"registered", "active", "archived", "deprecated"}
_MODES = {"standard", "full"}


def _text(value: Any, limit: int = _MAX_TEXT) -> Optional[str]:
    # registry-check-h: exact str only (evil subclass hooks never run),
    # secret-shaped / bidi / control text is garbage, never stored.
    if type(value) is not str or len(value) > limit * 4:
        return None
    out = value.strip()
    if not out:
        return None
    if any(ord(c) < 32 or ord(c) == 127 or "\u202a" <= c <= "\u202e"
           or "\u2066" <= c <= "\u2069" for c in out):
        return None
    from src.common.redaction import contains_secret
    if contains_secret(out):
        return None
    return out[:limit]


def _text_or_empty(value: Any, limit: int = _MAX_TEXT) -> str:
    return _text(value, limit) or ""


def _finite(value: Any) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    out = float(value)
    return out if math.isfinite(out) else None


def _count(value: Any, default: int, lo: int, hi: int) -> int:
    if type(value) is not int:
        return default
    return max(lo, min(hi, value))


def _text_list(value: Any) -> List[str]:
    if type(value) not in (list, tuple) or len(value) > _MAX_LIST * 4:
        return []
    out: List[str] = []
    for item in value[:_MAX_LIST]:
        text = _text(item, 128)
        if text and text not in out:
            out.append(text)
    return out


def _metrics(value: Any) -> Optional[Dict[str, float]]:
    if type(value) is not dict or len(value) > _MAX_LIST * 4:
        return None
    out: Dict[str, float] = {}
    for key, item in list(value.items())[:_MAX_LIST]:
        name = _text(key, 128)
        number = _finite(item)
        if name and number is not None:
            out[name] = number
    return out


def clean_model_row(row: Any) -> Optional[Dict[str, Any]]:
    """Judged ModelMetadata kwargs, or None for a garbage row."""
    if type(row) is not dict or len(row) > 64:
        return None
    model_id = _text(row.get("model_id"), 256)
    version = _text(row.get("version"), 128)
    model_type = _text(row.get("model_type"), 64)
    name = _text(row.get("name"), 256)
    if not (model_id and version and model_type and name):
        return None
    cost = _finite(row.get("estimated_cost_per_1k", 0.01))
    temp = _finite(row.get("temperature", 0.0))
    created = _finite(row.get("created_at"))
    status = row.get("status", "registered")
    return {
        "model_id": model_id,
        "version": version,
        "model_type": model_type,
        "name": name,
        "description": _text_or_empty(row.get("description"), 4096),
        "author": _text_or_empty(row.get("author"), 256),
        "license": _text_or_empty(row.get("license"), 256),
        "max_tokens": _count(row.get("max_tokens", 4096), 4096, 1, 10_000_000),
        "temperature": max(0.0, min(2.0, temp)) if temp is not None else 0.0,
        "capabilities": _text_list(row.get("capabilities")),
        "source": _text(row.get("source"), 64) or "local",
        "training_data_hash": _text_or_empty(row.get("training_data_hash"), 256),
        "created_at": created if created and created > 0 else time.time(),
        "created_by": _text_or_empty(row.get("created_by"), 256),
        "parent_version": _text(row.get("parent_version"), 128),
        "derivative_of": _text(row.get("derivative_of"), 256),
        "status": status if type(status) is str and status in _STATUSES else "registered",
        "tags": _text_list(row.get("tags")),
        "eval_metrics": _metrics(row.get("eval_metrics")) or {},
        "baseline_metrics": _metrics(row.get("baseline_metrics")),
        "estimated_latency_ms": _count(
            row.get("estimated_latency_ms", 1000), 1000, 0, 3_600_000),
        "estimated_cost_per_1k": cost if cost is not None and cost >= 0 else 0.01,
    }


def generation_or_zero(value: Any) -> int:
    if type(value) is not int or value < 0:
        return 0
    return value


def mode_or_none(value: Any) -> Optional[str]:
    return value if type(value) is str and value in _MODES else None
