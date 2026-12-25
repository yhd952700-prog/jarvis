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

import re
from typing import Any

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
        super().__init__(message)
        self.reason = reason
        self.status = status


def _fail(reason: str, message: str, status: int = 403) -> None:
    raise RuntimeContractError(reason, message, status)


def _scan_forbidden(value: Any, path: str = "$") -> None:
    """Nested scan: plaintext credential fields and approval-bypass
    flags are refused anywhere in the payload."""
    if isinstance(value, (list, tuple)):
        for index, entry in enumerate(value):
            _scan_forbidden(entry, f"{path}[{index}]")
        return
    if not isinstance(value, dict):
        return
    for key, entry in value.items():
        lowered = str(key).lower()
        if lowered in _SECRET_KEYS:
            _fail("plaintext_credential",
                  f"plaintext credential field at {path}.{key}; "
                  "vault:// references only")
        if lowered in _BYPASS_KEYS and entry:
            _fail("approval_bypass",
                  f"approval bypass field at {path}.{key}")
        _scan_forbidden(entry, f"{path}.{key}")


_SPACE_CLAIM_FIELDS = frozenset({
    "space_id", "delegate_space_id", "target_space_id",
})


def _scan_space_claims(value: Any, space_id: str) -> None:
    """Recursive cross-Space scan: a space claim field anywhere in
    the payload (nested run/args/lists included) must equal the run
    space exactly; top-level-only checks let nested claims smuggle
    a foreign Space past the guard (slice B audit 2026-12-24)."""
    if isinstance(value, (list, tuple)):
        for entry in value:
            _scan_space_claims(entry, space_id)
        return
    if not isinstance(value, dict):
        return
    for key, entry in value.items():
        if key in _SPACE_CLAIM_FIELDS and entry is not None \
                and entry != space_id:
            _fail("cross_space",
                  f"payload {key} does not match run space")
        _scan_space_claims(entry, space_id)


def _scan_credential_refs(value: Any) -> None:
    """Recursive credential_ref shape scan: every credential_ref
    anywhere in the value must be a vault:// reference."""
    if isinstance(value, (list, tuple)):
        for entry in value:
            _scan_credential_refs(entry)
        return
    if not isinstance(value, dict):
        return
    for key, entry in value.items():
        if key == "credential_ref" and entry is not None and not (
            isinstance(entry, str) and _CREDENTIAL_REF.match(entry)
        ):
            _fail("credential_ref_invalid",
                  "credential_ref must be a vault:// reference")
        _scan_credential_refs(entry)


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
    space_id = request.get("space_id")
    op = request.get("op")
    payload = request.get("payload")
    if not isinstance(space_id, str) or not space_id:
        _fail("space_missing", "runtime.agent requires a non-empty space_id")
    if not envelope_space_id or envelope_space_id != space_id:
        _fail("space_mismatch",
              "envelope space does not match params space")
    if not isinstance(op, str) or not op:
        _fail("op_missing", "runtime.agent requires an op")
    if op in RUNTIME_STATE_WRITE_OPS:
        _fail("state_write_forbidden",
              f"state-write op {op} is not in the dual-engine "
              "contract; state truth is Python")
    if op in FORBIDDEN_DELEGATION_OPS:
        _fail("orchestrator_python",
              f"delegation op {op} belongs to the Python "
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
            if (run.get(field) is not None
                    and payload.get(field) is not None
                    and run[field] != payload[field]):
                _fail("run_mismatch",
                      f"payload.run {field} does not match payload")
    category = payload.get("category")
    if category is not None and not (
            isinstance(category, str) and category):
        _fail("payload_invalid", "category must be a non-empty string")
    # Case variants of a sensitive category are still sensitive:
    # exact-match-only let "Payment" bypass the approval guard.
    if isinstance(category, str) \
            and category.lower() in RUNTIME_SENSITIVE_CATEGORIES:
        approval_id = payload.get("approval_id")
        if not (isinstance(approval_id, str) and approval_id):
            _fail("approval_required",
                  f"sensitive category {category} needs a prior "
                  "approval decision")
        approver = payload.get("approver_id")
        if not (isinstance(approver, str) and approver) \
                or approver == payload.get("bot_id"):
            _fail("self_approve_forbidden",
                  "a bot cannot approve its own sensitive action")
    if op != RUNTIME_CAPABILITY:
        _fail("op_unknown", f"runtime op not in contract: {op}", 404)
    return {"space_id": space_id, "op": op, "payload": dict(payload)}
