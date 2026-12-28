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
import unicodedata
from typing import Any, Dict, List, Optional, Tuple

MAX_FRAME_BYTES = 1_000_000
MAX_DEPTH = 100
MAX_NODES = 200_000
MAX_RETAINED_LINE = 4000
# protocol-check-c: retained NDJSON output is bounded in count
# too, not only per line; excess is honestly marked truncated.
MAX_NDJSON_EVENTS = 10_000
MAX_NDJSON_UNPARSED = 1_000
MAX_METHOD_CHARS = 256
MAX_ID_CHARS = 256
MAX_ERROR_MESSAGE_CHARS = 4000
_ENVELOPE_FIELDS = ("jsonrpc", "method", "params", "id",
                    "result", "error")
_ERROR_FIELDS = ("code", "message", "data")


def _fold_key(key: str) -> str:
    from src.common.principal_names import shadow_fold_text
    return " ".join(shadow_fold_text(key).split())


def _canonical_fields(frame: Dict[str, Any],
                      known: Tuple[str, ...]) -> Optional[Dict[str, Any]]:
    """Reserved fields by exact or shadow spelling, one identity.

    A fullwidth ``ｍethod`` is the method, never an unknown field
    beside it; exact+shadow together is a conflict (the shadow
    duplicate already refuses in _clean, this is belt and braces
    for frames built by other paths).  Unknown keys keep riding
    only when they do not shadow a reserved field.
    """
    folds = {_fold_key(name): name for name in known}
    out: Dict[str, Any] = {}
    for key, item in frame.items():
        name = key if key in known else folds.get(_fold_key(key), key)
        if name in out:
            return None
        out[name] = item
    return out


def _clean(value: Any, depth: int, budget: List[int]) -> Any:
    budget[0] -= 1
    if budget[0] < 0 or depth > MAX_DEPTH:
        raise ValueError("frame too deep or too large")
    # envelope-check: exact types only, evil subclass hooks
    # never run; giant ints and -0.0 never ride a frame.
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        if value.bit_length() > 8192:
            raise ValueError("integer too large in frame")
        return value
    if type(value) is float:
        if not math.isfinite(value):
            raise ValueError("non-finite number in frame")
        return 0.0 if value == 0 else value
    if type(value) is str:
        try:
            value.encode("utf-8")
        except UnicodeEncodeError as exc:
            raise ValueError("surrogate text in frame") from exc
        return value
    if type(value) in (list, tuple):
        return [_clean(item, depth + 1, budget) for item in value]
    if type(value) is dict:
        out: Dict[str, Any] = {}
        seen_folds = set()
        for key, item in value.items():
            if type(key) is not str:
                raise ValueError("frame keys must be text")
            # protocol-check-c: invisible/bidi keys and shadow
            # duplicate keys (``a`` beside ``ａ``) never ride a
            # frame as a second identity for the same field.
            if any(unicodedata.category(ch) in
                   ("Cc", "Cf", "Cs", "Zl", "Zp")
                   or 0xFDD0 <= ord(ch) <= 0xFDEF
                   or (ord(ch) & 0xFFFE) == 0xFFFE for ch in key):
                raise ValueError("invisible frame key")
            fold = _fold_key(key)
            if fold in seen_folds:
                raise ValueError("shadow duplicate key in frame")
            seen_folds.add(fold)
            out[key] = _clean(item, depth + 1, budget)
        return out
    raise ValueError("frame value is not JSON-native")


def clean_json_value(value: Any) -> Any:
    """Deep-clean a JSON-native value or raise ValueError."""
    return _clean(value, 0, [MAX_NODES])


def _judged_id(value: Any) -> Tuple[bool, Any]:
    """(ok, canonical id); null stays the parse-error id."""
    if value is None:
        return True, None
    if type(value) is int:
        return (-(2 ** 63) <= value < 2 ** 63), value
    if type(value) is str:
        from src.common.usage_value import usage_label_or_none
        label = usage_label_or_none(value, MAX_ID_CHARS)
        # Padded spellings are a second identity beside the
        # trimmed one; the canonical label must be the raw id
        # up to fullwidth/Zs folding.
        if not label or label != " ".join(
                unicodedata.normalize("NFKC", value).split()):
            return False, None
        return True, label
    return False, None


def _judged_method(value: Any) -> Optional[str]:
    if type(value) is not str:
        return None
    from src.common.usage_value import usage_label_or_none
    label = usage_label_or_none(value, MAX_METHOD_CHARS)
    if not label or " " in label or label != unicodedata.normalize(
            "NFKC", value):
        return None
    return label


def jsonrpc_envelope_or_none(obj: Any) -> Optional[Dict[str, Any]]:
    """Cleaned JSON-RPC 2.0 request/notification/response or None."""
    try:
        frame = clean_json_value(obj)
    except (ValueError, RecursionError):
        return None
    if type(frame) is not dict:
        return None
    frame = _canonical_fields(frame, _ENVELOPE_FIELDS)
    if frame is None:
        return None
    version = frame.get("jsonrpc")
    if type(version) is not str or unicodedata.normalize(
            "NFKC", version) != "2.0":
        return None
    frame["jsonrpc"] = "2.0"
    if "id" in frame:
        ok, judged = _judged_id(frame["id"])
        if not ok:
            return None
        frame["id"] = judged
    if "method" in frame:
        method = _judged_method(frame["method"])
        if method is None:
            return None
        frame["method"] = method
        if "result" in frame or "error" in frame:
            return None
        if "params" in frame \
                and type(frame["params"]) not in (dict, list):
            return None
        return frame
    # Response: id required, exactly one of result/error.
    if "id" not in frame or "params" in frame:
        return None
    if ("result" in frame) == ("error" in frame):
        return None
    if "error" in frame:
        error = frame["error"]
        if type(error) is not dict:
            return None
        error = _canonical_fields(error, _ERROR_FIELDS)
        if error is None:
            return None
        code = error.get("code")
        message = error.get("message")
        if type(code) is not int or not (-(2 ** 31) <= code < 2 ** 31) \
                or type(message) is not str \
                or not message.strip() \
                or len(message) > MAX_ERROR_MESSAGE_CHARS \
                or any(unicodedata.category(ch) in ("Cf", "Cs")
                       for ch in message):
            return None
        frame["error"] = error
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


def _retained_line(line: str) -> str:
    """Honest retained line: invisible controls stripped and
    secret shapes redacted by the redaction authority."""
    from src.common.redaction import redact_text
    cleaned = "".join(
        ch for ch in line[:MAX_RETAINED_LINE]
        if unicodedata.category(ch) not in ("Cf", "Cs", "Zl", "Zp"))
    return redact_text(cleaned)[:MAX_RETAINED_LINE]


def parse_ndjson_event_lines(value: Any) -> Tuple[List[Dict[str, Any]], List[str]]:
    """NDJSON dict events only; other lines honestly retained bounded."""
    # protocol-check-c: exact types only, evil subclass hooks
    # (splitlines/strip) never run on subprocess output.
    if type(value) in (bytes, bytearray):
        text = bytes(value).decode("utf-8", errors="replace")
    elif type(value) is str:
        text = value
    elif value is None:
        text = ""
    else:
        return [], ["<non-text output>"]
    events: List[Dict[str, Any]] = []
    unparsed: List[str] = []
    truncated = False
    scanned = 0
    for line in text.splitlines():
        if not line.strip():
            continue
        scanned += 1
        if scanned > MAX_NDJSON_EVENTS + MAX_NDJSON_UNPARSED:
            truncated = True
            break
        retained = _retained_line(line)
        if len(line.encode("utf-8", errors="replace")) > MAX_FRAME_BYTES:
            if len(unparsed) < MAX_NDJSON_UNPARSED:
                unparsed.append(retained)
            else:
                truncated = True
            continue
        try:
            obj = json.loads(line, object_pairs_hook=_no_duplicates,
                             parse_constant=_reject_constant)
            cleaned = clean_json_value(obj)
        except (ValueError, RecursionError):
            if len(unparsed) < MAX_NDJSON_UNPARSED:
                unparsed.append(retained)
            else:
                truncated = True
            continue
        if type(cleaned) is dict:
            if len(events) < MAX_NDJSON_EVENTS:
                events.append(cleaned)
            else:
                truncated = True
        elif len(unparsed) < MAX_NDJSON_UNPARSED:
            unparsed.append(retained)
        else:
            truncated = True
    if truncated:
        unparsed.append("<truncated output>")
    return events, unparsed
