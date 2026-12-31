"""Probation-gate shape judgement sole authority (probation-check-b
2026-12-26, docs/PROBATION-CHECK-B-20261226.md).

Shape only: bot/approver principals, approval id, action
kind/risk/summary bounds, record pending/history containers.
The three-state ladder, streak/promotion and allow/needs_approval/
deny judgement stay with the TS core (sidecar probation-gate);
who may decide stays with owner_value via ApprovalWorkflow, and
the decision reason with reason_value.

Before this, ``ProbationGate.decide(..., approved="false")`` was
bool()-read as an approval and counted toward promotion; a list
approval_id crashed decide/execute/check_dispatch with TypeError;
a list pending/history container crashed authorize *after* the
approval had already been submitted to the workflow (orphan
approval, retry submits another) and crashed decide after the
workflow decision had landed; a list bot_key/summary was
str()-ified into the approval subject/requester/action, and
summary/by/reason text was unbounded into pending/history/audit.
"""
from __future__ import annotations
from src.common.policy_value import JOINER_CHARS, finite_number_or_none
from src.common.policy_value import UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES

import math as _math
import unicodedata as _unicodedata
from typing import Any, Dict, List, Optional

from .approval_value import approval_id_or_none
from .draft_value import draft_body_or_none, draft_label_or_none
from .principal_names import (
    principal_or_none, shadow_fold_text, strip_shadow_glyphs)
from .reason_value import decision_reason_or_none
from src.common.policy_value import exact_int_between as _exact_int  # noqa: F401

#: Action kind/risk are enum-like tokens judged by the TS core;
#: shape cap only, vocabulary stays with the core.
MAX_KIND_CHARS = 128
#: Same cap as the approval action summary (approval_value).
MAX_SUMMARY_CHARS = 5000
#: Read-side bounds (probation-check-e): stock pending/history
#: beyond these never scan or ride whole into a view/record.
MAX_PENDING_ENTRIES = 1000
MAX_HISTORY_ENTRIES = 100
MAX_COUNTER = 10 ** 12
#: A streak at/above the required 5 promotes and resets in the
#: same decide, so a stored streak above 4 is tampered stock.
MAX_STREAK = 4
MAX_TIMESTAMP = 4102444800  # 2100-01-01 UTC

_STATES_E = ("probation", "supervised", "promoted")
_HIGH_KINDS_E = frozenset({
    "send", "send_external", "external_send", "publish", "delete",
    "delete_file", "payment", "pay", "host_command",
    "computer_control", "credential",
})
_RISK_LEVELS_E = frozenset(
    {"low", "normal", "medium", "high", "critical"})
_KNOWN_ORIGINS = frozenset({
    "created", "legacy", "workbench", "trial", "system_seed",
    "bundle_legacy_restore", "trial_promotion", "manual",
})
_KNOWN_EVENTS = frozenset({
    "entered_probation", "approval_requested", "approval_decided",
    "level_promoted", "manual_state_change",
    "action_denied_high_risk",
})
_RECORD_KEYS = frozenset({
    "state", "origin", "approved_streak", "total_approved",
    "total_rejected", "pending", "history", "created_at",
    "updated_at",
})


def _secret_text(text: str) -> bool:
    """Exact, split and shadow-spelled secret (grant/redaction
    authorities; no local secret table)."""
    from .grant_value import _split_secret
    from .redaction import contains_secret

    if contains_secret(text) or _split_secret(text):
        return True
    folded = shadow_fold_text(text)
    return folded != text and (
        contains_secret(folded) or _split_secret(folded))


def _unsafe_text(text: str) -> bool:
    for ch in text:
        if ch in JOINER_CHARS:
            continue
        category = _unicodedata.category(ch)
        if category in UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES:
            return True
        if 0xFDD0 <= ord(ch) <= 0xFDEF or (ord(ch) & 0xFFFE) == 0xFFFE:
            return True
    return False


def _fold_token(text: str) -> str:
    """Judgement spelling of an enum token: shadow fold (principal
    authority), PUA stripped, separators read as underscores."""
    folded = shadow_fold_text(strip_shadow_glyphs(text)).strip()
    out = []
    for ch in folded:
        if ch in "-./ \t":
            if out and out[-1] != "_":
                out.append("_")
        else:
            out.append(ch)
    return "".join(out).strip("_")


def bot_key_or_none(value: Any) -> Optional[str]:
    """Bot key as a principal (it becomes the approval requester)."""
    return principal_or_none(value)


def approver_or_none(value: Any) -> Optional[str]:
    """Decider/manual-change actor as a principal, or None."""
    return principal_or_none(value)


def slip_id_or_none(value: Any) -> Optional[str]:
    """Approval slip id token, or None (bad ids read as missing)."""
    return approval_id_or_none(value)


def reason_or_none(value: Any) -> Optional[str]:
    """Decision/manual reason: reason_value bounds plus exact type,
    secret/bidi/control refusal (probation-check-e: a secret or
    bidi reason rode history/audit verbatim)."""
    if type(value) is not str:
        return None
    text = decision_reason_or_none(value)
    if text is None or _unsafe_text(text) or _secret_text(text):
        return None
    return text


def state_or_none(value: Any) -> Optional[str]:
    """Canonical probation state; a shadow/case/padded spelling is
    that state, never a second one reading promoted (check-e)."""
    if type(value) is not str or len(value) > 64:
        return None
    folded = _fold_token(value)
    return folded if folded in _STATES_E else None


def origin_or_none(value: Any) -> Optional[str]:
    """Judged record origin label, or None (secret/garbage)."""
    if type(value) is not str:
        return None
    text = draft_label_or_none(value)
    if not text or len(text) > 256 or _unsafe_text(text) \
            or _secret_text(text):
        return None
    folded = _fold_token(text)
    return folded if folded in _KNOWN_ORIGINS else text


def timestamp_or_none(value: Any) -> Optional[float]:
    """Judged epoch timestamp, or None (garbage/negative/far
    future stock never rides a record)."""
    number = finite_number_or_none(value)
    if number is None or not 0 <= number <= MAX_TIMESTAMP:
        return None
    return value


def counter_or_zero(value: Any, cap: int = MAX_COUNTER) -> int:
    """Judged non-negative counter; tampered stock reads 0.
    Canonical decimal-string / integer-float stock shapes the TS
    core already parsed keep reading (dual-gate contract)."""
    if type(cap) is not int:
        return 0
    if type(value) is int:
        return value if 0 <= value <= cap else 0
    if type(value) is float and _math.isfinite(value):
        return int(value) if 0 <= value <= cap else 0
    if type(value) is str and len(value) <= 32:
        folded = shadow_fold_text(value).strip()
        if folded.isascii() and folded.isdigit():
            number = int(folded)
            return number if number <= cap else 0
    return 0


def counter_fact(value: Any, cap: int = MAX_COUNTER) -> Any:
    """Counter fact for the TS core: judged counter, or a neutral
    garbage marker preserving the core's counter refusal (exact
    ValueError/TypeError contract) without secret crossing IPC."""
    if value is None or value is False:
        return 0
    if type(value) in (int, float, str):
        # Parseable shapes judge to the bounded counter; a garbage
        # string keeps the core refusal via a neutral marker.
        if type(value) is str and value.strip() \
                and counter_or_zero(value, cap) == 0 \
                and shadow_fold_text(value).strip() not in ("0", "+0"):
            # Negative/huge digit strings judge 0 above; only
            # non-digit garbage refuses in the core.
            folded = shadow_fold_text(value).strip().lstrip("+-")
            if not (folded.isascii() and folded.replace("_", "").isdigit()):
                return "x"
        return counter_or_zero(value, cap)
    return {}


def _action_fields(value: Dict[str, Any]) -> Dict[str, List[Any]]:
    """kind/risk/summary values by folded key spelling.

    A shadow/case key (``ｋｉｎｄ``) is the same field, never a
    dropped extra that downgrades classification (check-e).
    """
    fields: Dict[str, List[Any]] = {}
    for key, item in list(value.items())[:1000]:
        if type(key) is not str or len(key) > 64:
            continue
        folded = _fold_token(key).replace("_", "")
        if folded in ("kind", "risk", "summary"):
            fields.setdefault(folded, []).append(item)
    return fields


def _judged_token(field: str, raw: Any) -> Optional[str]:
    if type(raw) is not str:
        return None
    text = draft_label_or_none(raw)
    if not text or len(text) > MAX_KIND_CHARS or _unsafe_text(text) \
            or _secret_text(text):
        return None
    folded = _fold_token(text)
    if field == "kind" and folded in _HIGH_KINDS_E:
        return folded
    if field == "risk" and folded in _RISK_LEVELS_E:
        return folded
    return text


def action_risk_facts(value: Any) -> Dict[str, Optional[str]]:
    """Judged kind/risk facts for classification; conflicting
    shadow spellings judge by the highest-risk spelling present,
    never the downgrade."""
    facts: Dict[str, Optional[str]] = {"kind": None, "risk": None}
    if type(value) is not dict:
        return facts
    fields = _action_fields(value)
    for field in ("kind", "risk"):
        judged = [_judged_token(field, raw)
                  for raw in fields.get(field, [])
                  if raw is not None]
        judged = [item for item in judged if item is not None]
        if not judged:
            continue
        high = [item for item in judged
                if item in _HIGH_KINDS_E or item in ("high", "critical")]
        facts[field] = high[0] if high else judged[0]
    return facts


def action_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Clean action dict {kind?, risk?, summary?}, or None.

    None reads as the empty action (legacy callers); a non-dict
    action, or a present-but-garbage kind/risk/summary, refuses --
    never str()-ified into the approval text.  Extra keys are
    dropped, but shadow spellings of kind/risk/summary are the
    same field (check-e): conflicting spellings refuse, a shadow
    high-risk kind/risk canonicalizes so the TS core sees the
    high-risk action it is, and secret text refuses outright.
    """
    if value is None:
        return {}
    if type(value) is not dict or len(value) > 1000:
        return None
    fields = _action_fields(value)
    clean: Dict[str, Any] = {}
    for field in ("kind", "risk"):
        values = [raw for raw in fields.get(field, [])
                  if raw is not None]
        if not values:
            continue
        judged = [_judged_token(field, raw) for raw in values]
        if any(item is None for item in judged) \
                or len(set(judged)) > 1:
            return None
        clean[field] = judged[0]
    summaries = [raw for raw in fields.get("summary", [])
                 if raw is not None]
    if summaries:
        judged_summaries = []
        for raw in summaries:
            if type(raw) is not str:
                return None
            text = draft_body_or_none(raw)
            if not text or len(text) > MAX_SUMMARY_CHARS \
                    or _secret_text(text):
                return None
            judged_summaries.append(text)
        if len(set(judged_summaries)) > 1:
            return None
        clean["summary"] = judged_summaries[0]
    return clean


def record_containers_ok(record: Any) -> bool:
    """True iff record is a dict whose pending/history containers
    are usable (dict/list or absent).  Checked *before* any
    workflow submit/decide so garbage containers never orphan an
    approval or strand a landed decision."""
    if type(record) is not dict:
        return False
    pending = record.get("pending", {})
    history = record.get("history", [])
    return type(pending) is dict and type(history) is list


def pending_status_or_none(value: Any) -> Optional[str]:
    """Canonical pending-entry status; shadow spelling is that
    status, garbage reads None."""
    if type(value) is not str or len(value) > 64:
        return None
    folded = _fold_token(value)
    return folded if folded in ("pending", "approved", "rejected") else None


def clean_pending(pending: Any,
                  keep_id: Optional[str] = None) -> Dict[str, Any]:
    """Bounded judged pending map: canonical slip ids, known
    statuses, judged action/timestamps/actor; secret extras and
    garbage rows drop read-side (stock on disk is not rewritten
    here).  ``keep_id`` survives the cap so a consume never loses
    its own slip to tampered bulk ahead of it."""
    if type(pending) is not dict:
        return {}
    items = list(pending.items())[:MAX_PENDING_ENTRIES]
    if keep_id is not None and keep_id in pending \
            and all(key != keep_id for key, _ in items):
        items.append((keep_id, pending[keep_id]))
    out: Dict[str, Any] = {}
    for key, entry in items:
        slip = slip_id_or_none(key)
        if slip is None or slip in out or type(entry) is not dict:
            continue
        status = pending_status_or_none(entry.get("status"))
        if status is None:
            continue
        consumed_raw = entry.get("consumed")
        clean: Dict[str, Any] = {"status": status}
        if "action" in entry:
            clean["action"] = action_or_none(entry.get("action")) or {}
        if "consumed" in entry:
            clean["consumed"] = consumed_raw is True or (
                consumed_raw not in (False, None, 0, ""))
        for stamp in ("created_at", "decided_at", "consumed_at"):
            judged_stamp = timestamp_or_none(entry.get(stamp))
            if judged_stamp is not None:
                clean[stamp] = judged_stamp
        decided_by = approver_or_none(entry.get("decided_by"))
        if decided_by is not None:
            clean["decided_by"] = decided_by
        out[slip] = clean
    return out


def clean_history(history: Any) -> List[Dict[str, Any]]:
    """Last judged history events only: known keys, judged
    values, secret/garbage dropped, bounded at the history limit
    the TS core already enforces on append."""
    if type(history) is not list:
        return []
    out: List[Dict[str, Any]] = []
    for entry in history[-MAX_HISTORY_ENTRIES:]:
        if type(entry) is not dict:
            continue
        clean: Dict[str, Any] = {}
        event = entry.get("event")
        if type(event) is str:
            text = draft_label_or_none(event)
            folded_event = _fold_token(text) if text else ""
            if text and len(text) <= 128 and not _unsafe_text(text) \
                    and (folded_event in _KNOWN_EVENTS
                         or not _secret_text(text)):
                clean["event"] = folded_event
        stamp = timestamp_or_none(entry.get("at"))
        if stamp is not None:
            clean["at"] = stamp
        slip = slip_id_or_none(entry.get("approval_id"))
        if slip is not None:
            clean["approval_id"] = slip
        if "action" in entry:
            clean["action"] = action_or_none(entry.get("action")) or {}
        if type(entry.get("approved")) is bool:
            clean["approved"] = entry["approved"]
        for actor_key in ("approver", "by"):
            actor = entry.get(actor_key)
            judged_actor = approver_or_none(actor)
            if judged_actor is not None:
                clean[actor_key] = judged_actor
            elif actor == "streak":
                clean[actor_key] = "streak"
        reason = reason_or_none(entry.get("reason")) \
            if "reason" in entry else None
        if reason:
            clean["reason"] = reason
        for state_key in ("from", "to"):
            judged_state = state_or_none(entry.get(state_key))
            if judged_state is not None:
                clean[state_key] = judged_state
        origin = origin_or_none(entry.get("origin"))
        if origin is not None:
            clean["origin"] = origin
        if clean:
            out.append(clean)
    return out


def clean_record_in_place(record: Any) -> bool:
    """Judge a probation record in place at the gate: extra and
    shadow keys drop, state/origin/counters/timestamps judge,
    pending/history bound and clean.  False iff containers are
    unusable (caller fails closed before any workflow mutation).
    A garbage state is left for the TS legacy reading; a shadow
    spelling of a real state canonicalizes to that state."""
    if not record_containers_ok(record):
        return False
    for key in list(record.keys()):
        if key not in _RECORD_KEYS:
            del record[key]
    judged_state = state_or_none(record.get("state"))
    if judged_state is not None:
        record["state"] = judged_state
    record["origin"] = origin_or_none(record.get("origin")) or "created"
    record["approved_streak"] = counter_or_zero(
        record.get("approved_streak"), MAX_STREAK)
    record["total_approved"] = counter_or_zero(
        record.get("total_approved"))
    record["total_rejected"] = counter_or_zero(
        record.get("total_rejected"))
    record["pending"] = clean_pending(record.get("pending", {}))
    record["history"] = clean_history(record.get("history", []))
    for stamp in ("created_at", "updated_at"):
        if stamp in record:
            record[stamp] = timestamp_or_none(record.get(stamp))
    return True


# ─── Verdict backfill judgement (probation-check-c 2026-12-27) ───
# The TS core is the sole judgement authority; this only refuses
# verdict shapes the core never sends for the staged facts, so a
# tampered/buggy verdict can never allow, execute, promote or ride
# secret-shaped values into records.  Mirrored constants (levels,
# required streak, high-risk tokens, history limit) fail closed on
# drift: a true verdict that no longer matches is refused, never
# silently applied.  Exact types only; hooks never run.

_STATES = {"probation": 0, "supervised": 1, "promoted": 2}
_REQUIRED_STREAK = 5
_HISTORY_LIMIT = 100
_HIGH_RISK_KINDS = frozenset({
    "send", "send_external", "external_send", "publish", "delete",
    "delete_file", "payment", "pay", "host_command",
    "computer_control", "credential",
})
_HIGH_RISK_LEVELS = frozenset({"high", "critical"})
_MAX_COUNTER = 10 ** 12
_MAX_ORIGIN_CHARS = 256


def _exact_dict(value: Any) -> bool:
    return type(value) is dict


def _exact_text(value: Any, cap: int = _MAX_ORIGIN_CHARS) -> bool:
    return type(value) is str and 0 < len(value) <= cap and all(
        ord(ch) >= 0x20 and ord(ch) != 0x7F for ch in value)


def _truthy(value: Any) -> bool:
    """Python truthiness over exact JSON shapes (facts are judged
    exact before crossing; containers read as type markers)."""
    if value is None or value is False:
        return False
    if type(value) is bool:
        return value
    if type(value) in (int, float):
        return value != 0 and value == value
    if type(value) is str:
        return len(value) > 0
    if type(value) in (list, tuple, dict):
        return len(value) > 0
    return True


def _counter_or_none(value: Any) -> Optional[int]:
    """int(value or 0) over exact JSON shapes, or None if the core
    would refuse (counter_value/counter_type)."""
    if not _truthy(value):
        return 0
    if type(value) is bool:
        return 1
    if type(value) is int:
        return value
    if type(value) is float:
        return int(value) if _math.isfinite(value) else None
    if type(value) is str:
        try:
            return int(value)
        except ValueError:
            return None
    return None


def _fact_text(value: Any) -> str:
    """TS pyStr over exact JSON facts (marker dicts included)."""
    if type(value) is str:
        return value
    if value is None:
        return "None"
    if type(value) is bool:
        return "True" if value else "False"
    if type(value) in (int, float):
        return str(value)
    if type(value) is dict:
        inner = ", ".join(f"'{k}': '{v}'" if type(v) is str
                          else f"'{k}': {_fact_text(v)}"
                          for k, v in value.items())
        return "{" + inner + "}"
    return "None"


def _state_fact(value: Any, default: str = "promoted") -> str:
    return _fact_text(value) if _truthy(value) else default


def _risk_fact(params: Dict[str, Any]) -> str:
    if params.get("action_is_dict") is not True:
        return "normal"
    for key, vocab in (("risk", _HIGH_RISK_LEVELS),
                       ("kind", _HIGH_RISK_KINDS)):
        raw = params.get(key)
        token = raw.strip().lower() if type(raw) is str and raw else ""
        if token in vocab:
            return "high"
    return "normal"


def _history_drops_or_none(params: Dict[str, Any],
                           appends: int) -> Optional[list]:
    length = params.get("history_length")
    if not _exact_int(length, 0, 10 ** 9):
        return None
    drops, current = [], length
    for _ in range(appends):
        drop = max(0, current + 1 - _HISTORY_LIMIT)
        drops.append(drop)
        current = current + 1 - drop
    return drops


def _record_verdict_ok(verdict: Dict[str, Any],
                       params: Dict[str, Any]) -> bool:
    """normalize-shaped record fields vs the staged facts."""
    keys = {"state", "origin", "approved_streak", "total_approved",
            "total_rejected", "pending_keep", "history_keep", "legacy",
            "created_at", "updated_at"}
    if not keys.issubset(verdict):
        return False
    present = _truthy(params.get("present"))
    state = params.get("state")
    valid = present and type(state) is str and state in _STATES
    if not valid:
        return (
            verdict["state"] == "promoted"
            and verdict["origin"] == "legacy"
            and verdict["approved_streak"] == 0
            and verdict["total_approved"] == 0
            and verdict["total_rejected"] == 0
            and verdict["pending_keep"] is False
            and verdict["history_keep"] is False
            and verdict["legacy"] is True
            and verdict["created_at"] is None
            and verdict["updated_at"] is None
        )
    origin = params.get("origin")
    want_origin = _fact_text(origin) if _truthy(origin) else "created"
    counters = {name: _counter_or_none(params.get(name)) for name in
                ("approved_streak", "total_approved", "total_rejected")}
    if any(v is None for v in counters.values()):
        return False
    return (
        verdict["state"] == state
        and verdict["origin"] == want_origin
        and _exact_text(verdict["origin"])
        and all(verdict[name] == counters[name]
                and _exact_int(verdict[name], -_MAX_COUNTER, _MAX_COUNTER)
                for name in counters)
        and verdict["pending_keep"] is _truthy(params.get("pending_is_dict"))
        and verdict["history_keep"] is _truthy(params.get("history_is_list"))
        and verdict["legacy"] is False
        and verdict["created_at"] == params.get("created_at")
        and verdict["updated_at"] == params.get("updated_at")
    )


def _keys_exact(verdict: Dict[str, Any], keys: set) -> bool:
    return set(verdict) == keys


def probation_verdict_or_none(method: Any, params: Any,
                              verdict: Any) -> Optional[Dict[str, Any]]:
    """The verdict iff it is a shape the TS core sends for these
    facts; else None (caller fails closed, nothing applied)."""
    if type(method) is not str or not _exact_dict(params) \
            or not _exact_dict(verdict):
        return None
    ok = False
    if method == "required_streak":
        ok = _keys_exact(verdict, {"required_streak"}) and \
            verdict["required_streak"] == _REQUIRED_STREAK and \
            type(verdict["required_streak"]) is int
    elif method == "classify":
        ok = _keys_exact(verdict, {"risk"}) and \
            verdict["risk"] == _risk_fact(params)
    elif method in ("new_record", "legacy_record"):
        record = verdict.get("record")
        if _keys_exact(verdict, {"record"}) and _exact_dict(record) and \
                _keys_exact(record, {"state", "origin", "approved_streak",
                                     "total_approved", "total_rejected",
                                     "pending", "history", "created_at",
                                     "updated_at"}):
            if method == "legacy_record":
                ok = record == {
                    "state": "promoted", "origin": "legacy",
                    "approved_streak": 0, "total_approved": 0,
                    "total_rejected": 0, "pending": {}, "history": [],
                    "created_at": None, "updated_at": None}
            else:
                origin = params.get("origin")
                want_origin = _fact_text(origin) if _truthy(origin) \
                    else "created"
                now = params.get("now")
                ts_ok = (type(now) in (int, float)
                         and not isinstance(now, bool)
                         and _math.isfinite(now)
                         and record["created_at"] == now
                         and record["updated_at"] == now)
                ok = (
                    record["state"] == "probation"
                    and record["origin"] == want_origin
                    and _exact_text(record["origin"])
                    and record["approved_streak"] == 0
                    and record["total_approved"] == 0
                    and record["total_rejected"] == 0
                    and record["pending"] == {}
                    and record["history"] == [{
                        "event": "entered_probation",
                        "at": record["created_at"], "origin": want_origin}]
                    and ts_ok)
    elif method == "normalize":
        ok = _keys_exact(verdict, {"state", "origin", "approved_streak",
                                   "total_approved", "total_rejected",
                                   "pending_keep", "history_keep", "legacy",
                                   "created_at", "updated_at"}) and \
            _record_verdict_ok(verdict, params)
    elif method == "state_view":
        statuses = params.get("pending_statuses")
        open_pending = 0
        if verdict.get("pending_keep") is True and type(statuses) is list:
            open_pending = sum(1 for s in statuses if s == "pending"
                               and type(s) is str)
        ok = _keys_exact(verdict, {"state", "origin", "approved_streak",
                                   "total_approved", "total_rejected",
                                   "pending_keep", "history_keep", "legacy",
                                   "created_at", "updated_at", "level",
                                   "required_streak", "pending_approvals"}) \
            and _record_verdict_ok(verdict, params) \
            and verdict["level"] == _STATES.get(verdict["state"]) \
            and type(verdict["level"]) is int \
            and verdict["required_streak"] == _REQUIRED_STREAK \
            and verdict["pending_approvals"] == open_pending
    elif method == "authorize":
        state = _state_fact(params.get("state"))
        level = _STATES.get(state, 2)
        risk = _risk_fact(params)
        if level >= 2:
            want = {"decision": "allow", "reason": "promoted", "risk": risk}
            ok = verdict == want
        elif risk == "high" and level == 0:
            drops = _history_drops_or_none(params, 1)
            ok = drops is not None and verdict == {
                "decision": "deny",
                "reason": "high_risk_unavailable_on_probation",
                "risk": risk, "history_drop": drops[0]}
        elif risk == "high" or level == 0:
            drops = _history_drops_or_none(params, 1)
            ok = drops is not None and verdict == {
                "decision": "needs_approval",
                "reason": "probation_requires_approval" if level == 0
                else "high_risk_requires_approval",
                "risk": risk,
                "risk_level": "HIGH" if risk == "high" else "MEDIUM",
                "history_drop": drops[0]}
        else:
            ok = verdict == {"decision": "allow",
                             "reason": "supervised_normal_action",
                             "risk": risk}
    elif method == "decide":
        approved = _truthy(params.get("approved"))
        from_state = _state_fact(params.get("state"))
        streak = _counter_or_none(params.get("approved_streak"))
        tot_a = _counter_or_none(params.get("total_approved"))
        tot_r = _counter_or_none(params.get("total_rejected"))
        if streak is not None and tot_a is not None and tot_r is not None:
            if approved:
                want_streak, want_a = streak + 1, tot_a + 1
                promoted = None
                if from_state in ("probation", "supervised") and \
                        want_streak >= _REQUIRED_STREAK:
                    promoted = "supervised" if from_state == "probation" \
                        else "promoted"
                    want_streak = 0
                want = {"state": promoted or from_state,
                        "from_state": from_state,
                        "approved_streak": want_streak,
                        "total_approved": want_a,
                        "total_rejected": params.get("total_rejected"),
                        "promoted_to": promoted}
                appends = 2 if promoted else 1
            else:
                want = {"state": from_state, "from_state": from_state,
                        "approved_streak": 0,
                        "total_approved": params.get("total_approved"),
                        "total_rejected": tot_r + 1, "promoted_to": None}
                appends = 1
            drops = _history_drops_or_none(params, appends)
            ok = drops is not None and verdict == {
                **want, "history_drops": drops}
    elif method == "set_state":
        target = params.get("target")
        if type(target) is str and target in _STATES:
            old = _state_fact(params.get("state"))
            downgrade = _STATES[target] < _STATES.get(old, 2)
            drops = _history_drops_or_none(params, 1)
            ok = drops is not None and verdict == {
                "state": target, "old_state": old,
                "approved_streak": 0 if downgrade
                else params.get("approved_streak"),
                "streak_reset": downgrade,
                "audit_outcome": "allow" if target == "promoted" else "deny",
                "history_drop": drops[0]}
    elif method == "execute":
        if not _truthy(params.get("entry_is_dict")):
            want = {"allowed": False, "reason": "unknown_approval"}
        elif params.get("entry_status") != "approved" or \
                type(params.get("entry_status")) is not str:
            text = _fact_text(params.get("entry_status"))
            want = {"allowed": False, "reason": f"approval_{text}"}
        elif _truthy(params.get("entry_consumed")):
            want = {"allowed": False,
                    "reason": "approval_already_consumed"}
        elif params.get("workflow_status") != "approved":
            want = {"allowed": False, "reason": "approval_not_approved"}
        else:
            want = {"allowed": True, "reason": "approved"}
        ok = verdict == want and type(verdict.get("allowed")) is bool
    elif method == "dispatch":
        record_keys = {"state", "origin", "approved_streak",
                       "total_approved", "total_rejected", "pending_keep",
                       "history_keep", "legacy", "created_at", "updated_at"}
        if _record_verdict_ok(verdict, params):
            state = verdict["state"]
            extra = set(verdict) - record_keys
            if state == "promoted":
                ok = extra == {"allowed", "reason", "action"} and \
                    verdict["allowed"] is True and \
                    verdict["reason"] == "promoted" and \
                    verdict["action"] == "none"
            elif state == "supervised":
                ok = extra == {"allowed", "reason", "action"} and \
                    verdict["allowed"] is True and \
                    verdict["reason"] == "supervised_normal_action" and \
                    verdict["action"] == "none"
            elif _truthy(params.get("has_approval_id")):
                valid = _truthy(params.get("entry_is_dict")) and \
                    params.get("entry_status") == "approved" and \
                    not _truthy(params.get("entry_consumed")) and \
                    params.get("workflow_status") == "approved"
                ok = extra == {"allowed", "reason", "action"} and \
                    verdict["allowed"] is valid and \
                    verdict["reason"] == (
                        "approved_dispatch" if valid
                        else "approval_not_valid") and \
                    verdict["action"] == ("consume" if valid else "invalid")
            else:
                drops = _history_drops_or_none(params, 1)
                ok = drops is not None and \
                    extra == {"allowed", "reason", "action", "risk",
                              "risk_level", "history_drop"} and \
                    verdict["allowed"] is False and \
                    verdict["reason"] == "probation_requires_approval" and \
                    verdict["action"] == "submit" and \
                    verdict["risk"] == "normal" and \
                    verdict["risk_level"] == "MEDIUM" and \
                    verdict["history_drop"] == drops[0]
    return verdict if ok else None
