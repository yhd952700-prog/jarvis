"""Python mirror guard for the TS Runtime contract (batch 4 shard D).

Single host, single IPC, single truth: ``runtime.agent`` is one
op-method (``{space_id, op, payload} -> {outcome}``) in the one
converged sidecar (``sidecar/src/protocol.ts`` METHOD_SCHEMAS +
``sidecar/src/server.ts`` dispatch). This module is the Python half
of that same contract inside the existing contract authority
(``src/dual_engine/``); it creates no second sidecar, transport,
state store or contract file.

Authority split (dual-engine registry, 14 duties): Runtime
execution = Node sidecar; Orchestrator delegation truth, run /
task / session / approval state and approval decisions = Python.
The sidecar face only executes a single already-decided Bot run
step; it cannot delegate, dispatch tasks, write state or
self-approve. ``agent.step`` is registered as contract only and
unwired (``RUNTIME_WIRED`` is False): the sidecar refuses it
fail-closed (503 ``runtime_not_wired``) instead of faking
execution. Vendor trigger for the OpenClaw agent-core candidate
is registered in ``dual_engine_registry.RUNTIME_CONTRACT``; until
it is met no vendor code or npm dependency enters the sidecar.
"""
from __future__ import annotations

import copy
import re
import unicodedata
from collections.abc import Iterator
from typing import Any

from src.common.dual_engine_value import (
    MAX_OP_LEN,
    MAX_PAYLOAD_KEY_LEN,
    MAX_PAYLOAD_STRING_LEN,
    clean_identity,
    clean_message,
    clean_status,
)

RUNTIME_METHOD = "runtime.agent"
RUNTIME_CAPABILITY = "agent.step"
RUNTIME_WIRED = False

#: State-write ops: the contract layer has no such methods (mirror
#: of sidecar/src/runtime/runtime-contract.ts). Receiving one is a
#: dual-write attempt; state truth stays Python.
RUNTIME_STATE_WRITE_OPS = frozenset({
    "state.write", "task.create", "task.update", "task.delete",
    "session.create", "session.update", "session.delete",
    "approval.create", "approval.decide", "memory.write",
    "run.create", "run.update", "run.delete",
})

#: Delegation ops belong to the Python orchestrator; the sidecar
#: executes decided sub-tasks, it never splits or assigns.
FORBIDDEN_DELEGATION_OPS = frozenset({
    "orchestrator.delegate", "task.dispatch", "task.delegate",
    "bot.delegate", "run.delegate",
})

#: Categories that always need a non-Bot approval decision first
#: (sensitive external send/publish always asks; spending /
#: contracts / payments are owner-reserved). Sidecar never
#: self-approves.
RUNTIME_SENSITIVE_CATEGORIES = frozenset({
    "external_send", "publish", "spending",
    "contract", "payment", "credential_use",
})

_SECRET_KEYS = frozenset({
    "api_key", "apikey", "access_token", "refresh_token", "token",
    "password", "secret", "client_secret", "private_key",
    "authorization", "credential", "credentials", "key_value",
    "plaintext_key",
})
_BYPASS_KEYS = frozenset({
    "auto_approve", "skip_approval", "bypass_approval",
    "approval_override", "pre_approved",
})
_CREDENTIAL_REF = re.compile(r"^vault://[A-Za-z0-9][A-Za-z0-9._\-/]{0,127}$")


class RuntimeContractError(RuntimeError):
    """Contract refusal with a machine-readable ``reason`` mirroring
    the TS ``RuntimeContractError``. Messages never echo values."""

    def __init__(self, reason: str, message: str, status: int = 403):
        # Error shape judged (dual-check): container reason/message
        # must not repr-ride str(exc); garbage status reads 403.
        clean_reason = clean_identity(reason, 64)
        clean_text = clean_message(message)
        super().__init__(clean_text or "runtime contract refused")
        self.reason = clean_reason or "contract_error"
        judged_status = clean_status(status)
        self.status = judged_status if judged_status not in (None, -1) else 403


def _fail(reason: str, message: str, status: int = 403) -> None:
    raise RuntimeContractError(reason, message, status)


# Scan bounds (slice C audit 2026-12-25): recursive scans crashed
# with RecursionError on deep/cyclic payloads, escaping handle()'s
# never-raises contract. Iterative walk with depth/node caps
# refuses oversized structures fail-closed instead.
_MAX_SCAN_DEPTH = 100
_MAX_SCAN_NODES = 100_000


def _canonical_key(key: Any) -> str:
    """Canonical field-name form for guard matching (slice C):
    NFKC (fullwidth -> ascii), casefold, zero-width/format chars
    and separators removed, so ``api-key`` / `` API_KEY `` /
    ``ａｐｉ＿ｋｅｙ`` / ``skipApproval`` / ``spaceId`` match the
    same guard as their canonical spelling instead of smuggling
    past exact-string checks."""
    text = unicodedata.normalize("NFKC", str(key)).casefold()
    return "".join(
        ch for ch in text
        if unicodedata.category(ch) != "Cf" and ch not in "_-. \t\r\n")


_SECRET_KEYS_CANONICAL = frozenset(_canonical_key(k) for k in _SECRET_KEYS)
_BYPASS_KEYS_CANONICAL = frozenset(_canonical_key(k) for k in _BYPASS_KEYS)
_SPACE_CLAIM_CANONICAL = frozenset(
    _canonical_key(k)
    for k in ("space_id", "delegate_space_id", "target_space_id"))
_EMPLOYEE_CLAIM_CANONICAL = frozenset(
    _canonical_key(k) for k in ("employee_id", "bot_id"))
_CREDENTIAL_REF_CANONICAL = _canonical_key("credential_ref")


def normalize_category(value: Any) -> str | None:
    """Canonical tool category, or None if not a usable string:
    NFKC, format chars removed, trimmed, casefolded, hyphen/space
    separators folded to ``_`` -- ``" payment "``, ``external-send``
    and fullwidth spellings stay sensitive (slice C)."""
    if not isinstance(value, str) or len(value) > 128:
        return None
    text = unicodedata.normalize("NFKC", value)
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Cf")
    text = re.sub(r"[\s\-]+", "_", text.strip().casefold()).strip("_")
    return text or None


def _walk_fields(value: Any) -> Iterator[tuple[str, Any]]:
    """Iteratively yield (canonical_key, entry) for every dict
    field anywhere in ``value``; depth/node caps refuse deep,
    cyclic or flooding structures as ``payload_too_large``."""
    stack: list[tuple[Any, int]] = [(value, 0)]
    nodes = 0
    while stack:
        current, depth = stack.pop()
        nodes += 1
        if nodes > _MAX_SCAN_NODES or depth > _MAX_SCAN_DEPTH:
            _fail("payload_too_large",
                  "payload structure exceeds the host scan cap")
        if isinstance(current, (str, bytes)) and \
                len(current) > MAX_PAYLOAD_STRING_LEN:
            _fail("payload_too_large",
                  "payload string exceeds the host scan cap")
        if isinstance(current, (list, tuple, set, frozenset)):
            stack.extend((entry, depth + 1) for entry in current)
        elif isinstance(current, dict):
            for key, entry in current.items():
                # JSON object keys are text: non-text keys (bytes
                # api_key, evil __str__) bypassed/crashed the scan.
                if not isinstance(key, str) or \
                        len(key) > MAX_PAYLOAD_KEY_LEN:
                    _fail("payload_invalid",
                          "payload object keys must be bounded text")
                yield _canonical_key(key), entry
                stack.append((entry, depth + 1))


def _scan_forbidden(value: Any, path: str = "$") -> None:
    """Nested scan: plaintext credential fields and approval-bypass
    flags are refused anywhere in the payload, under any spelling
    variant of the field name."""
    for canonical, entry in _walk_fields(value):
        if canonical in _SECRET_KEYS_CANONICAL:
            _fail("plaintext_credential",
                  "plaintext credential field in payload; "
                  "vault:// references only")
        if canonical in _BYPASS_KEYS_CANONICAL and entry:
            _fail("approval_bypass", "approval bypass field in payload")


def _scan_space_claims(value: Any, space_id: str) -> None:
    """Recursive cross-Space scan: a space claim field anywhere in
    the payload (nested run/args/lists included, any spelling
    variant) must equal the run space exactly; top-level-only
    checks let nested claims smuggle a foreign Space past the
    guard (slice B audit 2026-12-24, variants slice C)."""
    for canonical, entry in _walk_fields(value):
        if canonical in _SPACE_CLAIM_CANONICAL and entry is not None \
                and entry != space_id:
            _fail("cross_space", "payload space claim does not match "
                                 "run space")


def _scan_employee_claims(value: Any, employee_id: str) -> None:
    """Recursive employee scan (slice C): an employee/bot claim
    anywhere in the value must equal the bound run employee;
    nested claims were only checked at the top level before."""
    for canonical, entry in _walk_fields(value):
        if canonical in _EMPLOYEE_CLAIM_CANONICAL and entry is not None \
                and entry != employee_id:
            _fail("employee_mismatch",
                  "payload employee claim does not match run employee")


def _scan_credential_refs(value: Any) -> None:
    """Recursive credential_ref shape scan: every credential_ref
    (any spelling variant) anywhere in the value must be a
    vault:// reference."""
    for canonical, entry in _walk_fields(value):
        if canonical == _CREDENTIAL_REF_CANONICAL \
                and entry is not None and not (
                    isinstance(entry, str)
                    and _CREDENTIAL_REF.match(entry)):
            _fail("credential_ref_invalid",
                  "credential_ref must be a vault:// reference")


def validate_runtime_job(
    request: dict[str, Any],
    *,
    envelope_space_id: str | None = None,
) -> dict[str, Any]:
    """Validate one ``runtime.agent`` request; return a normalized
    ``{space_id, op, payload}`` copy.

    Mirror of TS ``dispatchRuntime`` guard order (space, state-write,
    delegation, credential, bypass, cross-Space, approval, unknown
    op), except the final unwired refusal: a job that passes every
    guard is contract-valid here and is then refused by the sidecar
    as ``runtime_not_wired`` until the vendor trigger lands. The
    signed envelope Space must match params Space exactly, so
    ``envelope_space_id`` is required in effect (missing = mismatch).
    """
    if not isinstance(request, dict):
        _fail("payload_invalid", "runtime request must be an object")
    space_id = clean_identity(request.get("space_id"))
    op = clean_identity(request.get("op"), MAX_OP_LEN)
    payload = request.get("payload")
    if space_id is None:
        _fail("space_missing", "runtime.agent requires a non-empty space_id")
    if clean_identity(envelope_space_id) != space_id:
        _fail("space_mismatch",
              "envelope space does not match params space")
    if op is None:
        raw_op = request.get("op")
        if type(raw_op) is str and raw_op.strip() \
                and len(raw_op) <= MAX_OP_LEN:
            # Present but unjudgeable (secret/bidi/control shape):
            # unknown op, never echoed (dual-check-b).
            _fail("op_unknown", "runtime op not in contract", 404)
        _fail("op_missing", "runtime.agent requires an op")
    if op in RUNTIME_STATE_WRITE_OPS:
        _fail("state_write_forbidden",
              "state-write op is not in the dual-engine "
              "contract; state truth is Python")
    if op in FORBIDDEN_DELEGATION_OPS:
        _fail("orchestrator_python",
              "delegation op belongs to the Python "
              "orchestrator, not the sidecar")
    if not isinstance(payload, dict):
        _fail("payload_invalid", "runtime payload must be an object")
    _scan_forbidden(payload)
    _scan_credential_refs(payload)
    _scan_space_claims(payload, space_id)
    run = payload.get("run")
    if run is not None:
        if not isinstance(run, dict):
            _fail("payload_invalid", "payload.run must be an object")
        if run.get("space_id") is not None and run["space_id"] != space_id:
            _fail("cross_space",
                  "payload.run space does not match run space")
        for field in ("bot_id", "run_id"):
            for holder in (run, payload):
                if holder.get(field) is not None and \
                        clean_identity(holder.get(field)) is None:
                    _fail("payload_invalid",
                          f"payload {field} must be a bounded identity")
            if (run.get(field) is not None
                    and payload.get(field) is not None
                    and run[field] != payload[field]):
                _fail("run_mismatch",
                      f"payload.run {field} does not match payload")
    category = payload.get("category")
    normalized = normalize_category(category)
    if category is not None and normalized is None:
        _fail("payload_invalid", "category must be a non-empty string")
    # Spelling variants of a sensitive category are still
    # sensitive: exact-match-only let "Payment" (slice B) and
    # " payment " / "external-send" / fullwidth (slice C) bypass
    # the approval guard.
    if normalized in RUNTIME_SENSITIVE_CATEGORIES:
        approval_id = clean_identity(payload.get("approval_id"))
        if approval_id is None:
            _fail("approval_required",
                  f"sensitive category {normalized} needs a prior "
                  "approval decision")
        # Without a bot identity the approver cannot be proven
        # not-the-bot; padded/garbage identities fail closed.
        bot_id = clean_identity(payload.get("bot_id"))
        approver = clean_identity(payload.get("approver_id"))
        if bot_id is None or approver is None or approver == bot_id:
            _fail("self_approve_forbidden",
                  "a bot cannot approve its own sensitive action")
    if op != RUNTIME_CAPABILITY:
        _fail("op_unknown", "runtime op not in contract", 404)
    # Deep copy: a shallow copy let callers mutate nested payload
    # after validation (validate-then-mutate TOCTOU, slice C).
    try:
        snapshot = copy.deepcopy(payload)
    except Exception:
        _fail("payload_invalid", "runtime payload is not copyable")
    return {"space_id": space_id, "op": op, "payload": snapshot}
