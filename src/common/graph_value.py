"""Code-graph + graph-summary shape judgement sole
 authority (dedupe-check + graph-check 20261227).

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
    "summary_error_parts",
    "summary_verdict_or_none",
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
# graph-check-b: bounded scans/indices/counts; a judged
# verdict is a copy, never the caller's dict alias.
_MAX_ROWS = 100000
_MAX_INDEX = 1000000
_MAX_COUNT = 1000000000
_MAX_ERROR = 256


def _keys_exact(mapping: Dict[str, Any]) -> bool:
    return all(type(key) is str for key in mapping)


def _copy(verdict: Dict[str, Any]) -> Dict[str, Any]:
    out = {}
    for key, value in verdict.items():
        if type(value) is list:
            value = [list(item) if type(item) is list else item
                     for item in value]
        out[key] = value
    return out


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
    from src.common.session_value import secret_shaped_text
    found = set()
    for key, value in facts.items():
        if type(key) is str and key.endswith("_error") \
                and type(value) is str and value \
                and len(value) <= _MAX_ERROR:
            found.add(value)
    rows = facts.get("rows")
    if type(rows) is list:
        for row in rows[:_MAX_ROWS]:
            if type(row) is dict:
                error = row.get("error")
                if type(error) is str and error \
                        and len(error) <= _MAX_ERROR:
                    found.add(error)
    return {e for e in found if not secret_shaped_text(e)}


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
    if type(verdict) is not dict or type(facts) is not dict \
            or not _keys_exact(verdict):
        return None
    error = verdict.get("error")
    code = verdict.get("code")
    if error is not None:
        if type(error) is not str or error not in _fact_errors(facts):
            return None
        if code is not None or set(verdict) != {"error", "code"}:
            return None
        return _copy(verdict)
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
        return _copy(verdict)
    if method in _SELECT:
        if set(verdict) != {"error", "code", "indices"}:
            return None
        rows = facts.get("rows")
        bound = min(len(rows), _MAX_ROWS) if type(rows) is list else 0
        ordered = method != "nodes_dedupe"
        return _copy(verdict) if _indices_ok(
            verdict["indices"], bound, ordered) else None
    if method == "status_finalize":
        include = verdict.get("include_counts")
        if type(include) is not bool:
            return None
        if not include:
            return _copy(verdict) if set(verdict) == {
                "error", "code", "include_counts"} else None
        if set(verdict) != {"error", "code", "include_counts",
                            "nodes", "links"}:
            return None
        for key, fact in (("nodes", "nodes_len"),
                          ("links", "links_len")):
            value = verdict[key]
            if type(value) is not int or not 0 <= value <= _MAX_COUNT \
                    or value != facts.get(fact):
                return None
        return _copy(verdict)
    if method == "build_outcome":
        if set(verdict) != {"error", "code", "outcome"}:
            return None
        return _copy(verdict) if type(verdict["outcome"]) is str \
            and verdict["outcome"] in (
                "success", "fallback", "fail") else None
    return _copy(verdict) if set(verdict) == {"error", "code"} else None


def summary_error_parts(error: Any) -> Dict[str, Any]:
    """Judged graph-summary error parts (graph-check)."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "graph summary core refused"
    return parts


_SUMMARY_ACTIONS = {
    "space": {"refuse_space", "space_ok"},
    "graph_gate": {"at_ok", "refuse_at"},
    "summary_gate": {"refuse_cap", "refuse_cap_positive", "cap_ok"},
    "plan_gate": {"now_ok", "refuse_now"},
    "graph": {"refuse_items_list", "refuse_items_entry",
              "refuse_field", "refuse_from", "refuse_to",
              "refuse_window", "graph"},
    "summary": {"refuse_items_list", "refuse_items_entry",
                "refuse_sentences_required", "refuse_sentence",
                "summary"},
    "summary_slice": {"summary_slice"},
    "plan": {"refuse_items_list", "refuse_items_entry",
             "refuse_entry", "refuse_expires", "plan"},
}


def _int_list(value: Any) -> Optional[list]:
    if type(value) is not list or len(value) > _MAX_ROWS:
        return None
    if any(type(item) is not int
           or not 0 <= item < _MAX_INDEX for item in value):
        return None
    return list(value)


def _scan_facts(facts: Dict[str, Any]):
    """(kept entry indices, dropped) from probe rows, or None."""
    rows = facts.get("rows")
    if type(rows) is not list or len(rows) > _MAX_ROWS:
        return None
    kept, dropped = [], 0
    for row in rows:
        if type(row) is not dict:
            return None
        if row.get("is_dict") is not True:
            continue
        index = row.get("entry_index")
        if type(index) is not int \
                or not 0 <= index < _MAX_INDEX:
            return None
        if row.get("tag_present") is True \
                and row.get("tag_eq_space") is False:
            dropped += 1
            continue
        kept.append(index)
    if len(set(kept)) != len(kept):
        return None
    return kept, dropped


def summary_verdict_or_none(verdict: Any,
                            facts: Any) -> Optional[Dict[str, Any]]:
    """Only the TS graph-summary core's emitted shape,
    consistent with the probe facts sent (graph-check).
    Garbage reads None (fail-closed): a negative field
    index never wraps, fake dropped counts and foreign
    indices never backfill."""
    if type(verdict) is not dict or type(facts) is not dict \
            or not _keys_exact(verdict):
        return None
    phase = facts.get("phase")
    if type(phase) is not str or phase not in _SUMMARY_ACTIONS:
        return None
    action = verdict.get("action")
    if type(action) is not str \
            or action not in _SUMMARY_ACTIONS[phase]:
        return None
    if phase in ("space", "graph_gate", "summary_gate",
                 "plan_gate"):
        if set(verdict) != {"action"}:
            return None
        if phase == "space":
            refuse = facts.get("space_is_str") is not True \
                or facts.get("space_blank") is True
            return _copy(verdict) if (action == "refuse_space") == refuse \
                else None
        if phase == "graph_gate":
            return _copy(verdict) if (action == "at_ok") == \
                (facts.get("at_ok") is True) else None
        if phase == "plan_gate":
            if facts.get("now_present") is not True:
                return _copy(verdict) if action == "now_ok" else None
            return _copy(verdict) if (action == "now_ok") == \
                (facts.get("now_ok") is True) else None
        # summary_gate
        if facts.get("cap_is_bool") is True \
                or facts.get("cap_is_int") is not True \
                or facts.get("cap_lt_zero") is True:
            return _copy(verdict) if action == "refuse_cap" else None
        if facts.get("cap_eq_zero") is True:
            return _copy(verdict) if action == "refuse_cap_positive" \
                else None
        return _copy(verdict) if action == "cap_ok" else None
    if action == "refuse_items_list":
        if set(verdict) != {"action"} \
                or facts.get("items_is_list") is not False:
            return None
        return _copy(verdict)
    if action == "refuse_items_entry":
        rows = facts.get("rows")
        if set(verdict) != {"action"} or type(rows) is not list \
                or not any(type(r) is dict
                           and r.get("is_dict") is False
                           for r in rows):
            return None
        return _copy(verdict)
    if action == "refuse_field":
        index = verdict.get("field_index")
        rows = facts.get("rows")
        if set(verdict) != {"action", "field_index"} \
                or type(index) is not int or not 0 <= index <= 3 \
                or type(rows) is not list \
                or not any(type(r) is dict
                           and r.get("missing_field") == index
                           and type(r.get("missing_field")) is int
                           for r in rows[:_MAX_ROWS]):
            return None
        return _copy(verdict)
    if action in ("refuse_from", "refuse_to", "refuse_window",
                  "refuse_sentences_required", "refuse_sentence",
                  "refuse_entry", "refuse_expires"):
        return _copy(verdict) if set(verdict) == {"action"} else None
    if action == "summary_slice":
        chosen = _int_list(verdict.get("chosen"))
        ranked = _int_list(facts.get("ranked"))
        if set(verdict) != {"action", "chosen"} \
                or chosen is None or ranked is None \
                or chosen != sorted(set(chosen)) \
                or not set(chosen) <= set(ranked):
            return None
        return _copy(verdict)
    scan = _scan_facts(facts)
    if scan is None or facts.get("items_is_list") is not True:
        return None
    kept, dropped = scan
    if verdict.get("dropped_cross_space") != dropped \
            or type(verdict.get("dropped_cross_space")) is not int:
        return None
    if action == "graph":
        active = _int_list(verdict.get("active"))
        expired = _int_list(verdict.get("expired"))
        if set(verdict) != {"action", "active", "expired",
                            "dropped_cross_space"} \
                or active is None or expired is None \
                or sorted(active + expired) != sorted(kept):
            return None
        return _copy(verdict)
    if action == "summary":
        ranked = _int_list(verdict.get("ranked"))
        if set(verdict) != {"action", "ranked",
                            "dropped_cross_space"} \
                or ranked is None \
                or sorted(ranked) != list(range(len(kept))):
            return None
        return _copy(verdict)
    # plan
    groups = verdict.get("duplicate_groups")
    expired = _int_list(verdict.get("expired"))
    if set(verdict) != {"action", "duplicate_groups", "expired",
                        "dropped_cross_space"} \
            or type(groups) is not list or expired is None \
            or len(set(expired)) != len(expired) \
            or not set(expired) <= set(kept):
        return None
    seen: set = set()
    for group in groups:
        members = _int_list(group)
        if members is None or len(members) < 2 \
                or len(set(members)) != len(members) \
                or not set(members) <= set(kept) \
                or seen & set(members):
            return None
        seen |= set(members)
    return _copy(verdict)
