"""Decision shape sole authority (decision-check 20261227).

Residual decision-twin surfaces took tampered shapes straight
through: secret-named params rode into the IPC request, an evil
dict/str subclass hook crashed unwrap/envelope and echoed its
secret, container error name/message/reason reprs rode into the
raised error, transport/sidecar exceptions echoed raw text,
garbage envelopes touched the sidecar, a huge/evil kind text
crossed IPC, and verdict backfill accepted extra secret keys,
a container refusal reason (echoed verbatim) and ``"false"``
booleans. Judgement only: the TS core stays the decision-twin
authority; envelope judgement delegates ``failure_value`` and
the verdict backfill only accepts the shape the TS core really
emits. Garbage fails closed, nothing echoes.
"""
from __future__ import annotations
from .enum_value import enum_raw_or_none

from enum import Enum
from types import MappingProxyType
from typing import Any, Optional
from src.common.policy_value import int_in_range_or_none
from src.common.policy_value import UNSAFE_TEXT_CATEGORIES as _UNSAFE_CATEGORIES
from src.common.policy_value import RAISE_VERDICT_KEYS

__all__ = [
    "decision_error_parts",
    "decision_kind_fact",
    "decision_verdict_or_none",
    "judged_decision_method",
    "judged_decision_params",
    "judged_decision_space",
    "intel_decision_error_parts",
    "intel_decision_verdict_or_none",
    "judged_intel_decision_params",
]

_KINDS = ("decision_style", "relationship", "boundary")
_ADD_REASONS = frozenset({
    "consent_required", "unknown_kind", "empty_text",
    "text_too_long"})
_REFUSAL_REASONS = frozenset({
    "invalid_fact", "unhashable_kind", "space_mismatch",
    "space_missing", "unknown_method"})
_MAX_ROWS = 1000
_MAX_KIND_TEXT = 64


def _unsafe_or_secret(text: str) -> bool:
    # decision-check-c: secret-shaped / bidi / surrogate text
    # rode as a Space identity and as a kind fact across IPC.
    import unicodedata
    from src.common.session_value import secret_shaped_text
    return any(unicodedata.category(c) in _UNSAFE_CATEGORIES
               for c in text) or secret_shaped_text(text)


def _params_clean(value: Any) -> bool:
    # Secret-shaped values under innocent keys rode IPC (only
    # secret-named keys were dropped). Legit decision facts are
    # booleans/numbers/enum text; any secret/unsafe string in
    # the cleaned params fails the whole params closed.
    # check-a47: a cyclic params dict burned the whole
    # 400k budget secret-scanning the same key (~0.9s)
    # before failing closed; a container already on the
    # current path is a cycle and refuses at once.  A
    # shared (DAG) subtree is discarded on exit, so it
    # still scans normally (failure _clean_params path
    # semantics).
    stack = [(value, False)]
    budget = 400000
    path: set = set()
    while stack:
        budget -= 1
        if budget < 0:
            return False
        item, exiting = stack.pop()
        if exiting:
            path.discard(id(item))
            continue
        if type(item) is str:
            if _unsafe_or_secret(item):
                return False
        elif type(item) is dict or type(item) is list:
            if id(item) in path:
                return False
            path.add(id(item))
            stack.append((item, True))
            if type(item) is dict:
                stack.extend((child, False)
                             for child in item.keys())
                stack.extend((child, False)
                             for child in item.values())
            else:
                stack.extend((child, False) for child in item)
    return True


def judged_decision_space(value: Any) -> Optional[str]:
    """Exact bounded single-token Space; None/blank unbound."""
    if value is None:
        return "global_legacy"
    if type(value) is not str or len(value) > 128 + 64:
        # Raw length first: a huge blank/padded space was
        # strip-scanned unbounded before the cap applied.
        return None
    if not value.strip():
        return "global_legacy"
    from src.common.failure_value import failure_space_or_none
    judged = failure_space_or_none(value)
    if judged is None or _unsafe_or_secret(judged):
        return None
    return judged


def judged_decision_method(value: Any, methods: Any) -> Optional[str]:
    if type(value) is not str:
        return None
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_decision_params(value: Any) -> Optional[dict]:
    """Plain mapping params, secret-named keys dropped; an evil
    dict subclass never runs its hooks."""
    from src.common.failure_value import failure_params_or_none
    if value is not None and type(value) not in (dict, MappingProxyType):
        return None
    if value is not None and not _params_clean(value):
        return None
    cleaned = failure_params_or_none(value)
    if cleaned is None or not _params_clean(cleaned):
        return None
    return cleaned


def decision_error_parts(error: Any) -> dict:
    """Judged error parts; a refusal reason only from the TS set."""
    from src.common.failure_value import failure_error_parts
    if type(error) not in (dict, MappingProxyType):
        return {"name": "Error",
                "message": "decision twin core refused",
                "reason": None, "params": {}}
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "decision twin core refused"
    if parts["name"] != "DecisionTwinCoreError" \
            or parts["reason"] not in _REFUSAL_REASONS:
        # Unknown name/reason text never echoes.
        parts["name"] = "Error"
        parts["reason"] = None
    # Message text never echoes either; reason carries the refusal.
    parts["message"] = "decision twin core refused"
    # Error params never ride either (secret values included).
    parts["params"] = {}
    return parts


def decision_kind_fact(value: Any) -> dict:
    """Kind enum fact: exact bounded text crosses, else typed."""
    if isinstance(value, Enum):
        value = enum_raw_or_none(value)
    if type(value) is str and len(value) <= _MAX_KIND_TEXT \
            and not _unsafe_or_secret(value):
        return {"kind": "text", "text": value}
    if type(value) in (list, dict):
        return {"kind": "unhashable"}
    return {"kind": "other"}


def _count(value: Any) -> Optional[int]:
    return int_in_range_or_none(value, 0, _MAX_ROWS)


def decision_verdict_or_none(
        value: Any, method: Any) -> Optional[dict]:
    """TS decision-twin verdict backfill: exact emitted shape."""
    if type(value) is not dict or type(method) is not str:
        return None
    if method == "add":
        if set(value) != {"ok", "reason"} \
                or type(value["ok"]) is not bool:
            return None
        if value["ok"]:
            return dict(value) if value["reason"] is None else None
        return dict(value) if type(value["reason"]) is str \
            and value["reason"] in _ADD_REASONS else None
    if method == "delete":
        if set(value) != {"deleted", "kept_indices", "clear_key"} \
                or type(value["deleted"]) is not bool \
                or type(value["clear_key"]) is not bool:
            return None
        indices = value["kept_indices"]
        if type(indices) is not list or len(indices) > _MAX_ROWS \
                or any(_count(i) is None for i in indices) \
                or indices != sorted(set(indices)) \
                or value["clear_key"] is not (
                    value["deleted"] and not indices):
            # TS emits kept in row order and clear_key only
            # when the last row went; a tampered verdict read
            # clear-with-kept / unsorted, and the shallow copy
            # aliased the caller's list back into the verdict.
            return None
        return {"deleted": value["deleted"],
                "kept_indices": list(indices),
                "clear_key": value["clear_key"]}
    if method == "clear":
        if set(value) != {"count", "clear_key"} \
                or _count(value["count"]) is None \
                or value["clear_key"] is not (value["count"] > 0):
            return None
        return dict(value)
    if method == "summary":
        if set(value) != {"total", "counts", "consent_required"} \
                or _count(value["total"]) is None \
                or value["consent_required"] is not True \
                or type(value["counts"]) is not dict \
                or set(value["counts"]) != set(_KINDS):
            return None
        counts = {k: _count(value["counts"][k]) for k in _KINDS}
        if any(v is None for v in counts.values()) \
                or sum(counts.values()) > value["total"]:
            return None
        return {"total": value["total"], "counts": counts,
                "consent_required": True}
    return None


# --- intel decision judgement (decision-check-b 20261227) ---
# The intel decision dual adapter took tampered shapes straight
# through: evil/container/huge envelope space repr-ified into an
# identity, secret params rode IPC, container error parts and
# transport/sidecar exception text echoed, garbage envelopes
# touched the sidecar, malformed sidecar outcome crashed, and
# verdict backfill was unjudged -- a tampered forecast verdict
# read executed=True / approval_required=False /
# sensitive_action=False for a payment, score/risk/opportunity
# indices -1 wrapped, auto_action/contacted read True. Judgement
# only: the TS core stays the intel decision authority; only the
# exact shapes it really emits pass, garbage fails closed.

_INTEL_REFUSAL_REASONS = frozenset({
    "invalid_facts", "unknown_phase", "space_mismatch",
    "space_missing", "unknown_method"})
_INTEL_REFUSE_ACTIONS = frozenset({
    "refuse_action", "refuse_confidence",
    "refuse_confidence_range", "refuse_direction",
    "refuse_evidence", "refuse_items_entry", "refuse_items_list",
    "refuse_missing_score", "refuse_option_id", "refuse_options",
    "refuse_relevance", "refuse_sample_count", "refuse_samples",
    "refuse_score", "refuse_scores", "refuse_scores_range",
    "refuse_signal_name", "refuse_space", "refuse_threshold",
    "refuse_value", "refuse_weight", "refuse_weights",
    "refuse_weights_positive"})
_INTEL_FORECAST_REASONS = frozenset({
    "insufficient_samples", "forecast_missing",
    "confidence_missing", "low_confidence", "basis_missing"})
_INTEL_RISK_NOTES = frozenset({
    "insufficient_samples", "rule_signal_only_no_model"})
_MAX_INTEL_ROWS = 100000
# Adapter probe sources (src/intelligence/decision.py); a
# tampered raise verdict carried arbitrary/secret source text.
_INTEL_RAISE_SOURCES = frozenset({
    "space_probe", "text_probe", "finite_probe",
    "nonneg_probe", "get_probe", "item_probe", "basis_probe",
    "sensitive_probe", "weights_probe", "seen_probe",
    "evidence_probe", "scores_probe", "direction_probe",
    "now_probe", "observed_probe", "key_probe", "age_probe",
    "card_probe"})


def intel_decision_error_parts(error: Any) -> dict:
    """Judged intel error parts; reason only from the TS set."""
    from src.common.failure_value import failure_error_parts
    if type(error) not in (dict, MappingProxyType):
        return {"name": "Error",
                "message": "intel decision core refused",
                "reason": None, "params": {}}
    parts = failure_error_parts(error)
    if parts["name"] != "IntelDecisionCoreError" \
            or parts["reason"] not in _INTEL_REFUSAL_REASONS:
        parts["name"] = "Error"
        parts["reason"] = None
    parts["message"] = "intel decision core refused"
    parts["params"] = {}
    return parts


def _num(value: Any) -> Optional[float]:
    import math
    if type(value) not in (int, float):
        return None
    if type(value) is int and value.bit_length() > 1024:
        # float(10**400) crashed verdict judgement outright.
        return None
    out = float(value)
    return out if math.isfinite(out) else None


def _num_list(value: Any) -> Optional[list]:
    if type(value) is not list or len(value) > _MAX_INTEL_ROWS:
        return None
    out = [_num(v) for v in value]
    return None if any(v is None for v in out) else out


def _bool_list(value: Any) -> Optional[list]:
    if type(value) is not list or len(value) > _MAX_INTEL_ROWS \
            or any(type(v) is not bool for v in value):
        return None
    return list(value)


def _permutation(value: Any, n: int) -> Optional[list]:
    if type(value) is not list or len(value) != n \
            or any(type(v) is not int for v in value) \
            or sorted(value) != list(range(n)):
        return None
    return list(value)


def _dropped(value: Any) -> Optional[int]:
    return int_in_range_or_none(value, 0, _MAX_INTEL_ROWS)


def intel_decision_verdict_or_none(value: Any) -> Optional[dict]:
    """TS intel-decision verdict backfill: exact emitted shape."""
    if type(value) is not dict:
        return None
    action = value.get("action")
    if type(action) is not str:
        return None
    if action in ("continue", "refuse_space") \
            or action in _INTEL_REFUSE_ACTIONS:
        return {"action": action} if set(value) == {"action"} \
            else None
    if action == "raise":
        source = value.get("source")
        if set(value) != RAISE_VERDICT_KEYS \
                or type(source) is not str \
                or source not in _INTEL_RAISE_SOURCES:
            return None
        return {"action": "raise", "source": source}
    if action == "forecast":
        if set(value) != {"action", "decision_ready", "reasons",
                          "confidence", "approval_required",
                          "sensitive_action", "executed"}:
            return None
        reasons = value["reasons"]
        confidence = value["confidence"]
        if type(value["decision_ready"]) is not bool \
                or type(reasons) is not list \
                or len(reasons) > len(_INTEL_FORECAST_REASONS) \
                or any(type(r) is not str
                       or r not in _INTEL_FORECAST_REASONS
                       for r in reasons) \
                or len(set(reasons)) != len(reasons) \
                or value["decision_ready"] is not (not reasons) \
                or value["approval_required"] is not True \
                or value["executed"] is not False \
                or type(value["sensitive_action"]) is not bool:
            return None
        if confidence is not None:
            confidence = _num(confidence)
            if confidence is None or not 0.0 <= confidence <= 1.0:
                return None
        return {"action": "forecast",
                "decision_ready": value["decision_ready"],
                "reasons": list(reasons),
                "confidence": confidence,
                "approval_required": True,
                "sensitive_action": value["sensitive_action"],
                "executed": False}
    if action == "score":
        if set(value) != {"action", "weights_norm", "order",
                          "scores", "breakdowns",
                          "dropped_cross_space",
                          "recommendation_index",
                          "decided_by_hughes"}:
            return None
        weights = _num_list(value["weights_norm"])
        scores = _num_list(value["scores"])
        dropped = _dropped(value["dropped_cross_space"])
        if weights is None or not weights or scores is None \
                or dropped is None \
                or any(w < 0 for w in weights) \
                or not 0.999 <= sum(weights) <= 1.001 \
                or any(not -0.001 <= s <= 10.001 for s in scores) \
                or value["decided_by_hughes"] is not False:
            return None
        order = _permutation(value["order"], len(scores))
        breakdowns_raw = value["breakdowns"]
        if order is None or type(breakdowns_raw) is not list \
                or len(breakdowns_raw) != len(scores):
            return None
        breakdowns = [_num_list(r) for r in breakdowns_raw]
        if any(b is None or len(b) != len(weights)
               for b in breakdowns):
            return None
        # Verdict must reconcile: each breakdown sums to its
        # score (6dp rounding tolerance) and order ranks by
        # score descending; a tampered verdict otherwise
        # fabricated the recommendation.
        tol = 1e-6 * (len(weights) + 1) + 1e-9
        if any(abs(sum(breakdowns[i]) - scores[i]) > tol
               for i in range(len(scores))) \
                or any(scores[order[i]] < scores[order[i + 1]]
                       for i in range(len(order) - 1)):
            return None
        recommendation = value["recommendation_index"]
        if recommendation is not (order[0] if order else None):
            return None
        return {"action": "score", "weights_norm": weights,
                "order": order, "scores": scores,
                "breakdowns": breakdowns,
                "dropped_cross_space": dropped,
                "recommendation_index": recommendation,
                "decided_by_hughes": False}
    if action == "risk":
        if set(value) != {"action", "breached", "levels",
                          "probability", "probability_notes",
                          "alert_indices", "dropped_cross_space",
                          "auto_action_taken",
                          "approval_required_for_action"}:
            return None
        breached = _bool_list(value["breached"])
        dropped = _dropped(value["dropped_cross_space"])
        levels, notes = value["levels"], value["probability_notes"]
        if breached is None or dropped is None \
                or value["probability"] is not None \
                or value["auto_action_taken"] is not False \
                or value["approval_required_for_action"] is not True \
                or type(levels) is not list \
                or type(notes) is not list \
                or len(levels) != len(breached) \
                or len(notes) != len(breached) \
                or any(levels[i] != ("alert" if breached[i]
                                     else "ok")
                       for i in range(len(breached))) \
                or any(type(n) is not str
                       or n not in _INTEL_RISK_NOTES
                       for n in notes) \
                or value["alert_indices"] != [
                    i for i, b in enumerate(breached) if b]:
            return None
        return {"action": "risk", "breached": breached,
                "levels": list(levels), "probability": None,
                "probability_notes": list(notes),
                "alert_indices": list(value["alert_indices"]),
                "dropped_cross_space": dropped,
                "auto_action_taken": False,
                "approval_required_for_action": True}
    if action == "opportunity":
        if set(value) != {"action", "order", "age_days_rounded",
                          "stale", "rejected",
                          "dropped_cross_space",
                          "contacted_anyone"}:
            return None
        ages = _num_list(value["age_days_rounded"])
        stale = _bool_list(value["stale"])
        rejected = _dropped(value["rejected"])
        dropped = _dropped(value["dropped_cross_space"])
        if ages is None or stale is None or rejected is None \
                or dropped is None \
                or len(stale) != len(ages) \
                or value["contacted_anyone"] is not False:
            return None
        order = _permutation(value["order"], len(ages))
        if order is None:
            return None
        # stale is raw age > 30; rounded age only proves it
        # away from the 30.0 boundary (future ages are legal).
        if any((ages[i] > 30.0 and not stale[i])
               or (ages[i] < 30.0 and stale[i])
               for i in range(len(ages))):
            return None
        return {"action": "opportunity", "order": order,
                "age_days_rounded": ages, "stale": stale,
                "rejected": rejected,
                "dropped_cross_space": dropped,
                "contacted_anyone": False}
    return None


def judged_intel_decision_params(value: Any) -> Optional[dict]:
    """Plain mapping params, secret keys dropped; wider item
    bound than the twin facts (score matrix/codepoints)."""
    from src.common.failure_value import failure_params_or_none
    if value is not None and type(value) not in (dict,
                                                 MappingProxyType):
        return None
    if value is not None and not _params_clean(value):
        return None
    cleaned = failure_params_or_none(
        value, max_items=_MAX_INTEL_ROWS)
    if cleaned is None or not _params_clean(cleaned):
        return None
    return cleaned
