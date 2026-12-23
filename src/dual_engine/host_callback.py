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

This does not wire ``agent.step``: it stays 503 ``runtime_not_wired``
until the ruling acceptance (true provider stream, Space/approval/
budget negative tests, Windows real machine, pinned Node) is green.
"""
from __future__ import annotations

from typing import Any, Callable, Mapping

from .runtime import RuntimeContractError, _scan_forbidden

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
    ) -> None:
        if not space_id or not employee_id:
            raise RuntimeContractError(
                "space_missing",
                "host callback dispatcher requires space_id and employee_id")
        self.space_id = space_id
        self.employee_id = employee_id
        self._handlers = dict(handlers or {})
        self._audit = audit

    def _refuse(self, req_id: Any, kind: Any, reason: str,
                message: str) -> dict[str, Any]:
        if self._audit is not None:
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
        except RuntimeContractError as exc:
            return self._refuse(req_id, kind, exc.reason, str(exc))
        for field in ("space_id", "delegate_space_id", "target_space_id"):
            claimed = payload.get(field)
            if claimed is not None and claimed != self.space_id:
                return self._refuse(
                    req_id, kind, "cross_space",
                    f"payload {field} does not match run space")
        if kind == "tool.execute":
            category = payload.get("category")
            if isinstance(category, str) and category in _SENSITIVE:
                if not payload.get("approval_id"):
                    return self._refuse(
                        req_id, kind, "approval_required",
                        f"sensitive category {category} needs a prior "
                        "approval decision")
                approver = payload.get("approver_id")
                if not approver or approver == self.employee_id:
                    return self._refuse(
                        req_id, kind, "self_approve_forbidden",
                        "a bot cannot approve its own sensitive action")
        handler = self._handlers.get(kind)
        if handler is None:
            return self._refuse(req_id, kind, "handler_unwired",
                                f"host handler for {kind} not installed; "
                                "refusing instead of faking")
        try:
            result = handler({"space_id": self.space_id,
                              "employee_id": self.employee_id,
                              "payload": payload})
        except Exception:  # sanitised: never echo payload/secret values
            return self._refuse(req_id, kind, "handler_error",
                                f"host handler for {kind} failed")
        return {"type": "host.response", "id": req_id, "ok": True,
                "result": result}
