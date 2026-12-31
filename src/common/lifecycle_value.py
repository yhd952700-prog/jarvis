"""Agent lifecycle shape judgement sole authority (lifecycle-check 20261226).

Agent lifecycle surfaces read mutated or caller shapes: a stored
``"paused"`` string must close the same execute gate the enum closes,
garbage status must never execute, and checkpoint metadata must not
ride sensitive keys.  checkpoint->stop->recover is the established
offline-restore path and stays; STOPPED only refuses execute/resume.
Generic cleaning delegates to memory_value / count_value /
money_amount, shadow folding to principal_names, secret shape to
distill_value; this module only judges lifecycle shapes.

lifecycle-check-e 20261228 residual: wrapped/leet/dot-slash
vocabulary and namespace/wrapped/leet checkpoint/outcome keys are
that word/field (a shadow ``paused`` checkpoint fabricated idle);
spaced namespace/leet identity and shadow metadata keys never ride
beside the bare spelling.  Shadow-word judgement delegates to
retention ``shadow_word``, namespace rest to compliance, entry
identity to agent_value.

lifecycle-check-d 20261228 residual: shadow (fullwidth/homoglyph)
status/employment/outcome spellings are that word, never a second
identity beside it (a shadow ``disabled`` constructed active, a
shadow ``paused`` checkpoint read idle); evil str/dict subclasses
never run hooks or crash cleaning; split/encoded secret task text
never rides a checkpoint or the provider; garbage-prefix sensitive
keys never hide the judged rows behind them.
"""
from __future__ import annotations

import copy
import unicodedata
from itertools import islice
from typing import Any, Optional

from .count_value import nonneg_int
from .enum_value import enum_raw_or_none
from .memory_value import clean_context
from .money_amount import finite_nonnegative
from .principal_names import shadow_fold_text
from src.common.distill_value import secret_shaped

#: Agent status values (mirrors AgentStatus; plain strings so this
#: module never imports the ai layer).
AGENT_STATUS_VALUES = (
    "idle", "busy", "running", "paused",
    "stopped", "completed", "failed", "recovering",
)

#: Employee task status values (mirrors EmployeeTaskStatus).
TASK_STATUS_VALUES = (
    "pending", "assigned", "running", "completed", "failed",
)

#: Statuses from which execute() may run.  PAUSED is suspended,
#: STOPPED is terminal, RUNNING/RECOVERING are mid-flight, garbage
#: fails closed.
EXECUTABLE_VALUES = ("idle", "busy", "completed", "failed")

#: A real task/prompt text is far below this; above it the text is
#: truncated to the bound after secret judgement of the kept part.
MAX_LIFECYCLE_TEXT = 20000
_SCAN = 100000
_KEPT = 1000


def _vocab(value: Any, allowed) -> str:
    """Canonical vocabulary word by exact/shadow spelling, else "".

    Exact str / real enum member only (subclass hooks never run);
    fullwidth/homoglyph/filler spellings fold to the same word.
    """
    raw = enum_raw_or_none(value)
    if type(raw) is not str or len(raw) > 64:
        return ""
    # Spaced text is never one vocabulary word (pau sed /
    # paused member stay garbage); padded single word keeps.
    if any(ch.isspace() for ch in raw.strip()):
        return ""
    folded = "".join(shadow_fold_text(raw).split())
    if folded in allowed:
        return folded
    # Wrapped/leet/dot-slash spellings are the same word
    # (lifecycle-check-e: 【paused】/pau5ed read garbage while
    # role/invite faces read the true word); encoded-residue
    # text stays garbage.
    if any(ch in "%&" for ch in raw):
        return ""
    from .retention_value import shadow_word
    for shadow in (shadow_word(raw),
                   shadow_word(raw.replace("1", "i"))):
        if shadow in allowed:
            return shadow
    return ""


def agent_status_value(value: Any) -> Optional[str]:
    """Judged status value, ``None`` absent, ``""`` garbage."""
    if value is None:
        return None
    return _vocab(value, AGENT_STATUS_VALUES)


def task_status_value(value: Any) -> str:
    """Judged employee-task status, ``""`` garbage."""
    return _vocab(value, TASK_STATUS_VALUES)


def employment_status_value(value: Any) -> str:
    """Judged employment status: ``active``/``disabled``/``""``.

    Shadow/padded ``disabled`` is disabled; garbage reads ``""``
    so callers fail closed (not active), never active by default.
    """
    return _vocab(value, ("active", "disabled"))


def outcome_value(value: Any) -> str:
    """Judged last-activity outcome from a possibly mutated record."""
    if type(value) is not dict:
        return ""
    fields = _shadow_fields(value, ("outcome",))
    if fields is None or "outcome" not in fields:
        return ""
    return _vocab(fields["outcome"],
                  ("completed", "failed", "error", "cancelled"))


_secret = secret_shaped  # sole authority (ci-other-cluster-a18)


def judged_task_text(value: Any) -> Optional[str]:
    """Bounded exact task text, else None.

    Secret-shaped (plain/split/encoded), bidi-control or
    private-use text never rides a checkpoint, a result row or
    the provider; containers/subclasses never repr into it.
    """
    if type(value) is not str or not value.strip():
        return None
    kept = value[:MAX_LIFECYCLE_TEXT]
    # Labelled bank/pin text (employee-check-c) delegates to
    # the mascot labelled-text authority; prose keeps.
    from src.common.mascot_value import _labelled_bad_text

    if _secret(kept) or _labelled_bad_text(kept):
        return None
    for ch in kept:
        if unicodedata.category(ch) == "Co" or ch in (
                "\u202a\u202b\u202c\u202d\u202e"
                "\u2066\u2067\u2068\u2069"):
            return None
    return kept


def text_or_empty(value: Any) -> str:
    """Exact bounded non-secret text or empty (system prompt face)."""
    if type(value) is not str:
        return ""
    kept = value[:MAX_LIFECYCLE_TEXT]
    from src.common.mascot_value import _labelled_bad_text

    return "" if _secret(kept) or _labelled_bad_text(kept) else kept


def lifecycle_identity_or_none(value: Any) -> Optional[str]:
    """Judged agent identity/name, else None; secret never an id."""
    # 512: an agent id/name is employee-name (<=256) plus suffix.
    from src.common.profile_value import judge_single_line
    judged = judge_single_line(value, 512)
    if not judged or _secret(judged):
        return None
    # Spaced namespace/leet, wrapped and variant-separator
    # second identity (lifecycle-check-e) delegates to the
    # agent entry authority; Alice Smith / bare email keep.
    from src.common.agent_value import _entry_refused
    if _entry_refused(judged):
        return None
    return judged


def lifecycle_attr_or_none(obj: Any, name: str) -> Any:
    """Attribute read that never crashes on an evil property."""
    try:
        return getattr(obj, name, None)
    except Exception:
        return None


def _clean_mapping(value: Any) -> dict:
    """clean_context over exact dicts, garbage-prefix proof.

    A dict subclass reads {} (its items hook never runs and
    clean_context's exact-type refusal never crashes the
    lifecycle face); sensitive/secret/unsafe keys are skipped
    during a bounded scan so a thousand of them cannot hide
    the judged rows behind them from clean_context's cap.
    """
    if type(value) is not dict:
        return {}
    from src.common.memory_value import _secret as _mem_secret
    from src.common.memory_value import _sensitive_key, _unsafe
    candidate = {}
    seen_shadow = set()
    from .retention_value import shadow_word
    for key, item in islice(value.items(), _SCAN):
        if type(key) is not str or len(key) > 512 \
                or _unsafe(key, multiline=False, identity=True) \
                or _mem_secret(key) or _sensitive_key(key) \
                or (type(item) is str and _mem_secret(item)):
            continue
        # Shadow duplicate key (4uthor beside author) drops,
        # first spelling wins (lifecycle-check-e).
        shadow = shadow_word(key)
        if shadow and shadow in seen_shadow:
            continue
        if shadow:
            seen_shadow.add(shadow)
        candidate[key] = item
        if len(candidate) >= _KEPT:
            break
    return clean_context(candidate)


def clean_metadata(value: Any) -> dict:
    """Deep-copied metadata with sensitive keys stripped."""
    return copy.deepcopy(_clean_mapping(value))


def clean_provider_kwargs(kwargs: Any) -> dict:
    """Provider kwargs with sensitive/reserved keys stripped."""
    return _clean_mapping(kwargs)


def checkpoint_snapshot(status_value: Any, current_task: Any,
                        completed: Any, failed: Any,
                        latency_ms: Any, metadata: Any) -> dict:
    """Judged checkpoint snapshot; counts/latency finite, task text
    judged or None, metadata cleaned and deep-copied.  A garbage
    status reads failed, never a fabricated idle."""
    return {
        "status": agent_status_value(status_value) or "failed",
        "current_task": judged_task_text(current_task),
        "completed_tasks": nonneg_int(completed),
        "failed_tasks": nonneg_int(failed),
        "total_latency_ms": finite_nonnegative(latency_ms) or 0.0,
        "metadata": clean_metadata(metadata),
    }


_CHECKPOINT_FIELDS = (
    "status", "current_task", "completed_tasks", "failed_tasks",
    "total_latency_ms", "metadata",
)


def _shadow_fields(value: Any, fields) -> Optional[dict]:
    """Known fields by exact/shadow/namespace spelling.

    Namespace (``account:status``), wrapped (``【status】``)
    and leet (``st4tus``/``curr3nt_task``) keys are that
    field, never an absent one beside it (lifecycle-check-e:
    a shadow paused checkpoint fabricated idle); duplicate
    spellings of one field conflict and read None; unknown
    keys drop; a dict subclass reads None.  Bounded scan.
    """
    if type(value) is not dict:
        return None
    from .compliance_value import _namespace_rest
    from .retention_value import shadow_word
    squashed = {shadow_word(k): k for k in fields}
    folds = {shadow_fold_text(k): k for k in fields}
    out = {}
    for key, item in islice(value.items(), _SCAN):
        if type(key) is not str or len(key) > 512:
            continue
        name = key if key in fields else folds.get(
            shadow_fold_text(key))
        if name is None:
            rest = _namespace_rest(key.strip())
            candidates = [key] + ([rest.strip()]
                                  if rest and rest.strip() else [])
            for cand in candidates:
                for shadow in (shadow_word(cand),
                               shadow_word(cand.replace("1", "i"))):
                    name = squashed.get(shadow)
                    if name is not None:
                        break
                if name is not None:
                    break
        if name is None:
            continue
        if name in out:
            return None
        out[name] = item
    return out


def checkpoint_fields_or_none(value: Any) -> Optional[dict]:
    """Known checkpoint fields by exact/shadow spelling."""
    return _shadow_fields(value, _CHECKPOINT_FIELDS)


def judged_checkpoint_state(value: Any) -> Optional[dict]:
    """Judged checkpoint state copy, else None (no secret riding)."""
    fields = checkpoint_fields_or_none(value)
    if fields is None:
        return None
    return checkpoint_snapshot(
        fields.get("status") or "idle", fields.get("current_task"),
        fields.get("completed_tasks", 0),
        fields.get("failed_tasks", 0),
        fields.get("total_latency_ms", 0.0), fields.get("metadata"))


# --- kernels lifecycle dual adapter + verdict refill (lifecycle-check-c) ---

def judged_kernels_space(value):
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_kernels_method(value, methods):
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_kernels_params(value):
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def kernels_error_parts(error) -> dict:
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "kernels lifecycle core refused"
    return parts


def kernels_verdict_or_none(phase, action, facts, verdict):
    """Only the TS kernels-lifecycle core's real verdict shape.

    Exact keys/values consistent with the probed facts and
    action; tampered verdicts (non-mapping, container/unknown
    outcome, garbage status/error, reason_code wrapping or
    disagreeing with the action, container done_key) read
    None and the caller fails closed neutral.
    """
    if type(verdict) is not dict or type(action) is not str \
            or action not in ("pause", "resume"):
        return None
    facts = facts if type(facts) is dict else {}
    expected = None
    phase = phase if type(phase) is str else None
    if phase == "entry" and type(facts.get("entry_present")) is bool:
        expected = {"outcome": "probe_reason"} \
            if facts["entry_present"] else {
                "outcome": "unknown_kernel", "status_code": 404,
                "error": "unknown_kernel"}
    elif phase == "reason" and type(facts.get("reason_present")) is bool:
        expected = {
            "outcome": "factory_only", "status_code": 409,
            "error": "factory_only_no_canonical_instance"} \
            if facts["reason_present"] else {"outcome": "probe_instance"}
    elif phase == "instance" \
            and type(facts.get("instance_present")) is bool:
        expected = {"outcome": "proceed", "action": action} \
            if facts["instance_present"] else {
                "outcome": "no_instance", "status_code": 409,
                "error": "no_instance_present",
                "reason_code": 0 if action == "pause" else 1}
    elif phase == "outcome" and facts.get("kind") == "illegal":
        expected = {"outcome": "illegal_state_transition",
                    "status_code": 409,
                    "error": "illegal_state_transition"}
    elif phase == "outcome" and facts.get("kind") == "success":
        expected = {"outcome": "done",
                    "done_key": "paused" if action == "pause"
                    else "resumed"}
    if expected is None or verdict != expected \
            or any(type(v) is bool for v in verdict.values()):
        return None
    return dict(verdict)
