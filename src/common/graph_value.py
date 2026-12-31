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
    "judged_graph_document",
    "judged_graph_envelope_space",
    "judged_concept_fold",
    "judged_graph_id_key",
    "judged_graph_json",
    "judged_graph_method",
    "judged_graph_params",
    "judged_graph_space",
    "judged_graph_text",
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
    """Canonical Space identity (graph-check-d: padded /
    fullwidth spellings addressed a second graph directory,
    slash/reserved spellings read as a Space). Judgement
    delegates to the space authority; case is preserved, so
    distinct-case Spaces stay distinct."""
    from src.common.space_value import space_id_or_none
    if type(value) is not str:
        return None
    return space_id_or_none(value)


def judged_graph_envelope_space(value: Any) -> Optional[str]:
    """Envelope identity: canonical Space, or the exact
    global_legacy bucket an invalid claim travels under for
    the TS refusal. The bucket is never a claimed Space:
    consumer gates judge it blank/nonempty=False."""
    if type(value) is str and value == "global_legacy":
        return "global_legacy"
    return judged_graph_space(value)


def judged_graph_text(value: Any, cap: int = 10000) -> Optional[str]:
    """Exact bounded non-secret graph text; shadow glyphs and
    split secrets refuse (delegate memory text authority)."""
    from src.common.memory_value import judged_text_or_none
    return judged_text_or_none(value, cap)


def judged_concept_fold(value: Any) -> str:
    """Concept matching spelling (concept-check 20261228:
    separator/diacritic/homoglyph/paren spellings of a
    concept -- ``alpha beta`` / ``mod-alpha`` / ``cafe`` /
    Cyrillic-а ``alpha`` / ``(alpha)`` -- never matched the
    node they name, while a separator-only concept read as
    a real query that found nothing). Judgement delegates
    to the principal shadow-fold authority (NFKD, homoglyphs,
    marks dropped); separators/punctuation squash away, so
    snake_case, camelCase, spaced and hyphenated spellings
    are one concept. Exact strings only; anything else
    folds empty. Judgement only, stored text never
    rewritten.

    concept-check-b: encoded spellings (``alph&#97;`` /
    ``alph%61`` / ``\\u0061lpha`` concept, label or
    relation) never matched the node they name; decoding
    delegates to the protocol identity authority."""
    if type(value) is not str:
        return ""
    from src.common.principal_names import shadow_fold_text
    from src.common.protocol_value import decoded_identity_text
    return "".join(
        ch for ch in shadow_fold_text(decoded_identity_text(value))
        if ch.isalnum())


def judged_graph_id_key(value: Any):
    """Typed node-id identity (concept-check 20261228: link
    matching used a plain set, so True/1/1.0 were one id
    and a link to the int node rode into the bool node's
    explain). String ids keep graph-check-d semantics
    (fullwidth one node, case distinct); bool/int/float
    are distinct types. None/garbage has no identity.

    concept-check-b: empty/blank string ids collapsed into
    one node hiding the rest (the missing-id shape with a
    blank spelling) and a blank link source matched it;
    blank has no identity, each such node is its own.
    Encoded id spellings (``&#97;lice``) are the bare id,
    decoding delegated to the protocol authority; case
    stays distinct."""
    if type(value) is str:
        import unicodedata
        from src.common.protocol_value import decoded_identity_text
        folded = unicodedata.normalize(
            "NFKC", decoded_identity_text(value)).strip()
        return ("str", folded) if folded else None
    if type(value) is bool:
        return ("bool", value)
    if type(value) is int:
        return ("int", value)
    if type(value) is float:
        import math
        return ("float", value.hex()) if math.isfinite(value) \
            else None
    return None


def judged_graph_document(value: Any) -> Optional[Dict[str, Any]]:
    """Judged graph.json document, else None (graph-check-d:
    a string ``nodes`` counted its characters in status and
    crashed explain, secret node/link fields rode verbatim).
    Only nodes/links survive, rows cleaned by the memory
    context authority (sensitive/shadow keys and secret
    values dropped, non-finite numbers read None)."""
    if type(value) is not dict:
        return None
    from src.common.memory_value import clean_context
    out: Dict[str, Any] = {}
    for key in ("nodes", "links"):
        rows = value.get(key, [])
        if type(rows) is not list or len(rows) > _MAX_ROWS:
            return None
        cleaned = []
        for row in rows:
            if type(row) is not dict:
                return None
            cleaned.append(clean_context(row))
        out[key] = cleaned
    return out


def judged_graph_json(text: Any) -> Optional[Dict[str, Any]]:
    """Strict graph.json parse: duplicate keys, NaN/Infinity
    constants and giant integers refuse instead of last-wins
    / non-JSON riding (graph-check-d)."""
    if type(text) is not str or len(text) > 128 * 1024 * 1024:
        return None
    import json

    def no_dupes(pairs):
        out = {}
        for key, item in pairs:
            if key in out:
                raise ValueError("duplicate key")
            out[key] = item
        return out

    def bounded_int(raw):
        if len(raw.lstrip("-")) > 19:
            raise ValueError("giant int")
        return int(raw)

    try:
        data = json.loads(
            text, object_pairs_hook=no_dupes,
            parse_constant=lambda raw: (_ for _ in ()).throw(
                ValueError("non-json constant")),
            parse_int=bounded_int)
    except (ValueError, RecursionError):
        return None
    return judged_graph_document(data)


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
        # graph-check-d: status not_built only when built
        # but the graph file is missing (TS shape); a
        # tampered verdict hid a built graph.
        if code == "not_built" and method == "status_finalize" \
                and (facts.get("built") is not True
                     or facts.get("is_file") is True):
            return None
        return _copy(verdict)
    if method in _SELECT:
        if set(verdict) != {"error", "code", "indices"}:
            return None
        rows = facts.get("rows")
        bound = min(len(rows), _MAX_ROWS) if type(rows) is list else 0
        ordered = method != "nodes_dedupe"
        if not _indices_ok(verdict["indices"], bound, ordered):
            return None
        # graph-check-d: indices must be exactly the rows the
        # facts select; a tampered verdict selected a
        # non-matching node/link.
        if type(rows) is list and len(rows) <= _MAX_ROWS and all(
                type(r) is dict and type(r.get("index")) is int
                for r in rows):
            if any(r.get("error") is not None for r in rows):
                return None
            expected = None
            if method == "nodes_dedupe" and all(
                    "id_code" in r for r in rows):
                if facts.get("nodes_error") is not None:
                    return None
                order, winner = [], {}
                for r in rows:
                    if r["id_code"] not in winner:
                        order.append(r["id_code"])
                    winner[r["id_code"]] = r["index"]
                expected = [winner[code] for code in order]
            elif method == "match_select" and all(
                    "label_match" in r for r in rows):
                expected = [r["index"] for r in rows
                            if r.get("label_match") is True
                            or r.get("id_match") is True]
            elif method == "link_select" and all(
                    "source_in" in r for r in rows):
                if facts.get("ids_error") is not None or \
                        facts.get("links_head_error") is not None or \
                        facts.get("tail_error") is not None:
                    return None
                expected = [r["index"] for r in rows
                            if r.get("source_in") is True
                            or r.get("target_in") is True]
            elif method == "callers_filter" and all(
                    "target_in" in r for r in rows):
                if facts.get("ids_error") is not None:
                    return None
                expected = [r["index"] for r in rows
                            if r.get("target_in") is True
                            and r.get("relation_calls") is True]
            if expected is not None and verdict["indices"] != expected:
                return None
        return _copy(verdict)
    if method == "status_finalize":
        include = verdict.get("include_counts")
        if type(include) is not bool:
            return None
        # graph-check-d: counts only for a built graph file,
        # and a built graph never hides its counts.
        if "built" in facts:
            if include and (facts.get("built") is not True
                            or facts.get("is_file") is not True):
                return None
            if not include and facts.get("built") is True \
                    and facts.get("is_file") is True:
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
        if type(verdict["outcome"]) is not str or \
                verdict["outcome"] not in (
                    "success", "fallback", "fail"):
            return None
        # graph-check-d: outcome must agree with the process
        # facts; success was fabricable over a failed build.
        if any(key in facts for key in (
                "returncode_zero", "graph_is_file",
                "fallback_is_file")):
            if any(facts.get(key) is not None for key in (
                    "returncode_error", "graph_file_error",
                    "fallback_error")):
                return None
            if facts.get("returncode_zero") is True and \
                    facts.get("graph_is_file") is True:
                expected = "success"
            elif facts.get("fallback_is_file") is True:
                expected = "fallback"
            else:
                expected = "fail"
            if verdict["outcome"] != expected:
                return None
        return _copy(verdict)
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
        if set(verdict) != {"action"}:
            return None
        # graph-check-d: a refusal must agree with the probe
        # facts; refuse_from was fabricable over valid rows.
        scan = _scan_facts(facts)
        if scan is None or facts.get("items_is_list") is not True:
            return None
        kept_idx, _dropped = scan
        by_index = {r["entry_index"]: r for r in facts["rows"]
                    if type(r) is dict
                    and type(r.get("entry_index")) is int}
        kept_rows = [by_index[i] for i in kept_idx
                     if i in by_index]
        if action == "refuse_from":
            ok = any(r.get("from_ok") is False for r in kept_rows)
        elif action == "refuse_to":
            ok = any(r.get("to_present") is True
                     and r.get("to_ok") is False
                     for r in kept_rows)
        elif action == "refuse_window":
            ok = any(r.get("end_lt_start") is True
                     for r in kept_rows)
        elif action == "refuse_sentences_required":
            ok = not kept_rows
        elif action in ("refuse_sentence", "refuse_entry"):
            ok = any(r.get("valid") is False for r in kept_rows)
        else:  # refuse_expires
            ok = any(r.get("expires_present") is True
                     and r.get("expires_ok") is False
                     for r in kept_rows)
        return _copy(verdict) if ok else None
    if action == "summary_slice":
        chosen = _int_list(verdict.get("chosen"))
        ranked = _int_list(facts.get("ranked"))
        if set(verdict) != {"action", "chosen"} \
                or chosen is None or ranked is None \
                or chosen != sorted(set(chosen)) \
                or not set(chosen) <= set(ranked):
            return None
        # graph-check-d: chosen is exactly the ranked prefix
        # the cap keeps; chosen over the cap backfilled extra
        # sentences past max_sentences.
        cap_text = facts.get("cap_index_text")
        if cap_text is not None:
            if type(cap_text) is not str or len(cap_text) > 19 \
                    or not cap_text.lstrip("-").isdigit() \
                    or cap_text in ("", "-"):
                return None
            cap = int(cap_text)
            kept_n = max(len(ranked) + cap, 0) if cap < 0 \
                else min(cap, len(ranked))
            if chosen != sorted(ranked[:kept_n]):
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
        # graph-check-d: active/expired must match the time
        # facts; swapped classification backfilled.
        by_index = {r["entry_index"]: r for r in facts["rows"]
                    if type(r) is dict
                    and type(r.get("entry_index")) is int}
        if all(i in by_index
               and "start_le_moment" in by_index[i]
               for i in kept):
            exp_active, exp_expired = [], []
            for i in kept:
                row = by_index[i]
                if row.get("missing_field") not in (-1, None) \
                        or row.get("from_ok") is not True:
                    return None
                is_active = row.get("start_le_moment") is True and (
                    row.get("to_present") is not True
                    or row.get("moment_lt_end") is True)
                (exp_active if is_active
                 else exp_expired).append(i)
            if active != exp_active or expired != exp_expired:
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
    # graph-check-d: groups/expired must match the norm and
    # expiry facts; fabricated groups named non-duplicates
    # as deletion candidates.
    by_index = {r["entry_index"]: r for r in facts["rows"]
                if type(r) is dict
                and type(r.get("entry_index")) is int}
    if all(i in by_index and "norm_id" in by_index[i]
           for i in kept):
        if any(by_index[i].get("valid") is not True
               for i in kept):
            return None
        grouped: Dict[Any, list] = {}
        for i in kept:
            grouped.setdefault(
                by_index[i].get("norm_id"), []).append(i)
        exp_groups = [g for g in grouped.values() if len(g) > 1]
        exp_expired = [i for i in kept
                       if by_index[i].get("expires_present") is True
                       and by_index[i].get("expires_le_moment")
                       is True]
        if groups != exp_groups or expired != exp_expired:
            return None
    return _copy(verdict)


# Graphify audit 20261229 (Apache-2.0 design, attribution:
# Graphify-Labs/graphify, Copyright 2026 Safi Shamsi and
# the Graphify contributors): every graph edge carries
# provenance -- EXTRACTED (explicit in source) or INFERRED
# (resolved by the tool). Jarvis edges had no provenance
# authority, so an inferred connection could present as
# source fact. Exact spellings only; garbage has no
# provenance and never presents as fact.
_EDGE_PROVENANCE = ("EXTRACTED", "INFERRED")


def judged_edge_provenance(value: Any) -> Optional[str]:
    """Exact edge provenance, else None (fail-closed)."""
    if type(value) is str and value in _EDGE_PROVENANCE:
        return value
    return None


def judged_edge_row_provenance(row: Any) -> Optional[str]:
    """Provenance of a plain edge row, else None."""
    if type(row) is not dict:
        return None
    return judged_edge_provenance(row.get("provenance"))


def edge_may_present_as_fact(value: Any) -> bool:
    """Only an EXTRACTED edge may present as source fact;
    INFERRED and garbage never do."""
    return judged_edge_provenance(value) == "EXTRACTED"
# --- codebase-memory-mcp audit (MIT, Copyright (c) 2025 DeusData) ---
# Design learned: index freshness + coverage checks before answering
# from a code graph. Sole authority: a stale or partial index never
# answers as current; garbage never reads fresh.


def _exact_commit(value: Any) -> Optional[str]:
    if type(value) is not str or len(value) != 40:
        return None
    if any(c not in "0123456789abcdef" for c in value):
        return None
    return value


def judged_code_index_state(index_commit: Any, head_commit: Any,
                            coverage: Any) -> Optional[str]:
    """fresh only when index commit == HEAD exactly and coverage complete."""
    idx = _exact_commit(index_commit)
    head = _exact_commit(head_commit)
    if idx is None or head is None:
        return None
    if coverage not in ("complete", "partial"):
        return None
    if idx != head:
        return "stale"
    if coverage != "complete":
        return "partial"
    return "fresh"


def code_index_may_answer(index_commit: Any, head_commit: Any,
                          coverage: Any) -> bool:
    return judged_code_index_state(index_commit, head_commit,
                                   coverage) == "fresh"


# --- GitNexus audit 20261229: impact-query judgement ---
# GitNexus (PolyForm Noncommercial 1.0.0, restricted;
# learn design only, no code taken, commercial use needs
# a licence from Akon Labs) indexes symbols/calls/flows
# into a knowledge graph and answers impact (upstream /
# downstream blast radius), detect_changes and rename
# preview/apply over MCP. Jarvis sole authority here: an
# impact answer claims current blast radius only from a
# fresh index, direction is named, depth is bounded
# 1..10; a stale or partial index refuses rather than
# dressing old edges as current. Garbage reads None and
# never runs.
IMPACT_DIRECTIONS = ("upstream", "downstream", "both")
IMPACT_DEPTH_MAX = 10


def judged_impact_query(direction: Any, depth: Any,
                        index_state: Any) -> Optional[str]:
    if direction not in IMPACT_DIRECTIONS:
        return None
    if isinstance(depth, bool) or not isinstance(depth, int):
        return None
    if index_state not in ("fresh", "stale", "partial"):
        return None
    if not 1 <= depth <= IMPACT_DEPTH_MAX:
        return "refuse_unbounded_depth"
    if index_state != "fresh":
        return "refuse_stale_index"
    return "run_impact_query"


def impact_query_may_run(direction: Any, depth: Any,
                         index_state: Any) -> bool:
    return judged_impact_query(
        direction, depth, index_state) == "run_impact_query"


# --- Understand Anything audit 20261229: graph build admission ---
# Understand Anything (MIT) turns a codebase into an interactive
# knowledge graph: deterministic tree-sitter extraction plus an
# LLM semantic layer, graph JSON committed for the team, cloud
# publish as a paid extra. Its first run sends the whole
# codebase to the LLM and can burn significant tokens. Jarvis
# sole authority here, stricter: named Space, owner-approved
# scope with secrets excluded, LLM egress approved with a
# bounded spend cap, deterministic extraction required, LLM
# summaries labelled as such, nodes bounded, publishing the
# graph needs owner approval. Garbage reads None, never builds.
CODEBASE_GRAPH_NODE_MAX = 100000
CODEBASE_GRAPH_SPEND_MAX_USD = 100


def judged_codebase_graph_build(space: Any, scope_approved: Any,
                                secrets_excluded: Any,
                                llm_egress_approved: Any,
                                spend_cap_usd: Any,
                                deterministic_extraction: Any,
                                summaries_labelled: Any,
                                node_count: Any,
                                publish_approved: Any,
                                publishing: Any) -> Optional[str]:
    if type(space) is not str or not space:
        return None
    for flag in (scope_approved, secrets_excluded,
                 llm_egress_approved, deterministic_extraction,
                 summaries_labelled, publish_approved, publishing):
        if type(flag) is not bool:
            return None
    if isinstance(spend_cap_usd, bool) or not isinstance(
            spend_cap_usd, (int, float)):
        return None
    if isinstance(node_count, bool) or not isinstance(
            node_count, int):
        return None
    if space == "*":
        return "refuse_wildcard_space"
    if not scope_approved:
        return "refuse_scope_not_approved"
    if not secrets_excluded:
        return "refuse_secrets_in_scope"
    if not llm_egress_approved:
        return "refuse_llm_egress"
    if not 0 < spend_cap_usd <= CODEBASE_GRAPH_SPEND_MAX_USD:
        return "refuse_spend_unbounded"
    if not deterministic_extraction:
        return "refuse_no_deterministic_extraction"
    if not summaries_labelled:
        return "refuse_unlabelled_summaries"
    if not 1 <= node_count <= CODEBASE_GRAPH_NODE_MAX:
        return "refuse_node_unbounded"
    if publishing and not publish_approved:
        return "refuse_publish_not_approved"
    return "build_codebase_graph"


def codebase_graph_may_build(**kwargs: Any) -> bool:
    return judged_codebase_graph_build(
        **kwargs) == "build_codebase_graph"
