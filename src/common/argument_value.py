"""Tool-call argument shape judgement sole authority
(argument-check 2026-12-27).

Residual argument surfaces took tampered shapes straight through:
the provider tool-call delta accumulator crashed on a non-dict
``function`` and stringified container id/name/arguments (secret
fields included) into the slot, with unbounded slots and unbounded
accumulated arguments; the history/tools wire builders stringified
container names, crashed dumping unserializable arguments, rode
secret-named argument keys back to the provider and accepted
unbounded tool/call counts. Garbage now fails closed: plain
dict/list only, exact bounded text fragments, capped slots/calls/
tools/arguments, judged argument dicts (secret-named keys drop,
delegating ``stream_value``/``log_value``) and judged parameter
schemas (delegating ``schema_value``); nothing echoes.
"""
from __future__ import annotations

import json
import math
from typing import Any, Optional

from src.common.log_value import judged_jsonable
from src.common.schema_value import json_schema_or_none
from src.common.stream_value import (
    plain_mapping_or_none,
    stream_description_or_empty,
    stream_id_or_none,
    stream_params_or_none,
)

__all__ = [
    "MAX_ARGUMENTS_CHARS",
    "MAX_TOOL_CALLS",
    "MAX_TOOLS",
    "argument_fragment_or_empty",
    "arguments_wire_or_empty",
    "plain_rows_or_empty",
    "tool_call_index_or_none",
    "tool_description_or_empty",
    "tool_id_or_empty",
    "tool_parameters_or_default",
]

#: Aligns with the stream-check message tool_calls cap.
MAX_TOOL_CALLS = 64
MAX_TOOLS = 256
#: Aligns with the MCP write-call arguments byte cap.
MAX_ARGUMENTS_CHARS = 262144

_DEFAULT_PARAMETERS = {"type": "object", "properties": {}}


def plain_rows_or_empty(value: Any, cap: int) -> list:
    """Plain list/tuple rows only, capped; a bare string/dict is
    garbage and reads as no rows, never char/key-split."""
    if type(value) is list:
        return list.__getitem__(value, slice(cap))
    if type(value) is tuple:
        return list(tuple.__getitem__(value, slice(cap)))
    return []


def tool_id_or_empty(value: Any) -> str:
    """Bounded single-token tool/call id or name; garbage reads ''."""
    return stream_id_or_none(value) or ""


def tool_description_or_empty(value: Any) -> str:
    return stream_description_or_empty(value)


def argument_fragment_or_empty(value: Any) -> str:
    """Exact bounded text fragment only; containers and evil str
    subclasses (hooks never run) read ''."""
    if type(value) is not str or len(value) > MAX_ARGUMENTS_CHARS:
        return ""
    return value


def tool_call_index_or_none(value: Any) -> Optional[int]:
    """Delta slot index: exact int (bool never), digit text and
    integral floats keep their legacy normalization, capped so a
    hostile stream cannot mint unbounded slots."""
    if type(value) is bool:
        return None
    if type(value) is int:
        index = value
    elif type(value) is str:
        text = value.strip()
        if not text.isdigit() or len(text) > 3:
            return None
        index = int(text)
    elif type(value) is float:
        if not math.isfinite(value) or not value.is_integer():
            return None
        index = int(value)
    else:
        return None
    return index if 0 <= index < MAX_TOOL_CALLS else None


def arguments_wire_or_empty(value: Any) -> str:
    """History tool-call arguments as wire text: exact bounded text
    verbatim, a plain dict judged (secret-named keys drop) then
    dumped, anything else the neutral empty object. Never crashes,
    never stringifies a container."""
    if type(value) is str:
        return value if len(value) <= MAX_ARGUMENTS_CHARS else "{}"
    judged = stream_params_or_none(value)
    if judged is None:
        return "{}"
    try:
        return json.dumps(judged, ensure_ascii=False)
    except (TypeError, ValueError, RecursionError):
        return "{}"


def tool_parameters_or_default(value: Any) -> dict:
    """Judged parameter schema deep copy, or the empty-object
    default. A secret-named top-level key is not a schema keyword
    and drops (a declared ``api_key`` *property* nested under
    ``properties`` is a schema and stays)."""
    if plain_mapping_or_none(value) is None:
        return dict(_DEFAULT_PARAMETERS)
    judged = json_schema_or_none(value)
    if judged is None:
        return dict(_DEFAULT_PARAMETERS)
    out = {}
    for key, item in judged.items():
        probe = judged_jsonable({key: 1})
        if type(probe) is dict and key in probe:
            out[key] = item
    return out or dict(_DEFAULT_PARAMETERS)
