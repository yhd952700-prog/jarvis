"""Encoding shape judgement sole authority (encoding-check 20261227).

Residual encoding surfaces trusted tampered shapes: the dual-engine
utf16-slice and html-text adapters stringified a container Space
(secret included) into the IPC envelope, crashed on an unhashable
method and bare-string params, rode secret-named params into the
request, crashed unwrap on non-mapping response/error while
container error reprs rode into the raised error, echoed
transport/sidecar exception text, crashed on a missing sidecar
outcome, and caller verdict backfill was unjudged -- utf16 range
``from=-1``/``to=999`` wrapped/clamped silently, ``whole`` on a
slice crashed, marker ``whole_prefix="false"`` read truthy with
``cp_to=-1``, html token indices ``-1``/``999`` wrapped/crashed,
and an ``empty`` verdict returned empty text for a nonempty
document.  Garbage now fails closed: only bounded exact facts and
exact TS verdict shapes consistent with the staged facts cross,
envelope/params/error judgement delegates to ``failure_value``
(params cleaning must not truncate or reshape staged facts --
a cleaned fact that differs from the staged one is refused, never
judged as half a fact table).  Base64/text-decode (codec-check),
JSON codec (json-check), llm-json parsing (parse-check) and the
TS judgement cores themselves are not redone.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from .failure_value import (
    failure_error_parts,
    failure_method_or_none,
    failure_params_or_none,
    failure_space_or_none,
)
from src.common.policy_value import strict_int

__all__ = [
    "encoding_envelope_space",
    "encoding_error_parts",
    "encoding_html_verdict_or_none",
    "encoding_method_or_none",
    "encoding_params_or_none",
    "encoding_space_or_none",
    "encoding_utf16_verdict_or_none",
]

GLOBAL_SPACE = "global_legacy"

# Wide enough for real fact tables (unit classes for a long
# channel text, an html tree); cleaning past these bounds would
# truncate, which the equality check below refuses instead.
_MAX_DEPTH = 1024
_MAX_ITEMS = 4_000_000

_UTF16_KEYS = frozenset({
    "mode", "unit_classes", "cp_units", "cp_space", "text_ok",
    "text_type", "text_sized", "text_len", "start", "end",
    "avoid_le", "max_len", "reserve", "trim_end",
    "space_id", "utf16_slice_space_id",
})
_HTML_KEYS = frozenset({
    "is_str", "strip_error", "strip_empty", "import_error",
    "parser_error", "parse_probe_error", "parse_error",
    "error_log_error", "fatal_error", "tree_error", "tree",
    "space_id", "html_text_space_id",
})

_REASON_MESSAGES = {
    "utf16": {
        "space_mismatch":
            "payload space does not match the signed envelope space",
        "space_missing": "space_id is required",
        "unknown_method": "unknown utf16 slice method",
        "unknown_mode": "unknown utf16 slice mode",
    },
    "html": {
        "space_mismatch":
            "payload space does not match envelope space",
        "space_missing": "space_id is required",
        "unknown_method": "unknown html text method",
    },
}

_UTF16_ERROR_CODES = frozenset({
    "text_encode", "text_len", "avoid_compare", "avoid_ge",
    "avoid_huge", "avoid_range", "avoid_index", "slice_index",
    "slice_slice", "start_compare", "end_compare", "floor_nan",
    "floor_overflow", "floor_type", "marker_compare",
    "marker_slice", "reserve_sub",
})


def encoding_envelope_space(value: Any) -> str:
    """Bounded single-token Space; garbage reads global bucket."""
    return failure_space_or_none(value) or GLOBAL_SPACE


def encoding_space_or_none(value: Any) -> Optional[str]:
    return failure_space_or_none(value)


def encoding_method_or_none(value: Any, methods: Any) -> Optional[str]:
    return failure_method_or_none(value, methods)


def _same_fact(staged: Any, cleaned: Any) -> bool:
    """Exact structural equality; subclass hooks never run."""
    if type(staged) is not type(cleaned):
        # tuple facts clean to lists; that reshape is not a fact
        # the TS core staged, refuse rather than guess.
        return False
    if type(staged) is dict:
        if set(dict.keys(staged)) != set(dict.keys(cleaned)):
            return False
        return all(
            _same_fact(dict.get(staged, key), dict.get(cleaned, key))
            for key in dict.keys(staged))
    if type(staged) is list:
        if list.__len__(staged) != list.__len__(cleaned):
            return False
        return all(
            _same_fact(list.__getitem__(staged, i),
                       list.__getitem__(cleaned, i))
            for i in range(list.__len__(staged)))
    if type(staged) is float:
        return staged == cleaned or (staged != staged
                                     and cleaned != cleaned)
    return staged == cleaned


def encoding_params_or_none(
        value: Any, core: str) -> Optional[Dict[str, Any]]:
    """Judged fact params for one core; garbage reads None.

    Secret-named and unknown keys drop (never ride IPC); a known
    fact that cleaning truncates or reshapes refuses the whole
    call instead of judging half a fact table.
    """
    keys = _UTF16_KEYS if core == "utf16" else _HTML_KEYS
    # Fact strings are tag-name hashes by design; the secret
    # scan dropped sha256 hashes and refused every html call
    # (ci33-misc). Whitelist + _same_fact below is the guard.
    cleaned = failure_params_or_none(
        value, max_depth=_MAX_DEPTH, max_items=_MAX_ITEMS,
        scan_secrets=False)
    if cleaned is None:
        return None
    if value is None:
        return {}
    try:
        staged = dict(dict.items(value)) \
            if type(value) is dict else dict(value)
    except Exception:
        return None
    out: Dict[str, Any] = {}
    for key in keys:
        if key not in staged:
            continue
        if key not in cleaned:
            return None
        if not _same_fact(staged[key], cleaned[key]):
            return None
        out[key] = cleaned[key]
    return out


def encoding_error_parts(error: Any, core: str) -> Dict[str, Any]:
    """Judged refusal parts; message fixed per known reason.

    TS unknown_method/unknown_mode messages echo the supplied
    name, so a supplied message never rides.
    """
    messages = _REASON_MESSAGES[core]
    parts = failure_error_parts(error)
    reason = parts["reason"]
    if reason not in messages:
        return {"name": "Error",
                "message": f"{core} core refused",
                "reason": None, "params": {}}
    return {"name": parts["name"],
            "message": messages[reason],
            "reason": reason, "params": parts["params"]}


_exact_int = strict_int  # sole authority (ci-other-cluster-a18)


def _fact_len(params: Dict[str, Any], key: str) -> Optional[int]:
    value = dict.get(params, key)
    if type(value) is not list:
        return None
    return list.__len__(value)


def encoding_utf16_verdict_or_none(
        params: Any, verdict: Any) -> Optional[Dict[str, Any]]:
    """Only exact TS plan shapes consistent with staged facts."""
    if type(params) is not dict or type(verdict) is not dict:
        return None
    mode = dict.get(params, "mode")
    if mode not in ("avoid", "slice", "clip", "marker"):
        return None
    keys = set(dict.keys(verdict))
    if keys == {"error"}:
        code = dict.get(verdict, "error")
        if type(code) is str and code in _UTF16_ERROR_CODES:
            return {"error": code}
        return None
    action = dict.get(verdict, "action")
    if type(action) is not str:
        return None
    units = _fact_len(params, "unit_classes")
    if mode == "avoid":
        if keys == {"action"} and action in (
                "return_end", "end_minus_1", "end_plus_1"):
            return {"action": action}
        return None
    if action == "whole" and keys == {"action"} \
            and mode in ("clip", "marker"):
        return {"action": "whole"}
    if mode in ("slice", "clip") and action == "range" \
            and keys == {"action", "from", "to"}:
        start = _exact_int(dict.get(verdict, "from"))
        end = _exact_int(dict.get(verdict, "to"))
        if start is None or end is None or units is None \
                or not 0 <= start <= end <= units:
            return None
        return {"action": "range", "from": start, "to": end}
    if mode == "marker" and action == "marker" and keys == {
            "action", "from", "to", "whole_prefix", "cp_to"}:
        start = _exact_int(dict.get(verdict, "from"))
        end = _exact_int(dict.get(verdict, "to"))
        cp_to = _exact_int(dict.get(verdict, "cp_to"))
        whole = dict.get(verdict, "whole_prefix")
        cp_units = _fact_len(params, "cp_units")
        if start != 0 or end is None or cp_to is None \
                or type(whole) is not bool or units is None \
                or cp_units is None \
                or not 0 <= end <= units \
                or not 0 <= cp_to <= cp_units:
            return None
        return {"action": "marker", "from": 0, "to": end,
                "whole_prefix": whole, "cp_to": cp_to}
    return None


def _html_gate_action(params: Dict[str, Any]) -> str:
    """Gate order of the TS core, from staged facts only."""
    if dict.get(params, "is_str") is not True:
        return "error_type"
    if dict.get(params, "strip_error") is True:
        return "raise_probe"
    if dict.get(params, "strip_empty") is True:
        return "empty"
    import_error = dict.get(params, "import_error")
    if import_error == "import":
        return "error_lxml_missing"
    if import_error == "other":
        return "raise_probe"
    for key, action in (
            ("parser_error", "raise_probe"),
            ("parse_probe_error", "raise_probe"),
            ("parse_error", "error_parse"),
            ("error_log_error", "raise_probe"),
            ("fatal_error", "error_fatal"),
            ("tree_error", "raise_probe")):
        if dict.get(params, key) is True:
            return action
    return "ok"


def _max_token_index(node: Any, depth: int = 0) -> Optional[int]:
    """Largest staged token index in the tree fact, else None."""
    if depth > _MAX_DEPTH or type(node) is not list \
            or list.__len__(node) != 4:
        return None
    best = -1
    for fact in (list.__getitem__(node, 1),
                 list.__getitem__(node, 2)):
        if fact is None:
            continue
        if type(fact) is not list or list.__len__(fact) != 3:
            return None
        ids = list.__getitem__(fact, 2)
        if type(ids) is not list:
            return None
        for index in ids:
            if type(index) is not int or index < 0:
                return None
            best = max(best, index)
    children = list.__getitem__(node, 3)
    if type(children) is not list:
        return None
    for child in children:
        child_best = _max_token_index(child, depth + 1)
        if child_best is None:
            return None
        best = max(best, child_best)
    return best


def _pieces_or_none(value: Any, max_index: int) -> Optional[list]:
    if type(value) is not list:
        return None
    out = []
    for piece in value:
        if type(piece) is str:
            if len(piece) > 64 or any(
                    ord(c) < 0x20 and c not in "\n\t"
                    for c in piece):
                return None
            out.append(piece)
        elif type(piece) is list:
            ids = []
            for index in piece:
                if type(index) is not int \
                        or not 0 <= index <= max_index:
                    return None
                ids.append(index)
            out.append(ids)
        else:
            return None
    return out


def encoding_html_verdict_or_none(
        params: Any, verdict: Any) -> Optional[Dict[str, Any]]:
    """Only exact TS verdicts consistent with staged gate facts."""
    if type(params) is not dict or type(verdict) is not dict:
        return None
    expected = _html_gate_action(params)
    action = dict.get(verdict, "action")
    if type(action) is not str or action != expected:
        return None
    keys = set(dict.keys(verdict))
    if expected != "ok":
        return {"action": action} if keys == {"action"} else None
    if keys != {"action", "title_pieces", "text_pieces"}:
        return None
    max_index = _max_token_index(dict.get(params, "tree"))
    if max_index is None:
        return None
    title = dict.get(verdict, "title_pieces")
    if title is not None:
        title = _pieces_or_none(title, max_index)
        if title is None:
            return None
    text = _pieces_or_none(dict.get(verdict, "text_pieces"), max_index)
    if text is None:
        return None
    return {"action": "ok", "title_pieces": title,
            "text_pieces": text}
