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
    "pipeline_batch_size_or_none",
    "pipeline_path_or_none",
    "pipeline_enum_or_none",
    "pipeline_flag_or_none",
    "pipeline_mapping_or_none",
    "pipeline_text_or_none",
    "pipeline_timeout_or_none",
    "pipeline_records_or_none",
    "pipeline_record_or_value",
    "pipeline_copy_records",
    "pipeline_status_ok",
    "source_url_or_none",
    "source_headers_or_none",
    "source_record_copy",
    "sink_records_or_none",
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



_MAX_BATCH = 100000
_MAX_RECORDS = 1000000


def pipeline_batch_size_or_none(value: Any) -> Optional[int]:
    """Real positive bounded batch size; 0/garbage reads None.

    A zero/negative batch made ``process`` loop forever
    (has_more true, empty batch); a string crashed arithmetic.
    """
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= _MAX_BATCH else None


def pipeline_path_or_none(value: Any) -> Optional[str]:
    """Bounded real path text only; containers read None."""
    if not isinstance(value, str) or not value or len(value) > 4096:
        return None
    if any(ord(ch) < 32 for ch in value):
        return None
    return value


def pipeline_enum_or_none(value: Any, allowed: Any) -> Optional[str]:
    """Case-insensitive enum member only; garbage reads None."""
    text = failure_text_or_empty(value, 64)
    if not text:
        return None
    lowered = text.lower()
    return lowered if lowered in allowed else None


def pipeline_flag_or_none(value: Any) -> Optional[bool]:
    """Real bool only; ``"false"`` never reads truthy."""
    return value if isinstance(value, bool) else None


def pipeline_mapping_or_none(value: Any) -> Optional[dict]:
    """Real bounded mapping with text keys; bare strings read None."""
    if value is None:
        return {}
    if not isinstance(value, dict) or len(value) > 256:
        return None
    judged = {}
    for key, item in value.items():
        judged_key = failure_text_or_empty(key, 128)
        if not judged_key:
            return None
        judged[judged_key] = item
    return judged


def pipeline_text_or_none(value: Any, limit: int = 8192) -> Optional[str]:
    """Bounded real text (query/url); containers read None."""
    if not isinstance(value, str) or not value or len(value) > limit:
        return None
    return value


def pipeline_timeout_or_none(value: Any) -> Optional[float]:
    """Finite positive bounded timeout; garbage reads None."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) and 0 < number <= 3600 else None


def pipeline_records_or_none(value: Any) -> Optional[list]:
    """Real list/tuple of dict records (copies); else None.

    A bare string/dict is garbage, never char/key-split; copies
    stop caller mutation poisoning stored rows.
    """
    if value is None:
        return []
    if not isinstance(value, (list, tuple)) or len(value) > _MAX_RECORDS:
        return None
    records = []
    for row in value:
        if not isinstance(row, dict):
            return None
        records.append(dict(row))
    return records


def pipeline_record_or_value(value: Any) -> dict:
    """Dict rows copied; scalars wrapped (existing contract)."""
    return dict(value) if isinstance(value, dict) else {"value": value}


def pipeline_copy_records(records: Any) -> list:
    return [dict(row) if isinstance(row, dict) else row
            for row in records]


def pipeline_status_ok(value: Any) -> Optional[bool]:
    """Real HTTP status judgement; garbage reads None."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if not 100 <= value <= 599:
        return None
    return value < 400


def source_url_or_none(value: Any) -> Optional[str]:
    """http/https URL only; file/other schemes read None (source-check)."""
    text = pipeline_text_or_none(value, 4096)
    if text is None or any(ord(ch) < 32 for ch in text):
        return None
    lowered = text.lower()
    if not (lowered.startswith("http://") or lowered.startswith("https://")):
        return None
    rest = text.split("://", 1)[1]
    return text if rest and not rest.startswith("/") else None


def source_headers_or_none(value: Any) -> Optional[dict]:
    """Text-to-text bounded headers; container values read None."""
    judged = pipeline_mapping_or_none(value)
    if judged is None:
        return None
    headers = {}
    for key, item in judged.items():
        text = pipeline_text_or_none(item, 4096)
        if text is None and item != "":
            return None
        headers[key] = text or ""
    return headers


def _deep_copy(value: Any, depth: int) -> Any:
    if depth > 32:
        raise ValueError("too deep")
    if isinstance(value, dict):
        if len(value) > 10000:
            raise ValueError("too wide")
        return {k: _deep_copy(v, depth + 1) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        if len(value) > 100000:
            raise ValueError("too wide")
        return [_deep_copy(v, depth + 1) for v in value]
    return value


def source_record_copy(value: Any) -> dict:
    """Deep-copied dict record; scalars wrapped; garbage ValueError."""
    record = pipeline_record_or_value(value)
    copied = _deep_copy(record, 0)
    return copied if isinstance(copied, dict) else {"value": copied}


def sink_records_or_none(value: Any) -> Optional[list]:
    """Deep-copied dict records only; garbage reads None (sink-check).

    Shallow copies let caller mutation poison stored/written rows;
    bare strings char-split in direct write_batch calls.
    """
    judged = pipeline_records_or_none(value)
    if judged is None:
        return None
    try:
        return [_deep_copy(row, 0) for row in judged]
    except (ValueError, RecursionError):
        return None
