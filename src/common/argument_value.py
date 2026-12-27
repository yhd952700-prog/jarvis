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
    "MAX_TOOL_CALL_TEXT_CHARS",
    "strict_tool_call_object_or_none",
    "tool_call_args_or_none",
    "tool_call_name_or_none",
    "tool_result_text_or_empty",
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


# --- toolcall-check: model-text parse + host tool.execute ingress ---
# Residual: parse_tool_call crashed on non-text/evil-str model output,
# duplicate JSON keys let the later tool win, NaN/Infinity rode into
# args, non-object args silently read {} and executed anyway, tool
# names/args/text were unbounded, and the fuzzy fallback executed a
# tool merely mentioned in prose. The host handler bool()-read
# enabled="false" as on, crashed on non-mapping req/payload, str()-
# ified a container employee_id (secret included) into the principal,
# accepted unbounded/newline call ids and NaN args, and returned
# secret-named result fields / container error reprs to the sidecar.
# Execution args keep secret-named keys (a tool parameter may
# legitimately be a credential; vault_ref remains the sanctioned
# path) but their shape is judged strictly; result text is scrubbed.

MAX_TOOL_CALL_TEXT_CHARS = MAX_ARGUMENTS_CHARS + 4096
_MAX_ARGS_DEPTH = 32
_MAX_ARGS_NODES = 10000
_MAX_ARG_KEY_CHARS = 256


def tool_call_name_or_none(value: Any) -> Optional[str]:
    """Bounded single-token tool name; surrounding space from a
    sloppy model is trimmed, embedded space/control reads None."""
    if type(value) is not str:
        return None
    return stream_id_or_none(value.strip())


def strict_tool_call_object_or_none(text: Any) -> Optional[dict]:
    """Strict JSON object: exact bounded text, duplicate keys and
    NaN/Infinity constants rejected, plain dict only."""
    if type(text) is not str or len(text) > MAX_TOOL_CALL_TEXT_CHARS:
        return None

    def _pairs(pairs):
        out = {}
        for key, item in pairs:
            if key in out:
                raise ValueError("duplicate key")
            out[key] = item
        return out

    def _constant(_name):
        raise ValueError("non-finite constant")

    try:
        data = json.loads(
            text, object_pairs_hook=_pairs, parse_constant=_constant)
    except (ValueError, RecursionError):
        return None
    return data if type(data) is dict else None


def tool_call_args_or_none(value: Any) -> Optional[dict]:
    """Strict execution-args copy: exact JSON types only, bounded
    depth/nodes/total text, finite numbers, bounded control-free
    keys. Any garbage reads None (caller refuses); nothing is
    silently truncated, dropped or stringified, so the executed
    args are exactly the judged args."""
    if type(value) is not dict:
        return None
    budget = [MAX_ARGUMENTS_CHARS, _MAX_ARGS_NODES]

    def copy(item: Any, depth: int) -> Any:
        budget[1] -= 1
        if budget[1] < 0 or depth > _MAX_ARGS_DEPTH:
            raise ValueError("args too large/deep")
        if item is None or type(item) is bool:
            return item
        if type(item) is int:
            if item.bit_length() > 256:
                raise ValueError("args int too large")
            return item
        if type(item) is float:
            if not math.isfinite(item):
                raise ValueError("args float not finite")
            return item
        if type(item) is str:
            budget[0] -= len(item)
            if budget[0] < 0:
                raise ValueError("args text too large")
            return item
        if type(item) is list:
            return [copy(v, depth + 1) for v in item]
        if type(item) is dict:
            out = {}
            for key, val in item.items():
                if type(key) is not str or not key \
                        or len(key) > _MAX_ARG_KEY_CHARS \
                        or any(ord(c) < 0x20 or ord(c) == 0x7F
                               for c in key):
                    raise ValueError("args key shape")
                budget[0] -= len(key)
                if budget[0] < 0:
                    raise ValueError("args text too large")
                out[key] = copy(val, depth + 1)
            return out
        raise ValueError("args value shape")

    try:
        judged = copy(value, 0)
    except (ValueError, RecursionError):
        return None
    return judged if type(judged) is dict else None


def tool_result_text_or_empty(output: Any, error: Any,
                              cap: int) -> str:
    """Sidecar-bound result text: exact text verbatim (capped with
    the host truncation marker), other output scrubbed of
    secret-named keys then dumped, container error never repr'd."""
    if type(output) is str and output:
        text = output
    elif output is not None:
        judged = judged_jsonable(output)
        if judged is None:
            text = ""
        elif type(judged) is str:
            text = judged
        else:
            try:
                text = json.dumps(judged, ensure_ascii=False)
            except (TypeError, ValueError, RecursionError):
                text = ""
    elif type(error) is str:
        text = error
    else:
        text = ""
    if len(text) > cap:
        text = text[:cap] + "\n[truncated by host cap]"
    return text
