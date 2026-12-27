"""Protocol frame shape authority (protocol-check 2026-12-27).

Single authority for JSON-RPC 2.0 frame envelopes (ACP stdio) and
NDJSON event lines (jcode): size/depth bounded, duplicate keys and
non-JSON constants rejected, garbage fails closed and never rides
into errors or results as a repr. Dual-engine sidecar protocol has
its own signed envelope authority (dual_engine_value) and is not
re-judged here.
"""
from __future__ import annotations

import json
import math
from typing import Any, Dict, List, Mapping, Optional, Tuple

MAX_FRAME_BYTES = 1_000_000
MAX_DEPTH = 100
MAX_NODES = 200_000
MAX_RETAINED_LINE = 4000


def _clean(value: Any, depth: int, budget: List[int]) -> Any:
    budget[0] -= 1
    if budget[0] < 0 or depth > MAX_DEPTH:
        raise ValueError("frame too deep or too large")
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("non-finite number in frame")
        return value
    if isinstance(value, str):
        try:
            value.encode("utf-8")
        except UnicodeEncodeError as exc:
            raise ValueError("surrogate text in frame") from exc
        return value
    if isinstance(value, (list, tuple)):
        return [_clean(item, depth + 1, budget) for item in value]
    if isinstance(value, Mapping):
        out: Dict[str, Any] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise ValueError("frame keys must be text")
            out[key] = _clean(item, depth + 1, budget)
        return out
    raise ValueError("frame value is not JSON-native")


def clean_json_value(value: Any) -> Any:
    """Deep-clean a JSON-native value or raise ValueError."""
    return _clean(value, 0, [MAX_NODES])


def _valid_id(value: Any) -> bool:
    return value is None or isinstance(value, str) or (
        isinstance(value, int) and not isinstance(value, bool))


def jsonrpc_envelope_or_none(obj: Any) -> Optional[Dict[str, Any]]:
    """Cleaned JSON-RPC 2.0 request/notification/response or None."""
    try:
        frame = clean_json_value(obj)
    except (ValueError, RecursionError):
        return None
    if not isinstance(frame, dict) or frame.get("jsonrpc") != "2.0":
        return None
    if "method" in frame:
        method = frame["method"]
        if not isinstance(method, str) or not method.strip() \
                or any(ord(ch) < 0x20 for ch in method):
            return None
        if "result" in frame or "error" in frame:
            return None
        if "params" in frame \
                and not isinstance(frame["params"], (dict, list)):
            return None
        if "id" in frame and not _valid_id(frame["id"]):
            return None
        return frame
    # Response: id required, exactly one of result/error.
    if "id" not in frame or not _valid_id(frame["id"]) \
            or "params" in frame:
        return None
    if ("result" in frame) == ("error" in frame):
        return None
    if "error" in frame:
        error = frame["error"]
        if not isinstance(error, dict) \
                or not isinstance(error.get("code"), int) \
                or isinstance(error.get("code"), bool) \
                or not isinstance(error.get("message"), str):
            return None
    return frame


def encode_jsonrpc_frame(obj: Any) -> bytes:
    """One line one frame; garbage/oversize raises ValueError."""
    frame = jsonrpc_envelope_or_none(obj)
    if frame is None:
        raise ValueError("frame is not a valid JSON-RPC 2.0 envelope")
    line = json.dumps(frame, ensure_ascii=False,
                      separators=(",", ":"), allow_nan=False)
    data = (line + "\n").encode("utf-8")
    if len(data) > MAX_FRAME_BYTES:
        raise ValueError("frame exceeds size limit")
    return data


def _no_duplicates(pairs: List[Tuple[str, Any]]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate key in frame")
        out[key] = value
    return out


def _reject_constant(name: str) -> Any:
    raise ValueError(f"non-JSON constant {name}")


def decode_jsonrpc_frame(line: Any) -> Optional[Dict[str, Any]]:
    if not isinstance(line, (bytes, bytearray)) \
            or len(line) > MAX_FRAME_BYTES:
        return None
    try:
        obj = json.loads(bytes(line).decode("utf-8"),
                         object_pairs_hook=_no_duplicates,
                         parse_constant=_reject_constant)
    except (ValueError, UnicodeDecodeError, RecursionError):
        return None
    return jsonrpc_envelope_or_none(obj)


def parse_ndjson_event_lines(value: Any) -> Tuple[List[Dict[str, Any]], List[str]]:
    """NDJSON dict events only; other lines honestly retained bounded."""
    if isinstance(value, (bytes, bytearray)):
        text = bytes(value).decode("utf-8", errors="replace")
    elif isinstance(value, str):
        text = value
    elif value is None:
        text = ""
    else:
        return [], ["<non-text output>"]
    events: List[Dict[str, Any]] = []
    unparsed: List[str] = []
    for line in text.splitlines():
        if not line.strip():
            continue
        retained = line[:MAX_RETAINED_LINE]
        if len(line.encode("utf-8", errors="replace")) > MAX_FRAME_BYTES:
            unparsed.append(retained)
            continue
        try:
            obj = json.loads(line, object_pairs_hook=_no_duplicates,
                             parse_constant=_reject_constant)
            cleaned = clean_json_value(obj)
        except (ValueError, RecursionError):
            unparsed.append(retained)
            continue
        if isinstance(cleaned, dict):
            events.append(cleaned)
        else:
            unparsed.append(retained)
    return events, unparsed
