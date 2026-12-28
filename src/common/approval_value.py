"""Ai-gate approval judgement sole authority (approval-check-b2
2026-12-26, docs/APPROVAL-CHECK-B2-20261226.md).

Shape judgement for the ``ApprovalWorkflow`` (probation/trial gate)
surface only: subject/action text bounds, risk-level and status
vocabularies, approval id / space id tokens, stored epoch sanity.
Who may decide stays with owner_value, the decision reason with
reason_value, permission-centre cards with permission_value, and
text safety itself with draft_value -- this module only fixes the
approval caps and vocabularies so the write face, the stored-row
read face and the legacy migration judge identically.

Before this, submit accepted a list subject/action (sqlite bind
crash on the ledger, repr in memory), an empty or ``role:``
requester (anyone could then decide the orphan request), a garbage
risk level verbatim, a list space_id str()-ified into a fake Space,
and unbounded newline subjects riding into audit/push titles; a
list request id crashed every read/decide face with TypeError; a
stored ``inf`` created_at crashed workflow startup with
OverflowError; ``approval_space_visible`` split a bare-string
principals argument into characters and matched roles by substring.
"""
from __future__ import annotations

import math
import re
from typing import Any, Optional

from .draft_value import (
    clean_draft_body, clean_draft_label, draft_body_or_none,
    draft_label_or_none)

#: Subject becomes the approval title / push headline: one line.
MAX_SUBJECT_CHARS = 500
#: Action is the human-readable summary of what would run.
MAX_ACTION_CHARS = 5000
#: Same cap as the gateway space_id payload.
MAX_SPACE_ID_CHARS = 200
MAX_APPROVAL_ID_CHARS = 128

RISK_LEVELS = frozenset({"LOW", "MEDIUM", "HIGH", "CRITICAL"})
STATUSES = frozenset({"pending", "approved", "rejected"})

#: Stored epochs outside this band are corruption, not dates
#: (2000-01-01 .. 2100-01-01 UTC); bool is never an epoch.
_MIN_EPOCH = 946684800.0
_MAX_EPOCH = 4102444800.0

_ID_RE = re.compile(r"[^\s\x00-\x1f\x7f]{1,128}")


def subject_or_none(value: Any) -> Optional[str]:
    """Non-empty single-line subject within cap, or None."""
    text = draft_label_or_none(value)
    if not text or len(text) > MAX_SUBJECT_CHARS:
        return None
    return text


def action_or_none(value: Any) -> Optional[str]:
    """Non-empty action summary within cap, or None."""
    text = draft_body_or_none(value)
    if not text or len(text) > MAX_ACTION_CHARS:
        return None
    return text


def space_id_or_none(value: Any) -> Optional[str]:
    """Space id token, "" for unset/legacy, None when invalid.

    Callers distinguish unset (legacy visibility rules) from a
    garbage space claim (fail closed, never a repr Space).
    """
    if value is None:
        return ""
    text = draft_label_or_none(value)
    if text is None or len(text) > MAX_SPACE_ID_CHARS:
        return None
    if any(ch.isspace() for ch in text):
        return None
    return text


def approval_id_or_none(value: Any) -> Optional[str]:
    """Approval id token, or None (bad ids read as missing)."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    return text if _ID_RE.fullmatch(text) else None


def risk_level_or_none(value: Any) -> Optional[str]:
    """Canonical risk level, or None for unknown/garbage."""
    if not isinstance(value, str):
        return None
    level = value.strip().upper()
    return level if level in RISK_LEVELS else None


def stored_risk_level(value: Any) -> str:
    """Stored risk read: unknown reads HIGH, never LOW.

    A corrupted risk cell must not present a gate request as
    low-risk to the human deciding it.
    """
    return risk_level_or_none(value) or "HIGH"


def status_or_none(value: Any) -> Optional[str]:
    """Canonical approval status, or None for unknown/garbage."""
    if not isinstance(value, str):
        return None
    status = value.strip().lower()
    return status if status in STATUSES else None


def epoch_or_none(value: Any) -> Optional[float]:
    """Finite in-band epoch float, or None (bool/inf/huge refuse)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        epoch = float(value)
    except (OverflowError, ValueError):
        return None
    if not math.isfinite(epoch) or not _MIN_EPOCH <= epoch <= _MAX_EPOCH:
        return None
    return epoch


def clean_stored_subject(value: Any) -> str:
    """Stored subject read: one bounded clean line, "" if none."""
    return clean_draft_label(value, MAX_SUBJECT_CHARS)


def clean_stored_action(value: Any) -> str:
    """Stored action read: bounded clean body, "" if none."""
    return clean_draft_body(value, MAX_ACTION_CHARS)


#: Desktop approval-binding record caps (approval-check-c).
MAX_BINDING_KIND_CHARS = 64
MAX_FINGERPRINT_CHARS = 256
_BINDING_TEXT_FIELDS = (
    ("session_id", MAX_SPACE_ID_CHARS, True),
    ("space_id", MAX_SPACE_ID_CHARS, True),
    ("bot_key", MAX_SPACE_ID_CHARS, True),
    ("kind", MAX_BINDING_KIND_CHARS, False),
    ("fingerprint", MAX_FINGERPRINT_CHARS, False),
)


def binding_record_or_none(value: Any) -> Optional[dict]:
    """Canonical desktop approval-binding record, or None.

    Whitelist only: extra keys (token/approval_id/...) never ride
    into the binding file or back out of it. ``consumed`` must be
    a real bool -- ``"false"`` read truthy once marked a fresh
    binding already consumed. Identity fields are text tokens,
    never containers whose repr could match a repr-shaped claim.
    """
    if not isinstance(value, dict):
        return None
    out: dict = {}
    for name, cap, allow_empty in _BINDING_TEXT_FIELDS:
        raw = value.get(name, "")
        if not isinstance(raw, str):
            return None
        text = raw.strip()
        if len(text) > cap or any(ch.isspace() for ch in text):
            return None
        if not text and not allow_empty:
            return None
        out[name] = text
    created = value.get("created_at")
    if created is not None:
        created = epoch_or_none(created)
        if created is None:
            return None
        out["created_at"] = created
    expires = epoch_or_none(value.get("expires_at"))
    if expires is None:
        return None
    out["expires_at"] = expires
    consumed = value.get("consumed", False)
    if not isinstance(consumed, bool):
        return None
    out["consumed"] = consumed
    consumed_at = value.get("consumed_at")
    if consumed_at is not None:
        consumed_at = epoch_or_none(consumed_at)
        if consumed_at is None:
            return None
        out["consumed_at"] = consumed_at
    return out


#: Center/gate presentation caps (approval-check 2026-12-27).
MAX_IDENTITY_CHARS = 200
MAX_KIND_CHARS = 64
MAX_TARGET_CHARS = 500
MAX_TARGETS = 100
#: Garbage scope identity: never equals a legitimate empty scope,
#: so a tampered approval cannot fingerprint-match a standing rule.
INVALID_IDENTITY = "\x00invalid"


def text_or_empty(value: Any, cap: int = MAX_SUBJECT_CHARS) -> str:
    """Bounded clean single-line text, "" for containers/garbage."""
    return clean_draft_label(value, cap)


def body_or_empty(value: Any, cap: int = MAX_ACTION_CHARS) -> str:
    """Bounded clean body text, "" for containers/garbage."""
    return clean_draft_body(value, cap)


def identity_or_invalid(value: Any) -> str:
    """Scope identity token; garbage reads INVALID_IDENTITY.

    Empty/None is the legitimate legacy unset scope and stays "".
    A container must never str()-ify into a repr identity that a
    repr-shaped rule could match, nor collapse to "" and inherit
    the legacy empty-scope visibility/matching.
    """
    if value is None or value == "":
        return ""
    text = draft_label_or_none(value)
    if not text or len(text) > MAX_IDENTITY_CHARS:
        return INVALID_IDENTITY
    if any(ch.isspace() for ch in text):
        return INVALID_IDENTITY
    return text


def targets_or_none(value: Any) -> Optional[list]:
    """Judged target list, or None when any target is garbage.

    A bare string is one target, never split into characters.
    """
    if value is None:
        return []
    if isinstance(value, str):
        items = [value]
    elif isinstance(value, (list, tuple)):
        items = list(value)
    else:
        return None
    if len(items) > MAX_TARGETS:
        return None
    out = []
    for item in items:
        text = draft_label_or_none(item)
        if not text or len(text) > MAX_TARGET_CHARS:
            return None
        out.append(text)
    return sorted(out)


def count_or_zero(value: Any) -> int:
    """True-int count in a sane band, else 0 (bool/str/NaN refuse)."""
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return value if 0 <= value <= 1_000_000 else 0


def scope_is_valid(approval: Any) -> bool:
    """Standing-rule scope shapes all judged (fail-closed matching)."""
    if not isinstance(approval, dict):
        return False
    if identity_or_invalid(approval.get("space_id")) == INVALID_IDENTITY:
        return False
    agent = (approval.get("agent_id") or approval.get("proposer")
             or approval.get("submitted_by"))
    if identity_or_invalid(agent) == INVALID_IDENTITY:
        return False
    if targets_or_none(approval.get("targets")) is None:
        return False
    for field, cap in (("kind", MAX_KIND_CHARS),
                       ("operation", MAX_SUBJECT_CHARS),
                       ("action_text", MAX_ACTION_CHARS)):
        raw = approval.get(field)
        if raw is not None and not isinstance(raw, str):
            return False
        if isinstance(raw, str) and len(raw) > cap:
            return False
    return True


_RULE_TEXT_FIELDS = (
    ("rule_id", MAX_APPROVAL_ID_CHARS), ("fingerprint", 128),
    ("kind", MAX_KIND_CHARS), ("operation", MAX_SUBJECT_CHARS),
    ("action_text", MAX_ACTION_CHARS), ("title", MAX_SUBJECT_CHARS),
    ("created_by", MAX_IDENTITY_CHARS),
    ("source_approval_id", MAX_APPROVAL_ID_CHARS),
)


def rule_record_or_none(value: Any) -> Optional[dict]:
    """Canonical standing-rule record, or None.

    Whitelist only: extra keys (api_key/...) never ride out of the
    rules file into list responses. Container rule_id/fingerprint
    rows are dropped, never repr-matched. Targets keep only judged
    text items; scope identities keep the invalid sentinel so a
    tampered rule can never match a legitimate approval.
    """
    if not isinstance(value, dict):
        return None
    out: dict = {}
    for name, cap in _RULE_TEXT_FIELDS:
        raw = value.get(name, "")
        if raw is None:
            raw = ""
        if not isinstance(raw, str):
            if name in ("rule_id", "fingerprint"):
                return None
            raw = ""
        out[name] = text_or_empty(raw, cap)
    if not out["rule_id"] or not out["fingerprint"]:
        return None
    targets = value.get("targets") or []
    if isinstance(targets, str):
        targets = [targets]
    if not isinstance(targets, (list, tuple)):
        targets = []
    out["targets"] = sorted(
        t for t in (text_or_empty(i, MAX_TARGET_CHARS)
                    for i in list(targets)[:MAX_TARGETS]) if t)
    if "space_id" in value:
        out["space_id"] = identity_or_invalid(value.get("space_id"))
    if "agent_id" in value:
        out["agent_id"] = identity_or_invalid(value.get("agent_id"))
    if "amount_cap" in value:
        cap = value.get("amount_cap")
        if cap is None:
            out["amount_cap"] = None
        elif isinstance(cap, bool) or not isinstance(cap, (int, float)):
            out["amount_cap"] = INVALID_IDENTITY
        else:
            try:
                amount = float(cap)
            except (OverflowError, ValueError):
                amount = math.nan
            out["amount_cap"] = (
                amount if math.isfinite(amount) and amount >= 0
                else INVALID_IDENTITY)
    created = epoch_or_none(value.get("created_at"))
    if created is not None:
        out["created_at"] = created
    return out


#: Decision-approval建单面 (approval-check-d 2026-12-27).
#: extra_inputs may carry execution payload (command/path/...), never
#: override what the human was shown (title/operation/reason) and
#: never carry secret-named keys into run inputs.
DECISION_RESERVED_INPUT_KEYS = frozenset({"title", "operation", "reason"})
MAX_DECISION_EXTRA_KEYS = 32


def decision_extra_or_none(value: Any) -> Optional[dict]:
    """Judged extra_inputs copy, or None when garbage/reserved/secret.

    ``None``/empty reads ``{}``.  A non-dict, a reserved key, or a
    secret-named key refuses the whole建单 before any store call --
    silently dropping would execute a different payload than the
    caller built, silently overriding would show the human one
    title/operation and run another.
    """
    if value is None:
        return {}
    if not isinstance(value, dict) or len(value) > MAX_DECISION_EXTRA_KEYS:
        return None
    from .log_value import judged_jsonable
    out: dict = {}
    for key, item in value.items():
        if not isinstance(key, str) or not key or len(key) > 64:
            return None
        if key in DECISION_RESERVED_INPUT_KEYS:
            return None
        # secret-named key: judged_jsonable drops it -- a dropped
        # key refuses the whole建单, never silently executes less.
        if judged_jsonable({key: item}) == {}:
            return None
        judged = judged_jsonable(item)
        if judged is None and item is not None:
            return None
        out[key] = judged
    return out


def host_summary_clean(value: Any) -> dict:
    """Whitelist-clean host-command fingerprint summary (read/audit).

    Stored/tampered summaries: only fingerprint fields survive, each
    judged; containers read empty/sentinel, extra secret keys drop.
    A cleaned garbage summary can never match a real request
    (command/actor read ""), and audit payloads built from it never
    ride container reprs.
    """
    from .shell_value import (
        actor_or_none, capabilities_or_none, command_or_none,
        cwd_or_none, max_seconds_or_none, optional_id_or_none,
        secret_names_judged, shell_flag, token_or_none)
    if not isinstance(value, dict):
        value = {}
    command = command_or_none(value.get("command")) or ""
    actor = actor_or_none(value.get("actor")) or ""
    adapter = token_or_none(value.get("adapter"), 64) or ""
    cwd_raw = value.get("cwd")
    cwd = cwd_or_none(cwd_raw) if cwd_raw is not None else None
    caps = capabilities_or_none(value.get("capabilities_required"))
    secrets = secret_names_judged(value.get("secret_names"))
    timeout_raw = value.get("timeout_seconds")
    timeout = (max_seconds_or_none(timeout_raw)
               if timeout_raw is not None else None)
    space = optional_id_or_none(value.get("space_id"))
    bot = optional_id_or_none(value.get("bot_key"))
    return {
        "command": command,
        "adapter": adapter,
        "use_shell": shell_flag(value.get("use_shell")),
        "actor": actor,
        "cwd": cwd,
        "capabilities_required": sorted(caps) if caps is not None
        else ["\x00invalid-stored"],
        # Legacy summaries missing source read the legacy default;
        # a present-but-garbage source reads "other", never matches
        # a real source claim.
        "source": (value.get("source")
                   if token_or_none(value.get("source"), 64)
                   else "owner_direct" if "source" not in value
                   else "other"),
        "space_id": space if space is not None else "\x00invalid-stored",
        "bot_key": bot if bot is not None else "\x00invalid-stored",
        "secret_names": sorted(secrets) if secrets is not None
        else ["\x00invalid-stored"],
        "timeout_seconds": timeout if timeout_raw is None
        or timeout is not None else "\x00invalid-stored",
    }


#: Workflow approval statuses (gateway approvals face; ``executed``
#: is the consumed terminal the consumer writes).
WORKFLOW_STATUSES = frozenset({
    "pending", "approved", "rejected", "expired", "superseded",
    "invalidated", "executed"})

REVERSIBILITY_LEVELS = frozenset({
    "reversible", "partially_reversible", "irreversible"})


def row_field(row: Any, key: str) -> Any:
    """Stored-row field read that never runs an evil dict hook.

    A dict subclass ``get`` override could crash the presentation
    face or echo a secret; unbound ``dict.get`` reads the real cell.
    Non-dict rows read missing.
    """
    if not isinstance(row, dict):
        return None
    return dict.get(row, key)


def exact_token_or_empty(value: Any, cap: int = 128) -> str:
    """Exact-str token (kind/status/space), \"\" for anything else.

    A str subclass ``__str__`` override previously hid ``ai_gate``
    kind / ``approved`` status behind ``str(...)`` and bypassed the
    special-kind and terminal gates; containers str()-ified into
    repr identities. Only a true ``str`` within cap, stripped, with
    no whitespace/control/surrogate chars is a token.
    """
    if type(value) is not str or len(value) > cap:
        return ""
    text = value.strip()
    if not text or len(text) > cap:
        return ""
    if any(ch.isspace() or ord(ch) < 0x20 or ord(ch) == 0x7f
           or 0xD800 <= ord(ch) <= 0xDFFF for ch in text):
        return ""
    return text


def workflow_status_or_empty(value: Any) -> str:
    """Canonical workflow approval status, \"\" for garbage."""
    text = exact_token_or_empty(value, 64).lower()
    return text if text in WORKFLOW_STATUSES else ""


def presentation_text_or_empty(value: Any, cap: int = 500) -> str:
    """Bounded exact-str presentation text, \"\" for garbage/secret.

    Container label/remedy/category values str()-ified their repr
    (secret included) into the reversibility card the owner reads
    before deciding; secret-shaped text never presents either.
    """
    if type(value) is not str:
        return ""
    text = text_or_empty(value, cap)
    if not text:
        return ""
    from .redaction import contains_secret

    return "" if contains_secret(text) else text
