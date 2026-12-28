"""Broker shape judgement (broker check 2026-12-26, residual b).

Single authority for what a broker may trust from its injected
collaborators (policy / approvals / executor) and for the
local-proof broker wait.  Generic shape judgement delegates to
``shell_value`` (tokens/reasons/sandbox), ``duration_value``
(wait timeout), ``redaction`` (credential keys / secret text) and
``grant_value`` (split secrets); this module owns only the broker
verdict shapes and carries no local weak copy of those tables.

Before this, ``approvals.consume()`` returning the string
``"false"`` read truthy and executed a deferred host command, a
list granted id crashed ``submit``, a garbage policy decision
crashed ``submit``, a policy could swap in a different request so
audit showed another command than the one executed, executor
``exit_code`` containers rode into the audit sink, and the
local-proof ``wait_until_ready(inf)`` hung forever while a string
timeout crashed.  Residual b: shadow/synonym credential keys
(``apiKey``, padded ``access_token``, ``authorization``,
``cookie``, fullwidth ``token``) rode executor results verbatim,
split/encoded secrets rode stdout/stderr, giant ints / -0.0 /
50k keys rode unbounded, evil dict/str hooks crashed the cleaner,
shadow granted ids (``../abc``, ``%61bc``, secret-shaped) passed,
an evil ``approval_id`` property crashed, and a policy decision
with a secret/bidi reason, a secret correlation id, or an evil
subclass was acted on.  Garbage reads fail-closed: no grant, no
allow, no fabricated exit code, no unbounded wait, no credential
or secret text in audit.
"""
from __future__ import annotations

import html
import math
import unicodedata
from itertools import islice
from typing import Any, Optional
from urllib.parse import unquote

from .shell_value import (
    id_or_none, reason_or_none, sandbox_fields_or_none)

# Credential-field synonyms beyond redaction's token vocabulary
# (same supplement audit_value carries for export); the judgement
# itself delegates to redaction._is_secret_key.
_SENSITIVE_SYNONYMS = frozenset(
    {"csrf", "jwt", "signature", "pass_word", "pass-word",
     "approval_id"})

_MAX_RESULT_ITEMS = 256
_MAX_RESULT_SCAN = 10_000
_MAX_RESULT_TEXT = 100_000
_MAX_RESULT_INT = 10 ** 18

# Bidi / zero-width / BOM controls never ride audit text.
_UNSAFE_CATEGORIES = frozenset({"Cf"})


def _decoded_copies(text: str) -> list:
    copies = []
    current = text
    for _ in range(3):
        decoded = unquote(html.unescape(current))
        if decoded == current:
            break
        copies.append(decoded)
        current = decoded
    return copies


def _secret_shaped(text: str) -> bool:
    """Plain, split, or entity/percent-encoded secret (delegated)."""
    from .grant_value import _split_secret
    from .redaction import contains_secret

    return any(
        contains_secret(copy) or _split_secret(copy)
        for copy in [text, *_decoded_copies(text)])


def _unsafe_text(text: str) -> bool:
    return any(
        unicodedata.category(ch) in _UNSAFE_CATEGORIES
        or ord(ch) < 0x20 and ch not in "\n\t"
        or ord(ch) == 0x7F
        for ch in text)


def _judged_id(value: Any) -> Optional[str]:
    """One canonical approval/correlation id, or None.

    Exact text only (evil ``__eq__`` never runs); the canonical
    session-id authority judges shape and secret spelling, and a
    non-canonical spelling (padded, fullwidth, traversal, encoded,
    wrapped) is a second identity beside the ledger key and
    refuses instead of folding onto another grant.
    """
    if type(value) is not str or not value:
        return None
    from .principal_names import identity_shape_refused

    if not value[0].isalnum() or not value[-1].isalnum() \
            or ".." in value or "::" in value \
            or identity_shape_refused(value):
        return None
    judged = id_or_none(value)
    if judged is None or judged != value:
        return None
    return judged


def granted_id_or_none(value: Any) -> Optional[str]:
    """A granted approval id is one canonical token, never a shadow."""
    return _judged_id(value)


def consume_granted(value: Any) -> bool:
    """Only a real True consumed the one-shot grant."""
    return value is True


def approval_request_id_or_none(request_result: Any) -> Optional[str]:
    """Approval id off a request result; garbage reads None.

    A crashing ``approval_id`` property is garbage, not a crash
    out of the broker.
    """
    try:
        value = getattr(request_result, "approval_id", None)
    except Exception:  # noqa: BLE001 - collaborator garbage
        return None
    return _judged_id(value)


def policy_decision_or_none(decision: Any, req: Any) -> Optional[Any]:
    """A policy verdict the broker may act on, or None (fail-closed).

    The decision must be a real HostCommandDecision about THIS
    request (identity): a swapped request would make audit show a
    different command than the one executed.  Exact type only --
    an evil subclass, a secret/bidi reason, a secret or shadow
    correlation/approval id, and mutated garbage
    outcome/sandbox never ride.
    """
    from src.ai.host_command.models import (
        DecisionOutcome, HostCommandDecision, SandboxSpec)

    if type(decision) is not HostCommandDecision:
        return None
    if decision.request is not req:
        return None
    if type(decision.outcome) is not DecisionOutcome:
        return None
    reason = reason_or_none(decision.reason)
    if reason is None or _unsafe_text(reason) \
            or _secret_shaped(reason):
        return None
    sandbox = decision.sandbox
    if sandbox is not None:
        if type(sandbox) is not SandboxSpec:
            return None
        if sandbox_fields_or_none(
                sandbox.cwd, sandbox.network, sandbox.max_cpu_seconds,
                sandbox.max_memory_bytes, sandbox.allowed_binaries,
                sandbox.readonly_fs) is None:
            return None
    for name in ("correlation_id", "approval_id"):
        value = getattr(decision, name)
        if value is not None and _judged_id(value) is None:
            return None
    return decision


def exit_code_or_none(value: Any) -> Optional[int]:
    """A real process exit code; bool/container/text reads None."""
    if type(value) is not int:
        return None
    if value < -255 or value > 65535:
        return None
    return value


def _sensitive_key(key: str) -> bool:
    from .redaction import _is_secret_key

    folded = unicodedata.normalize("NFKC", key).strip().casefold()
    return folded in _SENSITIVE_SYNONYMS or _is_secret_key(key)


def _clean_result_text(value: str) -> str:
    """Executor text for audit: secrets masked, controls stripped."""
    from .redaction import redact_text

    text = value[:_MAX_RESULT_TEXT]
    text = "".join(
        ch for ch in text
        if unicodedata.category(ch) not in _UNSAFE_CATEGORIES
        and not (ord(ch) < 0x20 and ch not in "\n\t")
        and ord(ch) != 0x7F)
    cleaned = redact_text(text)
    # Split/encoded secrets survive redact_text; mask whole.
    if _secret_shaped(cleaned):
        return "[redacted]"
    return cleaned


def executor_result_or_none(result: Any) -> Optional[dict]:
    """Executor result the broker may record, or None.

    Non-dict (or evil-subclass) results are an executor failure,
    never a success.  Dict results keep judged scalar fields only,
    bounded: credential keys in any spelling, secret/split/
    encoded secret text, giant ints, -0.0, shadow-duplicate keys
    and containers never ride into audit/IPC; a nonzero exit
    never reads ok/success.  Garbage-prefix rows cannot hide the
    judged fields behind the scan cap.
    """
    if type(result) is not dict:
        return None
    cleaned: dict = {}
    seen_names = set()
    for key, value in islice(result.items(), _MAX_RESULT_SCAN):
        if len(cleaned) >= _MAX_RESULT_ITEMS:
            break
        if type(key) is not str or not key or len(key) > 128 \
                or _unsafe_text(key) or _secret_shaped(key):
            continue
        name = unicodedata.normalize("NFKC", key).strip().casefold()
        if not name or name in seen_names:
            # Shadow spelling of a field already judged (EXIT_CODE
            # beside exit_code, STDOUT beside stdout) never rides
            # as a second copy a consumer could read instead.
            continue
        if _sensitive_key(key):
            seen_names.add(name)
            continue
        if name in ("exit_code", "returncode"):
            seen_names.add(name)
            cleaned[name] = exit_code_or_none(value)
        elif type(value) is bool or value is None:
            seen_names.add(name)
            cleaned[key] = value
        elif type(value) is int:
            seen_names.add(name)
            cleaned[key] = value if abs(value) <= _MAX_RESULT_INT \
                else None
        elif type(value) is float:
            seen_names.add(name)
            cleaned[key] = value + 0.0 if math.isfinite(value) \
                else None
        elif type(value) is str:
            seen_names.add(name)
            cleaned[key] = _clean_result_text(value)
        # containers/objects/evil subclasses never ride audit/IPC
    if "exit_code" not in cleaned:
        cleaned["exit_code"] = cleaned.get("returncode")
    exit_code = cleaned.get("exit_code")
    if exit_code not in (None, 0):
        for flag in ("ok", "success"):
            if cleaned.get(flag) is True:
                cleaned[flag] = False
    return cleaned


def wait_timeout_seconds(value: Any, default: float = 2.0) -> float:
    """Local-proof wait bound: garbage/inf reads the safe default.

    Delegates the finite/range judgement to ``duration_value``;
    a wait is capped at 60s so no caller can hang the broker.
    """
    from .duration_value import clamped_duration

    return clamped_duration(value, default=default, low=0.0, high=60.0)
