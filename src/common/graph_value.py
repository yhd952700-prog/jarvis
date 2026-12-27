"""Code-graph dedupe shape judgement sole authority
(dedupe-check 20261227).

Container space never stringified into the IPC envelope,
bare/secret params never ride, garbage envelope never
touches the sidecar, and a tampered verdict (negative /
bool / duplicate / out-of-range dedupe indices, fake
counts, unknown outcome/code) never backfills. Envelope
judgement delegates failure_value; TS core unchanged.
Stock bad rows are not rewritten or deleted.
"""
from __future__ import annotations

from types import MappingProxyType
from typing import Any, Dict, Optional

__all__ = [
    "graph_error_parts",
    "graph_verdict_or_none",
    "judged_graph_method",
    "judged_graph_params",
    "judged_graph_space",
]

_CODES = {
    "space_gate": {"space_required"},
    "load_gate": {"not_built"},
    "concept_gate": {"concept_required"},
    "nodes_dedupe": set(),
    "match_select": set(),
    "link_select": set(),
    "callers_filter": set(),
    "status_finalize": {"not_built"},
    "build_preflight": {"root_not_dir", "not_installed",
                        "space_required"},
    "build_outcome": set(),
}
_SELECT = {"nodes_dedupe", "match_select", "link_select",
           "callers_filter"}


def judged_graph_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_graph_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_graph_params(value: Any) -> Optional[Dict[str, Any]]:
    """Plain mapping params, secret keys dropped; evil dict
    subclass hooks never run."""
    from src.common.failure_value import failure_params_or_none
    if value is not None and type(value) not in (dict, MappingProxyType):
        return None
    return failure_params_or_none(value)


def graph_error_parts(error: Any) -> Dict[str, Any]:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "code graph core refused"
    return parts


def _fact_errors(facts: Dict[str, Any]) -> set:
    found = set()
    for key, value in facts.items():
        if key.endswith("_error") and type(value) is str and value:
            found.add(value)
    rows = facts.get("rows")
    if type(rows) is list:
        for row in rows:
            if type(row) is dict:
                error = row.get("error")
                if type(error) is str and error:
                    found.add(error)
    return found


def _indices_ok(indices: Any, bound: int, ordered: bool) -> bool:
    if type(indices) is not list or len(indices) > bound:
        return False
    seen = set()
    previous = -1
    for index in indices:
        if type(index) is not int or not 0 <= index < bound:
            return False
        if index in seen:
            return False
        if ordered and index <= previous:
            return False
        seen.add(index)
        previous = index
    return True


def graph_verdict_or_none(method: Any, verdict: Any,
                          facts: Any) -> Optional[Dict[str, Any]]:
    """Only the TS core's emitted shape, consistent with the
    probe facts sent. Garbage reads None (fail-closed)."""
    if type(method) is not str or method not in _CODES:
        return None
    if type(verdict) is not dict or type(facts) is not dict:
        return None
    error = verdict.get("error")
    code = verdict.get("code")
    if error is not None:
        if type(error) is not str or error not in _fact_errors(facts):
            return None
        if code is not None or set(verdict) != {"error", "code"}:
            return None
        return verdict
    if code is not None:
        if type(code) is not str or code not in _CODES[method]:
            return None
        if set(verdict) != {"error", "code"}:
            return None
        # Code must agree with the facts that produce it.
        if code == "space_required" \
                and facts.get("space_nonempty") is True:
            return None
        if code == "concept_required" \
                and facts.get("concept_nonempty") is True:
            return None
        if code == "root_not_dir" \
                and facts.get("root_is_dir") is True:
            return None
        if code == "not_installed" \
                and facts.get("exe_present") is True:
            return None
        if code == "not_built" and method == "load_gate" \
                and facts.get("is_file") is True:
            return None
        return verdict
    if method in _SELECT:
        if set(verdict) != {"error", "code", "indices"}:
            return None
        rows = facts.get("rows")
        bound = len(rows) if type(rows) is list else 0
        ordered = method != "nodes_dedupe"
        return verdict if _indices_ok(
            verdict["indices"], bound, ordered) else None
    if method == "status_finalize":
        include = verdict.get("include_counts")
        if type(include) is not bool:
            return None
        if not include:
            return verdict if set(verdict) == {
                "error", "code", "include_counts"} else None
        if set(verdict) != {"error", "code", "include_counts",
                            "nodes", "links"}:
            return None
        for key, fact in (("nodes", "nodes_len"),
                          ("links", "links_len")):
            value = verdict[key]
            if type(value) is not int or value < 0 \
                    or value != facts.get(fact):
                return None
        return verdict
    if method == "build_outcome":
        if set(verdict) != {"error", "code", "outcome"}:
            return None
        return verdict if verdict["outcome"] in (
            "success", "fallback", "fail") else None
    return verdict if set(verdict) == {"error", "code"} else None
