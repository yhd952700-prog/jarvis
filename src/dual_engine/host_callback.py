"""Python host side of the OpenClaw reverse-callback IPC (ruling
2026-12-23, option (a)).

The Node sidecar holds zero credentials and owns no truth: it only
orchestrates the vendored OpenClaw agent loop and *proposes* actions
via ``host.request`` frames. This module is the Python host face that
validates every frame fail-closed and dispatches to injected host
handlers (model stream, tool execution, approval check, budget
check), returning ``host.response`` frames. Real provider calls, Key
resolution, approval decisions, budget accounting and Space
isolation stay in Python; credentials never enter the sidecar
process, its logs, or IPC plaintext.

Frame shapes (settled by the ruling):
  host.request  {id, kind, space_id, employee_id, payload}
  host.response {id, ok, result|error}
kind is one of model.stream | tool.execute | approval.check |
budget.check. Unknown kind, missing space_id, cross-Space claims,
plaintext credential fields and approval-bypass flags are refused
fail-closed and surfaced to the audit sink; handler exceptions are
converted to a sanitised error frame (never echoing payload values).

Spend/action kinds (model.stream, tool.execute) must first pass
the injected host budget checker, and sensitive tool categories
must carry an approval_id the injected host approval verifier
confirms as a real approved decision -- a sidecar-claimed
approval_id alone is never truth. Missing/raising gates refuse
fail-closed and the handler never runs. Handler results are
scanned before returning: plaintext credential fields refuse the
whole result, keeping the sidecar zero-credential invariant.

This does not wire ``agent.step``: it stays 503 ``runtime_not_wired``
until the ruling acceptance (true provider stream, Space/approval/
budget negative tests, Windows real machine, pinned Node) is green.
"""
from __future__ import annotations

from contextlib import suppress
from typing import Any, Callable, Mapping

from .runtime import (
    RuntimeContractError,
    _scan_credential_refs,
    _scan_forbidden,
    _scan_space_claims,
)

HOST_REQUEST_KINDS = frozenset({
    "model.stream", "tool.execute", "approval.check", "budget.check",
})

# Sensitive tool categories: execution requires a prior approval
# decision from a non-Bot approver (mirror of runtime.py).
_SENSITIVE = frozenset({
    "external_send", "publish", "spending",
    "contract", "payment", "credential_use",
})

Handler = Callable[[dict[str, Any]], Any]
AuditSink = Callable[[dict[str, Any]], None]
# Host gates, injected by the Python wiring (never sidecar truth):
# approval_verifier(req) -> bool: the claimed approval_id is a real,
# approved, non-Bot decision for this run/category.
# budget_checker(req) -> bool | {"allowed": bool, ...}: spend for
# this run is within budget. Missing/raising gates fail closed for
# the kinds that spend or act externally.
ApprovalVerifier = Callable[[dict[str, Any]], Any]
BudgetChecker = Callable[[dict[str, Any]], Any]

# Kinds that spend budget / act: budget gate must pass first.
_SPEND_KINDS = frozenset({"model.stream", "tool.execute"})


def _error_frame(req_id: Any, reason: str, message: str) -> dict[str, Any]:
    return {"type": "host.response", "id": req_id, "ok": False,
            "error": {"reason": reason, "message": message}}


class HostCallbackDispatcher:
    """Validate + dispatch host.request frames for one run.

    Bound to the originating run's space_id/employee_id: a frame
    claiming any other Space is refused (cross-Space fail-closed).
    Handlers are injected by the host wiring; a missing handler
    refuses fail-closed instead of faking a result.
    """

    def __init__(
        self,
        *,
        space_id: str,
        employee_id: str,
        handlers: Mapping[str, Handler] | None = None,
        audit: AuditSink | None = None,
        approval_verifier: ApprovalVerifier | None = None,
        budget_checker: BudgetChecker | None = None,
    ) -> None:
        if not space_id or not employee_id:
            raise RuntimeContractError(
                "space_missing",
                "host callback dispatcher requires space_id and employee_id")
        self.space_id = space_id
        self.employee_id = employee_id
        self._handlers = dict(handlers or {})
        self._audit = audit
        self._approval_verifier = approval_verifier
        self._budget_checker = budget_checker

    def _refuse(self, req_id: Any, kind: Any, reason: str,
                message: str) -> dict[str, Any]:
        if self._audit is not None:
            # Audit sink failure must not turn a fail-closed
            # refusal into a propagated exception (handle()
            # never raises for frame content).
            with suppress(Exception):
                self._audit({"event": "host_callback_refused", "id": req_id,
                             "kind": kind, "reason": reason,
                             "space_id": self.space_id,
                             "employee_id": self.employee_id})
        return _error_frame(req_id, reason, message)

    def handle(self, frame: Any) -> dict[str, Any]:
        """Handle one host.request frame; always returns a
        host.response frame (never raises for frame content)."""
        if not isinstance(frame, dict):
            return self._refuse(None, None, "frame_invalid",
                                "host.request frame must be an object")
        req_id = frame.get("id")
        kind = frame.get("kind")
        if frame.get("type") != "host.request":
            return self._refuse(req_id, kind, "frame_invalid",
                                "frame type must be host.request")
        if not isinstance(req_id, str) or not req_id:
            return self._refuse(req_id, kind, "frame_invalid",
                                "host.request requires a non-empty id")
        if kind not in HOST_REQUEST_KINDS:
            return self._refuse(req_id, kind, "kind_unknown",
                                "host.request kind not in contract")
        space_id = frame.get("space_id")
        if not isinstance(space_id, str) or not space_id:
            return self._refuse(req_id, kind, "space_missing",
                                "host.request requires space_id")
        if space_id != self.space_id:
            return self._refuse(req_id, kind, "cross_space",
                                "host.request space does not match run space")
        if frame.get("employee_id") != self.employee_id:
            return self._refuse(req_id, kind, "employee_mismatch",
                                "host.request employee does not match run")
        payload = frame.get("payload")
        if not isinstance(payload, dict):
            return self._refuse(req_id, kind, "payload_invalid",
                                "host.request payload must be an object")
        try:
            _scan_forbidden(payload)
            # Recursive: nested run/args space claims and nested
            # credential_ref shapes are claims too (slice B audit).
            _scan_credential_refs(payload)
            _scan_space_claims(payload, self.space_id)
        except RuntimeContractError as exc:
            return self._refuse(req_id, kind, exc.reason, str(exc))
        for field in ("employee_id", "bot_id"):
            claimed = payload.get(field)
            if claimed is not None and claimed != self.employee_id:
                return self._refuse(
                    req_id, kind, "employee_mismatch",
                    f"payload {field} does not match run employee")
        req = {"space_id": self.space_id,
               "employee_id": self.employee_id,
               "kind": kind, "payload": payload}
        if kind == "tool.execute":
            category = payload.get("category")
            # Unclassified execution is refused: missing/malformed
            # category means sensitivity is unknown (fail closed),
            # and case variants of sensitive categories stay
            # sensitive instead of bypassing approval.
            if not (isinstance(category, str) and category):
                return self._refuse(
                    req_id, kind, "category_invalid",
                    "tool.execute requires a non-empty category")
            if category.lower() in _SENSITIVE:
                approval_id = payload.get("approval_id")
                if not (isinstance(approval_id, str) and approval_id):
                    return self._refuse(
                        req_id, kind, "approval_required",
                        f"sensitive category {category} needs a prior "
                        "approval decision")
                approver = payload.get("approver_id")
                if not (isinstance(approver, str) and approver) \
                        or approver == self.employee_id:
                    return self._refuse(
                        req_id, kind, "self_approve_forbidden",
                        "a bot cannot approve its own sensitive action")
                # Presence of an approval_id is a sidecar claim, not
                # truth: the host must verify a real approved
                # decision. No verifier / verifier error / not
                # approved all fail closed before any execution.
                if self._approval_verifier is None:
                    return self._refuse(
                        req_id, kind, "approval_unverifiable",
                        "no host approval verifier installed; refusing "
                        "sensitive execution instead of trusting the "
                        "claimed approval_id")
                try:
                    approved = self._approval_verifier(req)
                except Exception:  # sanitised, fail closed
                    return self._refuse(
                        req_id, kind, "approval_unverifiable",
                        "host approval verification failed")
                # Literal True only: a truthy verdict ("false", 1)
                # from a buggy verifier is not an approval.
                if approved is not True:
                    return self._refuse(
                        req_id, kind, "approval_not_approved",
                        "claimed approval is not an approved decision "
                        "for this run")
        if kind in _SPEND_KINDS:
            # Budget gate before any spend/action (ruling: approval
            # and budget pass the Python gate first). A missing or
            # failing checker refuses; the handler never runs.
            if self._budget_checker is None:
                return self._refuse(
                    req_id, kind, "budget_unverifiable",
                    "no host budget checker installed; refusing "
                    "instead of spending unverified")
            try:
                verdict = self._budget_checker(req)
            except RuntimeContractError as exc:
                return self._refuse(req_id, kind, exc.reason, str(exc))
            except Exception:  # sanitised, fail closed
                return self._refuse(
                    req_id, kind, "budget_unverifiable",
                    "host budget check failed")
            allowed = (verdict.get("allowed") if isinstance(verdict, dict)
                       else verdict)
            if allowed is not True:
                return self._refuse(
                    req_id, kind, "budget_exceeded",
                    "run budget exceeded; refusing before spend")
        handler = self._handlers.get(kind)
        if handler is None:
            return self._refuse(req_id, kind, "handler_unwired",
                                f"host handler for {kind} not installed; "
                                "refusing instead of faking")
        try:
            result = handler(req)
        except RuntimeContractError as exc:
            # Host-authored refusal (e.g. provider_unconfigured):
            # reason passes through, message is host text that must
            # never carry payload/secret values (handler contract).
            return self._refuse(req_id, kind, exc.reason, str(exc))
        except Exception:  # sanitised: never echo payload/secret values
            return self._refuse(req_id, kind, "handler_error",
                                f"host handler for {kind} failed")
        try:
            # Results travel back into the sidecar: a handler result
            # carrying plaintext credential fields is refused whole,
            # never forwarded (sidecar zero-credential invariant).
            _scan_forbidden(result)
            _scan_credential_refs(result)
        except RuntimeContractError as exc:
            return self._refuse(req_id, kind, exc.reason,
                                "host handler result refused: "
                                "forbidden credential field")
        return {"type": "host.response", "id": req_id, "ok": True,
                "result": result}
