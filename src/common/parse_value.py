"""Parse shape judgement sole authority (parse-check 20261227,
residuals parse-check-b 20261228: shadow-digit length_str crashed
the verdict judgement while fullwidth/Arabic digits and leading
zeros read canonical, an evil str verdict action rode into the
judged verdict, shadow duplicate fact keys rode into the IPC
request, and parse_result_ok accepted shadow duplicate /
bidi / PUA / secret-shaped keys, -0.0 and unbounded total text).

Residuals parse-check-c 20261228: secret/split/bidi/PUA/
surrogate string values rode the repair accept face while keys
were judged, entity/percent/empty-punctuation duplicate keys
posed a second identity, a 500k-key dict scanned ~35s before
the node cap (children counted on pop), and missing/extra
staged facts still built/verdicted.  Residual parse surfaces
trusted tampered shapes: the dual-engine
llm-json adapter stringified a container Space (secret included)
into the IPC envelope, crashed on an unhashable method, echoed an
unknown method, rode bare/secret params into the request, crashed
unwrap on non-mapping response/error while container error reprs
rode into the raised error, echoed transport/sidecar exception
text, accepted a garbage sidecar outcome (missing outcome
KeyError), and the caller backfilled verdicts unjudged -- garbage
actions fell through, a raise source KeyError echoed, container
messages repr'd into ValueError, and a repair ``accept`` returned
None/scalar/NaN with no opener in the text.  ``parse_json_object``
let duplicate keys last-win, ``1e999`` read inf, nodes were
unbounded, and evil str subclass hooks threw their secret.
Garbage now fails closed: only exact TS verdicts consistent with
the staged facts cross, envelope/params/error judgement delegates
to ``failure_value``, and repaired/parsed results are bounded,
finite, exact-container shapes.  Tool-call parsing
(toolcall-check), argument shapes (argument-check) and the TS
judgement core itself are not redone.
"""
from __future__ import annotations

import math
import unicodedata
from typing import Any, Dict, Optional

from .failure_value import (
    failure_error_parts,
    failure_method_or_none,
    failure_params_or_none,
    failure_space_or_none,
)

__all__ = [
    "parse_envelope_space",
    "parse_error_parts",
    "parse_exact_text_or_none",
    "parse_method_or_none",
    "parse_params_or_none",
    "parse_params_shadow_ok",
    "parse_result_ok",
    "parse_space_or_none",
    "parse_verdict_or_none",
]

GLOBAL_SPACE = "global_legacy"
MAX_RESULT_DEPTH = 64
MAX_RESULT_NODES = 100000
MAX_RESULT_TEXT = 1000000
MAX_RESULT_TOTAL_TEXT = 2000000

_REASON_MESSAGES = {
    "space_mismatch":
        "payload space does not match the signed envelope space",
    "space_missing": "space_id is required",
    "unknown_method": "unknown llm-json method",
    "bad_length": "length_str must be a decimal integer",
    "bad_opener_index": "opener_index must be 0 or 1",
}

_OPENERS = ("[", "{")
_MESSAGES = {
    "raise_no_content": "模型没有返回内容",
    "raise_too_long": "模型输出过长，拒绝修复解析",
    "raise_not_json": "模型输出不是合法 JSON",
}


def parse_envelope_space(value: Any) -> str:
    """Bounded single-token Space; garbage reads global bucket."""
    return failure_space_or_none(value) or GLOBAL_SPACE


def parse_space_or_none(value: Any) -> Optional[str]:
    return failure_space_or_none(value)


def parse_method_or_none(value: Any, methods: Any) -> Optional[str]:
    return failure_method_or_none(value, methods)


def parse_params_or_none(value: Any) -> Optional[Dict[str, Any]]:
    return failure_params_or_none(value)


def parse_error_parts(error: Any) -> Dict[str, Any]:
    """Judged refusal parts; message fixed per known reason.

    The TS unknown_method message echoes the method, so a supplied
    message never rides -- only fixed text for a known reason.
    """
    parts = failure_error_parts(error)
    reason = parts["reason"]
    if reason not in _REASON_MESSAGES:
        return {"name": "Error",
                "message": "llm-json core refused",
                "reason": None, "params": {}}
    return {"name": parts["name"],
            "message": _REASON_MESSAGES[reason],
            "reason": reason, "params": parts["params"]}


def parse_exact_text_or_none(value: Any,
                             limit: int = MAX_RESULT_TEXT
                             ) -> Optional[str]:
    """Exact copy of real text; subclass hooks never run."""
    if type(limit) is not int or limit < 0:
        return None
    if not isinstance(value, str):
        return None
    text = str.__getitem__(value, slice(None))
    return text if len(text) <= limit else None


def _key_identity(key: str, squashed_key) -> str:
    """Decoded squashed identity; empty/punct keys share one."""
    decoded = key
    if any(ch in decoded for ch in "%&\\"):
        import html as _html
        from urllib.parse import unquote

        for _ in range(3):
            nxt = _html.unescape(unquote(decoded))
            if nxt == decoded:
                break
            decoded = nxt
    return squashed_key(decoded) or "\x00empty"


def _value_text_ok(text: str, secret_shaped) -> bool:
    if any(unicodedata.category(ch).startswith("C")
           and ch not in "\n\t\r\u200c\u200d" for ch in text):
        return False
    return not (text and secret_shaped(text))


def parse_result_ok(value: Any) -> bool:
    """Bounded finite exact-container JSON result shape.

    Only exact list/dict/str/int/float/bool/None, finite floats,
    bounded depth/nodes/text; cycles and subclass hooks refuse.
    """
    if type(value) not in (list, dict):
        return False
    from .catalog_value import squashed_key
    from .distill_value import secret_shaped

    nodes = 0
    total_text = 0
    stack = [(value, 0)]
    seen = set()
    while stack:
        node, depth = stack.pop()
        nodes += 1
        if nodes > MAX_RESULT_NODES or depth > MAX_RESULT_DEPTH:
            return False
        kind = type(node)
        if kind is dict:
            if id(node) in seen or len(node) > MAX_RESULT_NODES \
                    or nodes + len(stack) + len(node) \
                    > MAX_RESULT_NODES:
                return False
            seen.add(id(node))
            squashed_seen = set()
            for key, item in dict.items(node):
                if type(key) is not str or len(key) > MAX_RESULT_TEXT:
                    return False
                total_text += len(key)
                if total_text > MAX_RESULT_TOTAL_TEXT:
                    return False
                if any(unicodedata.category(ch).startswith("C")
                       for ch in key):
                    return False
                if key and secret_shaped(key):
                    return False
                squashed = _key_identity(key, squashed_key)
                if squashed in squashed_seen:
                    return False
                squashed_seen.add(squashed)
                stack.append((item, depth + 1))
        elif kind is list:
            if id(node) in seen or len(node) > MAX_RESULT_NODES \
                    or nodes + len(stack) + len(node) \
                    > MAX_RESULT_NODES:
                return False
            seen.add(id(node))
            for item in list.__iter__(node):
                stack.append((item, depth + 1))
        elif kind is str:
            if len(node) > MAX_RESULT_TEXT:
                return False
            total_text += len(node)
            if total_text > MAX_RESULT_TOTAL_TEXT:
                return False
            if not _value_text_ok(node, secret_shaped):
                return False
        elif kind is float:
            if not math.isfinite(node):
                return False
            if node == 0 and math.copysign(1.0, node) < 0:
                return False
        elif kind is int:
            if abs(node) > 10 ** 18:
                return False
        elif node is not None and kind is not bool:
            return False
    return True


def _bool_fact(params: Dict[str, Any], key: str) -> Optional[bool]:
    value = dict.get(params, key)
    return value if type(value) is bool else None


def _expected(method: str,
              params: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """The one verdict TS emits for these staged facts, else None."""
    if method == "input_gate":
        if _bool_fact(params, "isinstance_error"):
            return {"action": "raise", "source": "isinstance"}
        if _bool_fact(params, "is_str") is not True:
            return {"action": "raise_no_content",
                    "message": _MESSAGES["raise_no_content"]}
        if _bool_fact(params, "strip_error"):
            return {"action": "raise", "source": "input_strip"}
        if _bool_fact(params, "strip_empty"):
            return {"action": "raise_no_content",
                    "message": _MESSAGES["raise_no_content"]}
        if _bool_fact(params, "strip_empty") is not False:
            return None
        return {"action": "probe_length"}
    if method == "length_gate":
        if _bool_fact(params, "length_error"):
            return {"action": "raise", "source": "length"}
        length_str = dict.get(params, "length_str")
        if type(length_str) is not str or not length_str.isascii() \
                or not length_str.isdigit() or len(length_str) > 19 \
                or (len(length_str) > 1
                    and length_str.startswith("0")):
            return None
        if int(length_str) > 1_000_000:
            return {"action": "raise_too_long",
                    "message": _MESSAGES["raise_too_long"]}
        return {"action": "probe_strip"}
    if method == "strip_gate":
        if _bool_fact(params, "strip_error"):
            return {"action": "raise", "source": "strip"}
        if _bool_fact(params, "strip_error") is not False:
            return None
        return {"action": "probe_fence"}
    if method == "fence_gate":
        if _bool_fact(params, "startswith_error"):
            return {"action": "raise", "source": "startswith"}
        if _bool_fact(params, "starts_fence") is not True:
            if _bool_fact(params, "starts_fence") is not False:
                return None
            return {"action": "probe_import"}
        if _bool_fact(params, "find_error"):
            return {"action": "raise", "source": "fence_find"}
        if _bool_fact(params, "eq_error"):
            return {"action": "raise", "source": "fence_eq"}
        minus = _bool_fact(params, "newline_is_minus_one")
        if minus is None:
            return None
        return {"action": "probe_tail" if minus else "slice_head"}
    if method == "head_slice":
        if _bool_fact(params, "slice_error"):
            return {"action": "raise", "source": "head_slice"}
        if _bool_fact(params, "slice_error") is not False:
            return None
        return {"action": "probe_tail"}
    if method == "tail_gate":
        if _bool_fact(params, "rstrip_error"):
            return {"action": "raise", "source": "rstrip"}
        if _bool_fact(params, "endswith_error"):
            return {"action": "raise", "source": "endswith"}
        ends = _bool_fact(params, "ends_fence")
        if ends is None:
            return None
        return {"action": "slice_tail" if ends else "probe_import"}
    if method == "tail_slice":
        if _bool_fact(params, "rstrip_error"):
            return {"action": "raise", "source": "tail_rstrip"}
        if _bool_fact(params, "slice_error"):
            return {"action": "raise", "source": "tail_slice"}
        if _bool_fact(params, "rstrip_error") is not False \
                or _bool_fact(params, "slice_error") is not False:
            return None
        return {"action": "probe_import"}
    if method == "import_gate":
        if _bool_fact(params, "import_error"):
            return {"action": "raise", "source": "import"}
        if _bool_fact(params, "import_error") is not False:
            return None
        return {"action": "opener", "opener": "[",
                "opener_index": 0}
    if method in ("opener_find", "repair_outcome"):
        index = dict.get(params, "opener_index")
        if type(index) is not int or index not in (0, 1):
            return None
        nxt = ({"action": "opener", "opener": "{",
                "opener_index": 1} if index == 0 else
               {"action": "raise_not_json",
                "message": _MESSAGES["raise_not_json"]})
        if method == "opener_find":
            if _bool_fact(params, "find_error"):
                return {"action": "raise", "source": "opener_find"}
            if _bool_fact(params, "eq_error"):
                return {"action": "raise", "source": "opener_eq"}
            minus = _bool_fact(params, "index_is_minus_one")
            if minus is None:
                return None
            return nxt if minus else {"action": "repair"}
        if _bool_fact(params, "slice_error"):
            return {"action": "raise", "source": "repair_slice"}
        if _bool_fact(params, "loads_error"):
            return {"action": "raise", "source": "repair_loads"}
        if _bool_fact(params, "isinstance_error"):
            return {"action": "raise",
                    "source": "result_isinstance"}
        accepted = _bool_fact(params, "result_accepted")
        if accepted is None:
            return None
        return {"action": "accept"} if accepted else nxt
    return None


_FACT_KEYS = {
    "input_gate": ("isinstance_error", "is_str", "strip_error",
                   "strip_empty"),
    "length_gate": ("length_error", "length_str"),
    "strip_gate": ("strip_error",),
    "fence_gate": ("startswith_error", "starts_fence", "find_error",
                   "eq_error", "newline_is_minus_one"),
    "head_slice": ("slice_error",),
    "tail_gate": ("rstrip_error", "endswith_error", "ends_fence"),
    "tail_slice": ("rstrip_error", "slice_error"),
    "import_gate": ("import_error",),
    "opener_find": ("opener_index", "find_error", "eq_error",
                    "index_is_minus_one"),
    "repair_outcome": ("opener_index", "slice_error", "loads_error",
                       "isinstance_error", "result_accepted"),
}


def parse_params_shadow_ok(method: Any, params: Any) -> bool:
    """Exactly the staged fact keys, no shadow/extra/missing.

    A fullwidth/camel/separator spelling of a fact key is a second
    fact identity riding into the IPC request (parse-check-b);
    missing facts read as absent and extra keys (a second
    space_id) rode too (parse-check-c), so the producer fact
    set is exact.
    """
    if type(method) is not str or type(params) is not dict:
        return False
    known = _FACT_KEYS.get(method)
    if known is None:
        return False
    from .catalog_value import shadow_known_key

    if set(dict.keys(params)) != set(known):
        return False
    return not any(shadow_known_key(key, known)
                   for key in dict.keys(params))


def parse_verdict_or_none(method: Any, params: Any,
                          verdict: Any) -> Optional[Dict[str, Any]]:
    """Exact TS verdict consistent with staged facts; else None."""
    if type(method) is not str or type(params) is not dict \
            or type(verdict) is not dict:
        return None
    if not parse_params_shadow_ok(method, params):
        return None
    # Staged bool facts are exact bool/None; garbage never reads
    # as an absent fact.
    for key in _FACT_KEYS[method]:
        if key in ("length_str", "opener_index"):
            continue
        value = dict.get(params, key)
        if value is not None and type(value) is not bool:
            return None
    expected = _expected(method, params)
    if expected is None:
        return None
    if set(dict.keys(verdict)) != set(expected):
        return None
    for key, want in expected.items():
        got = dict.get(verdict, key)
        if type(got) is not type(want) or got != want:
            return None
    return dict(expected)
