"""Pipeline shape judgement sole authority (pipeline-check 2026-12-27).

Residual pipeline base/builder surfaces took tampered shapes
straight through: container/huge pipeline and stage names rode
(secret fields included), a failed ``add_stage`` left the node
and partial edges registered while a bare-string ``after``
char-split, unhashable node/hook ids crashed, a non-callable
hook was accepted, ``error_count=False`` read as fake success
and a negative count as neither success nor failure, garbage
``started_at`` crashed ``elapsed``, container stage-history /
error shapes crashed or echoed secrets, encoding and stage
exceptions echoed raw secret text, ``from_stages`` char-split
a bare string, and ``connect`` duplicated edges. Garbage now
fails closed: only bounded real text, real stage objects and
judged counts cross; nothing echoes. Text judgement delegates
to ``failure_value`` (no second copy). CSV sink/source shapes
(csv-check) and transform/aggregation/validation bodies are
not redone here.
"""
from __future__ import annotations

import math
from typing import Any, List, Optional

from src.common.failure_value import (
    failure_multiline_text_or_empty,
    failure_text_or_empty,
)

__all__ = [
    "pipeline_count_or_none",
    "pipeline_duration_or_zero",
    "pipeline_error_text",
    "pipeline_name_or_default",
    "pipeline_node_id_or_none",
    "pipeline_node_refs_or_none",
    "pipeline_started_at_or_none",
    "pipeline_items_or_none",
    "pipeline_config_or_none",
]

_MAX_NAME_CHARS = 128
_MAX_COUNT = 10 ** 9


def pipeline_name_or_default(value: Any, default: str) -> str:
    """Bounded single-line name only; garbage reads the default."""
    return failure_text_or_empty(value, _MAX_NAME_CHARS) or default


def pipeline_node_id_or_none(value: Any) -> Optional[str]:
    """Bounded single-line node id only; garbage reads None."""
    return failure_text_or_empty(value, _MAX_NAME_CHARS) or None


def pipeline_node_refs_or_none(value: Any) -> Optional[List[str]]:
    """Real list/tuple of judged node ids, deduped; else None.

    ``None`` reads as no refs (existing contract); a bare string
    is garbage, never char-split.
    """
    if value is None:
        return []
    if not isinstance(value, (list, tuple)):
        return None
    refs: List[str] = []
    for item in value:
        ref = pipeline_node_id_or_none(item)
        if ref is None:
            return None
        if ref not in refs:
            refs.append(ref)
    return refs


def pipeline_count_or_none(value: Any) -> Optional[int]:
    """Real non-negative bounded count; bool/garbage reads None."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 0 <= value <= _MAX_COUNT else None


def pipeline_duration_or_zero(value: Any) -> float:
    """Finite non-negative duration; garbage reads 0.0."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0.0
    number = float(value)
    return number if math.isfinite(number) and number >= 0 else 0.0


def pipeline_started_at_or_none(value: Any) -> Optional[float]:
    """Finite positive epoch only; garbage reads None."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) and number > 0 else None


def pipeline_error_text(value: Any) -> str:
    """Bounded real error prose; garbage reads a neutral label."""
    return failure_multiline_text_or_empty(value) or "pipeline error"


_MAX_ITEMS = 1000
_MAX_PARAMS = 64


def pipeline_items_or_none(value: Any) -> Optional[List[Any]]:
    """Real bounded list/tuple only; bare string/garbage reads None."""
    if not isinstance(value, (list, tuple)) or len(value) > _MAX_ITEMS:
        return None
    return list(value)


def pipeline_config_or_none(value: Any):
    """Judged pipeline config: (name, [(type, params), ...]) or None.

    Non-dict config, bare-string/huge stage lists, non-dict stage
    rows, garbage stage types and non-text param keys all read
    None (builder-check); nothing echoes.
    """
    if not isinstance(value, dict):
        return None
    if "name" in value:
        name = pipeline_node_id_or_none(value.get("name"))
        if name is None:
            return None
    else:
        name = "pipeline"
    stages = pipeline_items_or_none(value.get("stages", []))
    if stages is None:
        return None
    judged = []
    for row in stages:
        if not isinstance(row, dict) or len(row) > _MAX_PARAMS + 1:
            return None
        stage_type = pipeline_node_id_or_none(row.get("type"))
        if stage_type is None:
            return None
        params = {}
        for key, item in row.items():
            if key == "type":
                continue
            judged_key = failure_text_or_empty(key, 64)
            if not judged_key:
                return None
            params[judged_key] = item
        judged.append((stage_type, params))
    return name, judged

