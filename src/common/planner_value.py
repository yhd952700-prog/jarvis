"""Planner shape judgement sole authority (planner-check 20261226).

Gateway plan steps and the planner-contract adapter read caller /
model shapes.  The worst readings were repr rides (a list step
title str()-ified into ``"['evil']"`` and stored), false-flag
rides (``reversible="false"`` read True), a bare capability
string split into single characters, and a falsy-but-present
required input (``path=0``) read as missing.  This module only
judges shapes, fail-closed, delegating text judgement to
``validator_value``: containers are never str()-ified, a bare
string is one entry, and garbage is refused.  Plan semantics
(roles, risk tiers, step codes) stay with the TS core.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from .validator_value import optional_text_or_none, required_text_or_none

MAX_TITLE = 200
MAX_WHAT = 2000
MAX_LABEL = 200
MAX_NOTE = 1000
MAX_TARGETS = 64
MAX_TARGET = 500
MAX_CAPABILITIES = 512

# ── planner-check-e 20261228 residual faces ──────────────────
# Spaced-token / wrapped / namespace second identities rode
# planner labels, bot refs and roster rows beside the bare
# identity; shadow spellings posed second capabilities,
# requirements and inputs; labelled text rode bodies; stored
# views carried sensitive/shadow/labelled unknown keys and
# wrapped status read phantom.  Judgement delegates to the
# mascot (spaced identity / labelled / synonym namespace),
# compliance (namespace rest), retention (shadow word) and
# report (params cleaning) authorities; no second copy.

_RESERVED_SHADOW = frozenset(
    ("null", "none", "undefined", "nil", "void"))


def _wrapped_text(text: str) -> bool:
    import unicodedata

    return len(text) >= 2 and unicodedata.category(
        text[0]) == "Ps" and unicodedata.category(text[-1]) == "Pe"


def _label_refused(text: str, *, keep_sentinel: bool = False) -> bool:
    if keep_sentinel and text == "global_legacy":
        return False
    from .compliance_value import _namespace_rest
    from .mascot_value import (
        _labelled_bad_text, _space_token_identity_refused,
        _synonym_namespace_refused)
    from .retention_value import shadow_word

    if _wrapped_text(text) or _space_token_identity_refused(text) \
            or _labelled_bad_text(text) \
            or _namespace_rest(text) is not None \
            or _synonym_namespace_refused(text):
        return True
    folded = shadow_word(text)
    return folded in _RESERVED_SHADOW \
        and text.casefold() != folded


def _judged_label_text(
        value: Any, cap: int = MAX_LABEL, *,
        keep_sentinel: bool = False) -> Optional[str]:
    # Exact global_legacy sentinel keeps (space parity); the
    # generic label judge refuses it and broke sidecar ops.
    if keep_sentinel and type(value) is str \
            and value == "global_legacy":
        return "global_legacy"
    text = required_text_or_none(value, cap)
    if text is None or _label_refused(
            text, keep_sentinel=keep_sentinel):
        return None
    return text


def _body_refused(text: str) -> bool:
    from .mascot_value import _labelled_bad_text

    return bool(text) and _labelled_bad_text(text)


def _vocab_or_empty(value: Any, vocab: Any) -> str:
    """Exact or shadow-spelling vocabulary word, else "".

    Wrapped/leet status (``【completed】`` / ``appr0ved``)
    read phantom beside the true word; shadow judgement
    delegates to retention.
    """
    if type(value) is not str:
        return ""
    if value in vocab:
        return value
    from .retention_value import shadow_word

    folded = shadow_word(value)
    matches = [word for word in vocab
               if shadow_word(word) == folded]
    return matches[0] if len(matches) == 1 else ""


def step_text_or_none(value: Any, cap: int) -> Optional[str]:
    """Required step text; containers/numbers never repr."""
    text = required_text_or_none(value, cap)
    if text is None or _body_refused(text):
        return None
    return text


def optional_step_text_or_none(
        value: Any, cap: int = MAX_NOTE) -> Optional[str]:
    """Optional step text: None/blank read "", garbage reads None."""
    text = optional_text_or_none(value, cap)
    if text is None or _body_refused(text):
        return None
    return text


def flag_or_none(value: Any) -> Optional[bool]:
    """True bool or 0/1 only; "false" never opens the gate."""
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and value in (0, 1):
        return bool(value)
    return None


def targets_or_none(value: Any) -> Optional[List[str]]:
    """Bounded list of bounded target labels; bare str refused
    here (the TS core owns the bad_targets code for non-lists)."""
    if type(value) is not list or len(value) > MAX_TARGETS:
        return None
    out = []
    for item in value:
        text = required_text_or_none(item, MAX_TARGET)
        if text is None or _target_refused(text):
            return None
        out.append(text)
    return out


def _target_refused(text: str) -> bool:
    # Wrapped / spaced-token / glued-labelled path segments
    # (docs/【alice】.txt, team nu11.txt,
    # magiclink<value>.txt) rode as plan targets beside the
    # bare path; docs/guide.txt / password-manager.txt keep.
    from .mascot_value import (
        _labelled_bad_text, _space_token_identity_refused)

    for component in text.replace("\\", "/").split("/"):
        stem = component.rsplit(".", 1)[0] \
            if "." in component else component
        if component and (
                _wrapped_text(component)
                or _wrapped_text(stem)
                or _space_token_identity_refused(component)
                or _space_token_identity_refused(stem)
                or _labelled_bad_text(component)
                or _labelled_bad_text(stem)):
            return True
    return False


def labels_or_none(value: Any) -> Optional[List[str]]:
    """Capability / requirement labels: a bare string is ONE
    entry, never split into characters; garbage reads None."""
    if isinstance(value, str):
        items = [value]
    elif type(value) in (list, tuple, set, frozenset):
        items = list(value)
    else:
        return None
    if len(items) > MAX_CAPABILITIES:
        return None
    from .retention_value import shadow_word

    out = []
    seen = set()
    for item in items:
        text = _judged_label_text(item)
        if text is None:
            # A shadow spelling of an already-listed label is
            # the same capability, not a second one; first
            # spelling wins.  Other garbage refuses whole.
            raw = required_text_or_none(item, MAX_LABEL)
            if raw is not None and shadow_word(raw) in seen:
                continue
            return None
        folded = shadow_word(text)
        if folded not in seen:
            seen.add(folded)
            out.append(text)
    return out


def requirements_or_none(
        value: Any) -> Optional[Dict[str, List[str]]]:
    """Input-requirement table: judged keys and label lists."""
    if not isinstance(value, dict):
        return None
    from .retention_value import shadow_word

    out: Dict[str, List[str]] = {}
    seen = set()
    for key, req in value.items():
        name = _judged_label_text(key)
        labels = labels_or_none(req)
        if name is None or labels is None:
            return None
        folded = shadow_word(name)
        if folded in seen:
            return None
        seen.add(folded)
        out[name] = labels
    return out


def present_keys_or_none(inputs: Any) -> Optional[List[str]]:
    """Supplied input keys.  Falsy-but-present values (0, False)
    count as supplied; None/blank/empty containers do not.
    Non-dict inputs read None (refused, never crash)."""
    if inputs is None:
        return []
    if type(inputs) is not dict:
        return None
    from .retention_value import shadow_word

    out = []
    seen = set()
    for key, val in inputs.items():
        name = _judged_label_text(key)
        if name is None:
            return None
        folded = shadow_word(name)
        if folded in seen:
            return None
        seen.add(folded)
        if val is None or (type(val) is str and val == "") \
                or (type(val) is list and val == []) \
                or (type(val) is dict and val == {}):
            continue
        out.append(name)
    return sorted(out)


# ── plan-check 20261227 residual faces ───────────────────────
# Gateway plan request text, dispatch stamp, blocked emit and
# stored-row read faces.  Delegates to step_value (store shape)
# and log_value (bounded JSON); semantics stay with callers.

MAX_GOAL = 2000
MAX_COMMENT = 1000
MAX_STEP_NOTE = 2000
PLAN_VERSION_MAX = 1000000


def plan_title_text_or_none(value: Any) -> Optional[str]:
    """Required single-line plan title (newline never rides).

    Display text, not an identity label: the label authority
    NFKC-folds fullwidth punctuation (``计划（改过）`` stored
    as ``计划(改过)``), rewriting the user's title.  Judge via
    the NFC body face instead (control/secret still refused);
    fullwidth spelling in a title is typography, not a second
    identity beside an ASCII one.
    """
    text = optional_text_or_none(value, MAX_TITLE)
    if not text or _body_refused(text):
        return None
    return text


def plan_body_text_or_none(
        value: Any, cap: int = MAX_GOAL) -> Optional[str]:
    """Required multiline body (goal); blank/garbage read None."""
    text = optional_text_or_none(value, cap, multiline=True)
    if not text or _body_refused(text):
        return None
    return text


def plan_optional_body_or_none(
        value: Any, cap: int = MAX_COMMENT) -> Optional[str]:
    """Optional multiline body (comment/reason/note)."""
    text = optional_text_or_none(value, cap, multiline=True)
    if text is None or _body_refused(text):
        return None
    return text


def bot_ref_or_none(value: Any) -> Optional[str]:
    """Dispatch bot reference: blank reads "", garbage None.

    Containers/huge/newline refs are refused, never echoed.
    """
    if value is None:
        return ""
    if isinstance(value, str) and not value.strip():
        return ""
    return _judged_label_text(value, keep_sentinel=True)


def plan_version_or_default(value: Any) -> int:
    """Stored plan version; tampered garbage reads 1, never crash."""
    from .step_value import step_int_or_none

    version = step_int_or_none(value, 1, PLAN_VERSION_MAX)
    return version if version is not None else 1


def _judged_label(value: Any, cap: int = MAX_LABEL) -> str:
    return _judged_label_text(
        value, cap, keep_sentinel=True) or ""


def plan_row_view(plan: Any) -> Dict[str, Any]:
    """Clean one stored plan row for consumers; never rewrites.

    Tampered title/version/status/timestamps read safe shapes
    instead of riding verbatim or crashing amend/view.  Steps
    keep the step_value read cleaning; unknown keys ride only
    as bounded JSON with secret-named keys dropped.
    """
    from .log_value import judged_jsonable
    from .step_value import (
        PLAN_STATUSES, plan_steps_out, step_epoch_or_none)

    if not type(plan) is dict:
        return {}
    unknown: Dict[str, Any] = {}
    for key, value in plan.items():
        if isinstance(key, str):
            cleaned = judged_jsonable(value)
            if cleaned is not None or value is None:
                unknown[key] = cleaned
    # Sensitive/shadow/labelled unknown keys rode the row
    # view beside the judged fields; params cleaning
    # delegates to the report authority, first spelling wins.
    from .report_value import judged_report_params

    item: Dict[str, Any] = judged_report_params(unknown) or {}
    item["plan_id"] = _judged_label(plan.get("plan_id"))
    item["title"] = plan_title_text_or_none(plan.get("title")) or ""
    item["goal"] = plan_optional_body_or_none(
        plan.get("goal"), MAX_GOAL) or ""
    item["status"] = _vocab_or_empty(
        plan.get("status"), PLAN_STATUSES)
    item["version"] = plan_version_or_default(plan.get("version"))
    item["approval_id"] = _judged_label(plan.get("approval_id"))
    item["created_by"] = _judged_label(plan.get("created_by"), 500)
    item["owner_account_id"] = _judged_label(
        plan.get("owner_account_id"), 500)
    for key in ("created_at", "updated_at",
                "started_at", "finished_at"):
        if key in plan:
            item[key] = step_epoch_or_none(plan.get(key))
    item["steps"] = plan_steps_out(plan.get("steps"))
    return item


def approval_view_or_none(
        approval: Any, now: float) -> Optional[Dict[str, Any]]:
    """Clean linked-approval subview; garbage expires reads None
    remaining instead of crashing the plan view."""
    from .step_value import step_epoch_or_none

    if type(approval) is not dict:
        return None
    expires = step_epoch_or_none(approval.get("expires_at"))
    return {
        "approval_id": _judged_label(approval.get("approval_id")),
        "status": _vocab_or_empty(
            approval.get("status"),
            ("pending", "pending_approval", "approved",
             "rejected", "cancelled", "expired")),
        "decided_by": _judged_label(approval.get("decided_by"), 500),
        "comment": plan_optional_body_or_none(
            approval.get("comment"), MAX_COMMENT) or "",
        "remaining_seconds": (
            max(0, int(expires - now)) if expires is not None
            else None),
    }


def emit_facts_or_none(
        plan: Any, step: Any) -> Optional[Dict[str, Any]]:
    """Judged blocked/resolved emit facts, or None to not emit.

    Only a judged bot_id, plan_id and step number may emit;
    container note/title never repr into the event.
    """
    from .step_value import step_int_or_none

    if type(plan) is not dict or type(step) is not dict:
        return None
    bot_id = bot_ref_or_none(step.get("bot_id"))
    plan_id = _judged_label(plan.get("plan_id"))
    number = step_int_or_none(step.get("n"), 1, 50)
    if not bot_id or not plan_id or number is None:
        return None
    return {
        "bot_id": bot_id,
        "plan_id": plan_id,
        "n": number,
        "note": plan_optional_body_or_none(
            step.get("note"), MAX_STEP_NOTE) or "",
        "plan_title": plan_title_text_or_none(
            plan.get("title")) or "",
        "step_title": plan_title_text_or_none(
            step.get("title")) or "",
    }


def store_error_view(exc: Any) -> tuple[int, str, str]:
    """Judged (status, code, message) from a store error;
    garbage status/code/message never crash or ride."""
    from .step_value import step_int_or_none

    status = step_int_or_none(
        getattr(exc, "status_code", None), 400, 599) or 500
    code = _judged_label(getattr(exc, "code", None), 64) \
        or "approval_failed"
    message = plan_optional_body_or_none(
        getattr(exc, "message", None), MAX_COMMENT) \
        or "审批处理失败"
    return status, code, message


def _audit_timestamp(value: Any) -> Any:
    import math

    if isinstance(value, (int, float)) \
            and not isinstance(value, bool) \
            and math.isfinite(float(value)):
        return value
    return _judged_label(value, 64) or None


def audit_event_view_or_none(event: Any) -> Optional[Dict[str, Any]]:
    """Clean one audit-trail event; details bounded JSON with
    secret-named keys dropped, garbage rows read None."""
    from .log_value import judged_jsonable

    if not type(event) is dict:
        return None
    details = event.get("details")
    if not type(details) is dict:
        details = {}
    action = _judged_label(details.get("action"), 200)
    if action and not action.startswith("workflow.plan"):
        return None
    cleaned = judged_jsonable(details)
    if type(cleaned) is dict:
        from .report_value import judged_report_params

        cleaned = judged_report_params(cleaned) or {}
        # Labelled/secret detail values judge to None in
        # judged_jsonable; keeping the key as note: None
        # still rides the audit face beside dropped secret
        # keys (planner-check-e). Explicit None keeps.
        cleaned = {k: v for k, v in cleaned.items()
                   if v is not None or details.get(k) is None}
    outcome = _vocab_or_empty(
        event.get("outcome"),
        ("ok", "success", "succeeded", "failed", "failure",
         "error", "denied", "rejected", "approved")) \
        or _judged_label(event.get("outcome"), 64)
    return {
        "event_id": _judged_label(
            event.get("event_id") or event.get("id")),
        "timestamp": _audit_timestamp(event.get("timestamp")),
        "principal_id": _judged_label(event.get("principal_id"), 500),
        "outcome": outcome,
        "action": action,
        "details": cleaned if type(cleaned) is dict else {},
    }


# ── plan-check-b 20261227 LLM decomposer residual faces ──────
# Roster / capability-provider / space shapes feeding the model
# prompt and assignment.  Bare strings are ONE entry, containers
# never repr into the prompt, garbage rows drop whole (a garbage
# capability list must not read as a generalist).

MAX_ROSTER = 256


def roster_employee_or_none(item: Any) -> Optional[Dict[str, Any]]:
    """One judged roster employee, or None to drop the row."""
    if not type(item) is dict:
        return None
    name = _judged_label_text(item.get("name"))
    role = optional_text_or_none(item.get("role"), MAX_LABEL)
    if role is not None and _body_refused(role):
        role = None
    caps_raw = item.get("capabilities")
    agents_raw = item.get("agent_ids")
    caps = [] if caps_raw is None else labels_or_none(caps_raw)
    agents = [] if agents_raw is None else labels_or_none(agents_raw)
    if name is None or role is None or caps is None \
            or not agents:
        return None
    return {
        "name": name,
        "role": role[:60],
        "capabilities": caps,
        "agent_ids": agents,
    }


def capabilities_or_none(value: Any) -> Optional[List[str]]:
    """Capability-provider output: bare str one entry, garbage
    entries dropped, wholly garbage reads None."""
    if isinstance(value, str):
        items: List[Any] = [value]
    elif type(value) in (list, tuple, set, frozenset):
        items = list(value)
    else:
        return None
    # Cheap garbage does not eat the capability budget:
    # 600 garbage entries hid a true capability behind the
    # old whole-list cap.  Scan is bounded, distinct judged
    # capabilities are capped.
    from .retention_value import shadow_word

    out: List[str] = []
    seen = set()
    for item in items[:10000]:
        text = _judged_label_text(item)
        if text is None:
            continue
        folded = shadow_word(text)
        if folded in seen:
            continue
        seen.add(folded)
        out.append(text)
        if len(out) >= MAX_CAPABILITIES:
            break
    return out or None


def roster_list_or_empty(value: Any) -> List[Dict[str, Any]]:
    """Judged roster rows; garbage prefix hides nobody.

    The caller sliced ``raw[:MAX_ROSTER]`` first, so 300
    garbage rows hid a true employee.  Scan is bounded,
    judged rows are capped at MAX_ROSTER.
    """
    if type(value) not in (list, tuple):
        return []
    roster: List[Dict[str, Any]] = []
    for item in value[:10000]:
        employee = roster_employee_or_none(item)
        if employee is not None:
            roster.append(employee)
            if len(roster) >= MAX_ROSTER:
                break
    return roster


def space_ref_or_invalid(value: Any) -> str:
    """Judged space ref; garbage reads an invalid sentinel the
    structured-output validator refuses (fail-closed), never a
    repr and never blank-means-unchecked."""
    judged = bot_ref_or_none(value)
    return judged if judged is not None else "\n"


# ── planner-check-c 20261227 dual contract residual faces ───
# Planner-contract + plan-steps envelope/build/unwrap/
# transport/sidecar echoed container reprs (secrets included),
# crashed on unhashable method / bare params / non-mapping
# response, error or sidecar outcome, and echoed transport /
# sidecar exception raw text. Judgement delegates to
# failure_value; no second copy.

def judged_planner_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_planner_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_planner_params(value: Any) -> Optional[Dict[str, Any]]:
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def planner_error_parts(error: Any, refused: str) -> Dict[str, Any]:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = refused
    return parts


# ── plan-check-c 20261227 structured-output residual faces ──
# Wrapper payload scope claims were ignored (cross-Space claim
# accepted), evil dict/list subclasses crashed with raw echo,
# secret-named task inputs rode downstream, TaskPlan was
# unbounded, agent prompt garbage rode to the provider.


MAX_PLAN_PROMPT = 20000


def plan_inputs_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Judged task inputs; secret-named keys refused whole.

    Secret-name/value judgement is the validator authority
    (validator-check-b deleted the weaker local regex copy
    that missed bare ``token``/``auth``/``api_key2``).
    """
    from .validator_value import inputs_or_none

    judged = inputs_or_none(value)
    if judged is None:
        return None
    # Leet shadow duplicate keys (author beside 4uthor, at
    # any depth) rode as two inputs; shadow judgement
    # delegates to retention.
    from .retention_value import shadow_word

    def _shadow_duplicate(node: Any, depth: int = 0) -> bool:
        if depth > 20:
            return True
        if type(node) is dict:
            seen = set()
            for key, item in node.items():
                folded = shadow_word(key) \
                    if type(key) is str else ""
                if folded and folded in seen:
                    return True
                seen.add(folded)
                if _shadow_duplicate(item, depth + 1):
                    return True
        elif type(node) is list:
            return any(_shadow_duplicate(item, depth + 1)
                       for item in node)
        return False

    return None if _shadow_duplicate(judged) else judged


def plan_payload_tasks_or_none(
        payload: Any, scope_fields: Any,
        expected: str) -> Optional[List[Any]]:
    """Plain list / wrapper dict only; wrapper scope judged.

    Evil subclasses refused without touching their hooks;
    a wrapper scope claim mismatching expected refuses whole,
    matching claim is ignored (never propagated).
    """
    if type(payload) is list:
        return payload
    if type(payload) is not dict:
        return None
    # Shadow wrapper/scope spellings (``Tasks`` beside ``tasks``,
    # ``spaceId``) posed a second row / cross-Space claim the
    # exact-key reading silently dropped (validator-check-b).
    from .catalog_value import shadow_known_key
    from .validator_value import PLAN_WRAPPER_KEYS
    if any(shadow_known_key(key, PLAN_WRAPPER_KEYS)
           for key in payload):
        return None
    for field in scope_fields:
        if field in payload:
            raw = payload[field]
            if raw is None:
                continue
            text = raw.strip() if type(raw) is str else None
            if text is None or (text and text != expected):
                return None
    for key in ("tasks", "subtasks", "plan", "steps"):
        if key in payload:
            tasks = payload[key]
            return tasks if type(tasks) is list else None
    return None


def plan_prompt_or_none(value: Any) -> Optional[str]:
    """Bounded multiline prompt text; garbage reads None."""
    text = optional_text_or_none(
        value, MAX_PLAN_PROMPT, multiline=True)
    if not text or _body_refused(text):
        return None
    return text


# structured-check (2026-12-27): garbage models classified
# external, agent usage/result garbage rode back verbatim.
MAX_MODEL_NAME = 200
MAX_USAGE_REQUESTS = 1000000


def plan_model_kind(value: Any) -> str:
    """none / mock:* / external / invalid; garbage never external."""
    if value is None:
        return "none"
    if type(value) is str:
        text = required_text_or_none(value, MAX_MODEL_NAME)
        if text is None or any(c.isspace() for c in text):
            return "invalid"
        return "external:caller-supplied"
    if isinstance(value, (bool, int, float, complex, bytes, bytearray,
                          list, tuple, dict, set, frozenset)):
        return "invalid"
    module = type(value).__module__ or ""
    name = type(value).__name__
    if module.startswith("pydantic_ai") and name == "FunctionModel":
        return "mock:function"
    if module.startswith("pydantic_ai") and name == "TestModel":
        return "mock:test"
    return "external:caller-supplied"


def plan_usage_requests_or_none(value: Any) -> Optional[int]:
    """True bounded request count only; bool/str/negative refuse."""
    if type(value) is not int or not 0 <= value <= MAX_USAGE_REQUESTS:
        return None
    return value
