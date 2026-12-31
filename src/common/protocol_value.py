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
from src.common.policy_value import UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES
from src.common.policy_value import JSON_COMPACT_SEPARATORS

MAX_FRAME_BYTES = 1_000_000
MAX_DEPTH = 100
MAX_NODES = 200_000
MAX_RETAINED_LINE = 4000
# protocol-check-c: retained NDJSON output is bounded in count
# too, not only per line; excess is honestly marked truncated.
MAX_NDJSON_EVENTS = 10_000
MAX_NDJSON_UNPARSED = 1_000
# protocol-check-e: bounded scan counts blank lines too and
# collects judged events past a garbage prefix to the caps.
MAX_NDJSON_SCAN_LINES = 100_000
# Total judged text in one frame, not only node count: a
# frame that can never encode within MAX_FRAME_BYTES refuses
# at judgement instead of after a giant dumps.
MAX_FRAME_TEXT_CHARS = MAX_FRAME_BYTES
MAX_METHOD_CHARS = 256
MAX_ID_CHARS = 256
MAX_ERROR_MESSAGE_CHARS = 4000
_ENVELOPE_FIELDS = ("jsonrpc", "method", "params", "id",
                    "result", "error")
_ERROR_FIELDS = ("code", "message", "data")


def _fold_key(key: str) -> str:
    from src.common.principal_names import shadow_fold_text
    return " ".join(shadow_fold_text(key).split())


def decoded_identity_text(key: str) -> str:
    """Entity/percent/escape decoding, bounded three rounds
    (protocol-check-f; concept-check-b delegates here so
    encoded spellings are one identity everywhere, never a
    second decoder). Bare ``&``/``%`` that decode to nothing
    keep their spelling."""
    # Exact str only: an evil container/str subclass contains
    # hook crashed the judgement (guard-value cluster10).
    if type(key) is not str:
        if not isinstance(key, str):
            return ""
        key = str.__str__(key)
    if not any(ch in key for ch in "&%\\"):
        return key
    import html
    import re
    from urllib.parse import unquote
    decoded = key
    for _ in range(3):
        nxt = unquote(html.unescape(decoded))
        nxt = re.sub(
            r"\\(?:u([0-9a-fA-F]{4})|x([0-9a-fA-F]{2}))",
            lambda m: chr(int(m.group(1) or m.group(2), 16)), nxt)
        if nxt == decoded:
            break
        decoded = nxt
    return decoded


def _decoded_fold_key(key: str) -> str:
    """Key identity after entity/percent/escape decoding.

    protocol-check-f: ``space%5fid`` / ``space&#95;id`` /
    ``space&lowbar;id`` beside ``space_id`` rode a frame as a
    second identity for the same field; the shadow fold alone
    never decoded them.  Judgement only -- a lone encoded-
    looking key keeps its spelling, only a decoded duplicate
    refuses.
    """
    return _fold_key(decoded_identity_text(key))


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
        # protocol-check-f: giant ints are frame text too;
        # thousands of 2400-digit ints dumpsed megabytes
        # before the size check ever refused.
        budget[1] -= value.bit_length() * 30103 // 100000 + 2
        if budget[1] < 0:
            raise ValueError("frame text too large")
        return value
    if type(value) is float:
        if not math.isfinite(value):
            raise ValueError("non-finite number in frame")
        return 0.0 if value == 0 else value
    if type(value) is str:
        budget[1] -= len(value)
        if budget[1] < 0:
            raise ValueError("frame text too large")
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
            budget[1] -= len(key)
            if budget[1] < 0:
                raise ValueError("frame text too large")
            # protocol-check-c: invisible/bidi keys and shadow
            # duplicate keys (``a`` beside ``ａ``) never ride a
            # frame as a second identity for the same field.
            # protocol-check-e: private-use/unassigned glyphs
            # are the same invisible second identity.
            if any(unicodedata.category(ch) in
                   UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES
                   or 0xFDD0 <= ord(ch) <= 0xFDEF
                   or (ord(ch) & 0xFFFE) == 0xFFFE for ch in key):
                raise ValueError("invisible frame key")
            fold = _decoded_fold_key(key)
            if fold in seen_folds:
                raise ValueError("shadow duplicate key in frame")
            seen_folds.add(fold)
            out[key] = _clean(item, depth + 1, budget)
        return out
    raise ValueError("frame value is not JSON-native")


def clean_json_value(value: Any) -> Any:
    """Deep-clean a JSON-native value or raise ValueError."""
    return _clean(value, 0, [MAX_NODES, MAX_FRAME_TEXT_CHARS])


def _identity_shape_refused(label: str) -> bool:
    """Edge/encoded/injection spelling beside the bare name.

    Shape and edge judgement delegate to the principal
    authority; ``ping;rm`` / ``alice|bob`` injection
    characters refuse on this face too.
    """
    from src.common.grant_value import _named_entity_shadow
    from src.common.principal_names import (
        identity_edge_refused, identity_shape_refused)
    # protocol-check-f: legacy no-semicolon entities
    # (``alice&ampbob``) rode method/id; the named-entity
    # judgement delegates to the grant authority.
    return identity_shape_refused(label) \
        or identity_edge_refused(label) \
        or _named_entity_shadow(label) \
        or any(ch in label for ch in ";|<>?#,")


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
                unicodedata.normalize("NFKC", value).split()) \
                or _identity_shape_refused(label):
            return False, None
        return True, label
    return False, None


def _judged_method(value: Any) -> Optional[str]:
    if type(value) is not str:
        return None
    from src.common.usage_value import usage_label_or_none
    label = usage_label_or_none(value, MAX_METHOD_CHARS)
    if not label or " " in label or label != unicodedata.normalize(
            "NFKC", value) or _identity_shape_refused(label):
        return None
    # protocol-check-f: ``rpc.`` is the JSON-RPC reserved
    # system-extension namespace, never an application method.
    if label.casefold().startswith("rpc."):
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
    # protocol-check-e: an unknown envelope field is a second
    # payload beside the judged frame, never extension data
    # this authority silently rides.
    if any(key not in _ENVELOPE_FIELDS for key in frame):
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
        # A request id is never null; null is the parse-error
        # response id only, a notification omits id entirely.
        if frame.get("id", 0) is None:
            return None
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
    # A null-id result matches no request and fakes success;
    # only an error (parse failure) may carry the null id.
    if "result" in frame and frame["id"] is None:
        return None
    if "error" in frame:
        error = frame["error"]
        if type(error) is not dict:
            return None
        error = _canonical_fields(error, _ERROR_FIELDS)
        if error is None or any(key not in _ERROR_FIELDS
                                for key in error):
            return None
        code = error.get("code")
        message = error.get("message")
        if type(code) is not int or not (-(2 ** 31) <= code < 2 ** 31) \
                or type(message) is not str \
                or not message.strip() \
                or len(message) > MAX_ERROR_MESSAGE_CHARS \
                or any(unicodedata.category(ch) in
                       ("Cf", "Cs", "Co", "Cn", "Zl", "Zp")
                       or (unicodedata.category(ch) == "Cc"
                           and ch not in "\n\t")
                       for ch in message):
            return None
        # Display text never carries a secret shape (plain,
        # split or encoded; distill authority judges).
        from src.common.distill_value import secret_shaped
        if secret_shaped(message):
            return None
        frame["error"] = error
    return frame


def encode_jsonrpc_frame(obj: Any) -> bytes:
    """One line one frame; garbage/oversize raises ValueError."""
    frame = jsonrpc_envelope_or_none(obj)
    if frame is None:
        raise ValueError("frame is not a valid JSON-RPC 2.0 envelope")
    line = json.dumps(frame, ensure_ascii=False,
                      separators=JSON_COMPACT_SEPARATORS, allow_nan=False)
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
    # Exact types only: an evil bytes subclass __len__ hook
    # crashed judgement instead of failing closed.
    if type(line) not in (bytes, bytearray) \
            or len(line) > MAX_FRAME_BYTES:
        return None
    try:
        from src.common.json_codec import finite_parse_float
        obj = json.loads(bytes(line).decode("utf-8"),
                         object_pairs_hook=_no_duplicates,
                         parse_constant=_reject_constant, parse_float=finite_parse_float)
    except (ValueError, UnicodeDecodeError, RecursionError):
        return None
    return jsonrpc_envelope_or_none(obj)


def _retained_line(line: str) -> str:
    """Honest retained line: invisible controls stripped and
    secret shapes redacted by the redaction authority."""
    from src.common.distill_value import secret_shaped
    from src.common.redaction import redact_text
    # protocol-check-f: Cc controls (ESC/BEL/C1 CSI) rode the
    # retained line as terminal escape injection.
    cleaned = "".join(
        ch for ch in line[:MAX_RETAINED_LINE]
        if unicodedata.category(ch) not in
        UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES)
    # Split/encoded secret shapes redact_text alone missed;
    # the whole retained line reads as a marker, never rides.
    if secret_shaped(cleaned):
        return "<redacted line>"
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
    # protocol-check-f: splitlines also breaks on U+2028/
    # U+0085/VT/FF inside JSON string values, losing the
    # event; NDJSON framing is LF (CRLF tolerated) only.
    for raw_line in text.split("\n"):
        line = raw_line[:-1] if raw_line.endswith("\r") else raw_line
        # Blank lines count toward the bounded scan: an
        # unbounded blank prefix scanned without limit, and
        # a garbage prefix hid later real events.  Scan is
        # bounded, judged events collect to their cap, and
        # anything past the scan is honestly truncated.
        scanned += 1
        if scanned > MAX_NDJSON_SCAN_LINES:
            truncated = True
            break
        if not line.strip():
            continue
        if len(line) > MAX_FRAME_BYTES or (
                len(line) > MAX_FRAME_BYTES // 4 and len(
                    line.encode("utf-8", errors="replace"))
                > MAX_FRAME_BYTES):
            if len(unparsed) < MAX_NDJSON_UNPARSED:
                unparsed.append(_retained_line(line))
            else:
                truncated = True
            continue
        try:
            from src.common.json_codec import finite_parse_float
            obj = json.loads(line, object_pairs_hook=_no_duplicates,
                             parse_constant=_reject_constant, parse_float=finite_parse_float)
            cleaned = clean_json_value(obj)
        except (ValueError, RecursionError):
            if len(unparsed) < MAX_NDJSON_UNPARSED:
                unparsed.append(_retained_line(line))
            else:
                truncated = True
            continue
        if type(cleaned) is dict:
            if len(events) < MAX_NDJSON_EVENTS:
                events.append(cleaned)
            else:
                truncated = True
        elif len(unparsed) < MAX_NDJSON_UNPARSED:
            unparsed.append(_retained_line(line))
        else:
            truncated = True
    if truncated:
        unparsed.append("<truncated output>")
    return events, unparsed
