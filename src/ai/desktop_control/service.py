"""Product-facing session service for desktop_control (S3-4 EXEC wiring).

S3-2 shipped desktop_control as a library (controller + backends + tests).
This service is the owner-callable product surface used by BOTH the
gateway router (src/gateway/desktop_control.py) and the chat tools
(kernel_tools): one service, one session table, no second implementation.

Session lifecycle (complete, no hidden states):
    start_session -> active --pause()--> paused --resume()--> active
    active/paused --close()--> closed (locks released, audit retained)
    approval-required action -> pending_approval (nothing executed)
    --owner decides in the EXISTING approvals face--> execute(approval_id)
Pause NEVER auto-resumes: no timers, no retries; resume() is explicit only.

Approval (no second approval state):
* Approval-required kinds (guard.APPROVAL_REQUIRED_KINDS) are NOT executed
  on request. The service creates ONE record through the canonical
  WorkflowStore.create_approval (kind="desktop_control", run_id="",
  ref_id=session_id) -- the same workflow_approvals table the approvals
  centre, action cards and phone push already use, so the pending item
  shows up in the existing pending-approval face with no new UI.
* The decision itself is made ONLY through
  WorkflowRuntime.apply_approval_decision (via POST /v1/approvals/{id}/
  approve|reject). This service never decides; it only re-reads the
  decided record. An approved id executes exactly once (consumed set);
  rejected/expired/unknown ids never execute. Fail-closed: with no
  workflow store configured, approval-required kinds are DENIED by the
  controller's default gate, exactly as in S3-2.

Computer lease + per-Space desktop switch (backend-five batch 3):
* Local desktop control is OFF by default and enabled per Space in
  the single ComputerLease registry (src/computer/lease.py).
  start_session requires space_id (+company_id, defaulting to the
  space) and acquires a lease there; missing space, a Space that
  has not opted in, an expired lease, or a cross-Space session all
  fail closed.  Every execute re-asserts the lease.  Purchase /
  login-fill / sudo / host-access kinds are always-ask (registered
  in src.computer.guard) and go through the same approval centre;
  they are never automated.

Whitelist checkpoint (GOV B3 seam):
* TOOL_CATEGORY = "电脑操控" (high-risk), TOOL_NAME = "control_desktop".
* Every session start and every action re-checks the injectable
  whitelist_check(bot_key, tool_name) -> bool. The DEFAULT implementation
  denies everything: a bot that has not been granted the category in the
  whitelist cannot use desktop control at all. The GOV line's B3
  whitelist data plane is wired onto this checkpoint at merge time by
  the coordinator (see LINE-REPORT for the exact seam).
"""
from __future__ import annotations

import threading
import time
import uuid
from contextlib import ExitStack
from typing import Any, Callable, Dict, Optional

from src.common.singleton import LazySingleton
from src.common.workflow_store_lazy import WorkflowStoreLazyMixin
from src.computer import guard
from src.computer.lease import LeaseError
from .controller import DesktopController
from .cross_process_lock import DesktopCrossProcessLock
from .models import BlockedError, DesktopPausedError

#: Param keys that name a forbidden surface (physical-input mode,
#: MCP exposure, clipboard, sandbox provider, script/eval, forced
#: close).  Rejected at the service boundary for every kind instead
#: of being silently ignored while the action runs.
FORBIDDEN_PARAM_KEYS = frozenset({
    "headed", "mcp", "clipboard", "sandbox", "eval", "force",
    "script", "physical", "physical_input",
})


def _forbidden_param_key(params: Dict[str, Any]) -> str:
    """First forbidden param key, normalised (case/space/dashes)
    and searched recursively through nested dicts/lists."""
    stack: list = [params]
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            for key, value in node.items():
                normalized = str(key).strip().lower().lstrip("-")
                if normalized in FORBIDDEN_PARAM_KEYS:
                    return normalized
                stack.append(value)
        elif isinstance(node, (list, tuple)):
            stack.extend(node)
    return ""


def _params_fingerprint(kind: str, params: Dict[str, Any]) -> str:
    import hashlib
    import json

    canonical = json.dumps({"kind": kind, "params": params},
                           sort_keys=True, ensure_ascii=False,
                           default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


#: High-risk tool category label (GOV B3 whitelist category name).
TOOL_CATEGORY = "电脑操控"
#: tool_name passed to whitelist_check(bot_key, tool_name).
TOOL_NAME = "control_desktop"
#: workflow_approvals kind for desktop-control approval records.
APPROVAL_KIND = "desktop_control"

WhitelistCheck = Callable[[str, str], bool]


def deny_all_whitelist(bot_key: str, tool_name: str) -> bool:
    """Default whitelist: nothing is granted until B3 data says so."""
    return False


class SpaceDesktopDisabledError(PermissionError):
    """Local desktop control is off for this Space (default off), or
    the session lease is expired / foreign.  ``reason`` is the
    registry's machine-readable denial."""

    def __init__(self, reason: str, message: str = ""):
        self.reason = reason
        super().__init__(message or reason)


class WhitelistDeniedError(PermissionError):
    """Bot is not granted the 电脑操控 category in the whitelist."""


class SessionNotFoundError(KeyError):
    pass


class SessionClosedError(RuntimeError):
    pass


def _default_backends():
    """Default backends from the single Computer authority factory.

    win32: real Windows + real browser. Elsewhere fail-closed
    (ComputerBackendUnavailable) -- fake is test-injection only via
    backend_factory, never a production fallback.
    """
    from src.computer.backends import default_desktop_backends

    return default_desktop_backends()


class DesktopSessionService(WorkflowStoreLazyMixin):
    def __init__(
        self,
        *,
        whitelist_check: Optional[WhitelistCheck] = None,
        workflow_store: Optional[Any] = None,
        backend_factory: Optional[Callable[[], Any]] = None,
        lock_root: Optional[Any] = None,
        approval_timeout_seconds: int = 1800,
        computer_registry: Optional[Any] = None,
        teach_record_hook_factory: Optional[
            Callable[[str], Optional[Callable[[Dict[str, Any]], Any]]]] = None,
    ) -> None:
        self._whitelist_check: WhitelistCheck = whitelist_check or deny_all_whitelist
        self._workflow_store = workflow_store
        self._backend_factory = backend_factory or _default_backends
        self._lock_root = lock_root
        self._approval_timeout = int(approval_timeout_seconds)
        self._computer_registry = computer_registry
        # fe30/console Teach 钩子接线：factory(owner_account_id) ->
        # record_hook 或 None。默认惰性走 TeachService 按 owner 查
        # 进行中录制；注入点供测试/真机输入源替换，不造第二通道。
        self._teach_hook_factory = teach_record_hook_factory
        self._sessions: Dict[str, Dict[str, Any]] = {}
        self._consumed_approvals: set = set()
        # approval_id -> (session_id, kind, params fingerprint).
        # An approval is bound to the exact action proposed; a
        # different kind/params (or an approval this process never
        # proposed, e.g. after restart) fails closed.
        self._approval_bindings: Dict[str, Any] = {}
        self._guard = threading.RLock()

    # -- whitelist seam -------------------------------------------------
    def set_whitelist_check(self, check: WhitelistCheck) -> None:
        """Merge-time seam for the GOV B3 whitelist data plane."""
        self._whitelist_check = check

    def _check_whitelist(self, bot_key: str) -> None:
        try:
            allowed = bool(self._whitelist_check(str(bot_key or ""), TOOL_NAME))
        except Exception:
            allowed = False  # a broken whitelist check is a DENY, never a pass
        if not allowed:
            raise WhitelistDeniedError(
                f"bot {bot_key!r} is not granted the {TOOL_CATEGORY} category "
                f"(tool {TOOL_NAME!r}); whitelist default is deny"
            )

    # -- computer lease registry (single authority) -------------------
    def _registry(self):
        if self._computer_registry is None:
            from src.computer.lease import get_default_registry

            self._computer_registry = get_default_registry()
        return self._computer_registry

    def _assert_lease(self, sess: Dict[str, Any]) -> None:
        try:
            # Fence (epoch) pinned at session start: if the lease
            # was re-acquired since (fence bumped), this stale
            # session/proposal must not act on the new lease.
            self._registry().assert_action_allowed(
                sess["computer_id"], space_id=sess["space_id"],
                bot_id=sess["bot_key"] or sess["actor"],
                fence=sess.get("lease_fence"))
        except LeaseError as exc:
            raise SpaceDesktopDisabledError(exc.reason, str(exc)) from exc

    def _teach_record_hook(self, owner_account_id: str):
        """owner 归属会话的 Teach record_hook；无 owner 不喂（隐私 fail-closed）。"""
        owner = str(owner_account_id or "").strip()
        if not owner:
            return None
        if self._teach_hook_factory is not None:
            return self._teach_hook_factory(owner)
        try:
            from src.tasks.teach import TeachService

            return TeachService().record_hook_for_owner(owner)
        except Exception:  # noqa: BLE001 - Teach 不可用不拖垮桌面会话
            return None

    # -- lifecycle --------------------------------------------------------
    def start_session(self, *, bot_key: str = "", actor: str = "",
                      owner_account_id: str = "", space_id: str = "",
                      company_id: str = "") -> Dict[str, Any]:
        self._check_whitelist(bot_key)
        # Per-Space desktop switch + lease (default off, fail-closed).
        space = str(space_id or "").strip()
        bot = str(bot_key or actor or "").strip()
        try:
            lease = self._registry().acquire(
                company_id=str(company_id or space), space_id=space,
                bot_id=bot, backend_kind="local")
        except LeaseError as exc:
            raise SpaceDesktopDisabledError(exc.reason, str(exc)) from exc
        session_id = "dcs_" + uuid.uuid4().hex[:12]
        desktop, browser = self._backend_factory()
        cross = DesktopCrossProcessLock(self._lock_root) if self._lock_root is not None \
            else DesktopCrossProcessLock()
        teach_hook = self._teach_record_hook(owner_account_id)
        controller = DesktopController(
            desktop, browser, actor=actor or bot_key, cross_lock=cross,
            record_hook=teach_hook,
        )
        stack = ExitStack()
        # Serial + cross-process acquire for the WHOLE session: a second
        # session (any process) is refused with LockBusyError right here.
        try:
            stack.enter_context(controller.acquire(session_id))
        except Exception:
            try:
                self._registry().release(
                    lease.computer_id, space_id=space, bot_id=bot)
            except Exception:  # noqa: BLE001 - lease expiry is the backstop
                pass
            raise
        with self._guard:
            self._sessions[session_id] = {
                "session_id": session_id, "bot_key": str(bot_key or ""),
                "space_id": space, "company_id": lease.company_id,
                "computer_id": lease.computer_id,
                "lease_fence": getattr(lease, "fence", None),
                "actor": str(actor or ""), "owner_account_id": str(owner_account_id or ""),
                "status": "active", "created_at": time.time(),
                "controller": controller, "stack": stack,
                "pending_approval_id": "",
                "teach_hook_wired": teach_hook is not None,
            }
        return self.session_status(session_id)

    def _session(self, session_id: str) -> Dict[str, Any]:
        sess = self._sessions.get(str(session_id))
        if sess is None:
            raise SessionNotFoundError(f"desktop session not found: {session_id}")
        return sess

    def session_status(self, session_id: str) -> Dict[str, Any]:
        sess = self._session(session_id)
        ctl: DesktopController = sess["controller"]
        return {
            "session_id": sess["session_id"], "bot_key": sess["bot_key"],
            "actor": sess["actor"], "owner_account_id": sess["owner_account_id"],
            "status": sess["status"], "paused": bool(ctl.paused),
            "pause_origin": ctl.pause_origin,
            "pause_reason": ctl.pause_reason,
            "space_id": sess.get("space_id", ""),
            "company_id": sess.get("company_id", ""),
            "computer_id": sess.get("computer_id", ""),
            "holder": ctl.holder, "created_at": sess["created_at"],
            "pending_approval_id": sess["pending_approval_id"] or None,
            "tool_category": TOOL_CATEGORY, "tool_name": TOOL_NAME,
            # H1: backend identity so the console can label real vs fake
            # instead of implying a live screen that does not exist.
            "desktop_backend": ctl.desktop_backend_name,
            "desktop_backend_real": ctl.desktop_backend_real,
            "browser_backend": ctl.browser_backend_name,
            "browser_backend_real": ctl.browser_backend_real,
            # 诚实状态：钩子已接线 != 正在录制（无进行中 Teach
            # 录制时事件如实丢弃）；真机输入钩子仍待真机。
            "teach_hook_wired": bool(sess.get("teach_hook_wired")),
        }

    def screen_frame(self, session_id: str) -> Dict[str, Any]:
        """One real screen frame for the owner console (H1).

        Returns {available, media_type, data, sha256} only when the
        backend produced actual image bytes; a fake/non-image frame is
        reported unavailable with the reason -- never rendered."""
        sess = self._session(session_id)
        if sess["status"] == "closed":
            raise SessionClosedError(f"session closed: {session_id}")
        self._check_whitelist(sess["bot_key"])
        # Observation is Space-scoped too: a disabled Space, expired
        # lease or stale fence must not keep yielding screen frames.
        self._assert_lease(sess)
        ctl: DesktopController = sess["controller"]
        if not ctl.desktop_backend_real:
            return {"available": False,
                    "reason": (f"桌面后端 {ctl.desktop_backend_name or '未配置'} "
                               "不是真机画面后端（本机无真桌面捕获），不显示假画面"),
                    "desktop_backend": ctl.desktop_backend_name}
        data = ctl.capture_frame()
        media = _image_media_type(data)
        if media is None:
            return {"available": False,
                    "reason": "桌面后端返回的帧不是可显示的图片字节，不显示假画面",
                    "desktop_backend": ctl.desktop_backend_name}
        import hashlib

        return {"available": True, "media_type": media, "data": data,
                "sha256": hashlib.sha256(data).hexdigest(),
                "desktop_backend": ctl.desktop_backend_name}

    def list_sessions(self, space_id: str = "") -> list:
        with self._guard:
            return [self.session_status(sid) for sid, sess
                    in list(self._sessions.items())
                    if not space_id or sess.get("space_id") == space_id]

    def pause_session(self, session_id: str, reason: str = "manual",
                      origin: str = "manual") -> Dict[str, Any]:
        sess = self._session(session_id)
        if sess["status"] == "closed":
            raise SessionClosedError(f"session closed: {session_id}")
        sess["controller"].pause(reason or "manual", origin=origin)
        sess["status"] = "paused"
        return self.session_status(session_id)

    def resume_session(self, session_id: str, *,
                       by_owner: bool = False) -> Dict[str, Any]:
        """Explicit resume ONLY -- no code path calls this automatically.

        A bot/remote resume (by_owner=False) cannot clear an
        owner/takeover/safety pause, and no resume here can clear a
        physical pause (controller enforces both)."""
        sess = self._session(session_id)
        if sess["status"] == "closed":
            raise SessionClosedError(f"session closed: {session_id}")
        sess["controller"].resume(by_owner=by_owner)
        if sess["status"] == "paused":
            sess["status"] = "active"
        return self.session_status(session_id)

    def close_session(self, session_id: str) -> Dict[str, Any]:
        sess = self._session(session_id)
        if sess["status"] == "closed":
            return self.session_status(session_id)
        sess["status"] = "closed"
        try:
            self._registry().release(
                sess["computer_id"], space_id=sess["space_id"],
                bot_id=sess["bot_key"] or sess["actor"])
        except Exception:  # noqa: BLE001 - expiry is the backstop
            pass
        try:
            sess["stack"].close()  # releases in-process + cross-process locks
        finally:
            sess["stack"] = ExitStack()
        return self.session_status(session_id)

    def audit(self, session_id: str) -> list:
        sess = self._session(session_id)
        return [
            {"kind": e.kind, "params": dict(e.params), "ok": e.ok,
             "verified": e.verified, "error": e.error, "actor": e.actor, "ts": e.ts}
            for e in sess["controller"].audit
        ]

    # -- actions ----------------------------------------------------------
    _DISPATCH = {
        "mouse_move": lambda c, p: c.mouse_move(p["x"], p["y"]),
        "mouse_click": lambda c, p: c.mouse_click(
            p["x"], p["y"], p.get("button", "left"),
            expected_observation=p.get("expected_observation"),
            expected_element=p.get("expected_element")),
        "mouse_scroll": lambda c, p: c.mouse_scroll(p.get("dx", 0), p.get("dy", 0)),
        "scroll": lambda c, p: c.mouse_scroll(p.get("dx", 0), p.get("dy", 0)),
        "key_press": lambda c, p: c.key_press(list(p.get("keys") or [])),
        "key_text": lambda c, p: c.key_text(str(p.get("text") or "")),
        "wait": lambda c, p: c.wait(float(p.get("seconds") or 0)),
        "screenshot": lambda c, p: c.capture_screenshot(),
        "browser_navigate": lambda c, p: c.browser_navigate(str(p.get("url") or "")),
        "browser_click": lambda c, p: c.browser_click(str(p.get("selector") or "")),
        "browser_type": lambda c, p: c.browser_type(str(p.get("selector") or ""), str(p.get("text") or "")),
        "browser_state": lambda c, p: _browser_state_result(c),
    }

    def execute(self, session_id: str, kind: str, params: Optional[Dict[str, Any]] = None,
                *, approval_id: str = "", space_id: str = "",
                bot_key: str = "") -> Dict[str, Any]:
        sess = self._session(session_id)
        if sess["status"] == "closed":
            raise SessionClosedError(f"session closed: {session_id}")
        # Caller-asserted Space/Bot, when supplied, must match the
        # session's own Space/Bot: a session minted in Space A is
        # not usable as Space B's computer.
        if space_id and str(space_id) != sess.get("space_id", ""):
            raise BlockedError("cross_space_session", str(kind or ""))
        if bot_key and str(bot_key) != sess.get("bot_key", ""):
            raise BlockedError("cross_bot_session", str(kind or ""))
        self._check_whitelist(sess["bot_key"])
        self._assert_lease(sess)
        kind = str(kind or "").strip().lower()
        params = dict(params or {})
        forbidden = _forbidden_param_key(params)
        if forbidden:
            raise BlockedError(f"forbidden_param:{forbidden}", kind)
        if guard.is_always_ask(kind):
            # Purchase / login-fill / sudo / host access: always-ask
            # semantics are registered, execution is never automated.
            raise BlockedError("always_ask_not_automated", kind)
        fn = self._DISPATCH.get(kind)
        if fn is None:
            raise ValueError(f"unknown desktop action kind: {kind!r}")
        if kind == "mouse_click":
            # Verify-before-click: no observation token, no approval
            # request and no execution -- observe (screenshot) first.
            token = params.get("expected_observation")
            if not isinstance(token, dict) or not token.get("sha256") \
                    or token.get("epoch") is None:
                raise BlockedError(
                    "observation_required",
                    "mouse_click requires expected_observation "
                    "{epoch, sha256} from a fresh screenshot")
        ctl: DesktopController = sess["controller"]

        if guard.requires_approval(kind, params):
            if not approval_id:
                return self._request_approval(sess, kind, params)
            if ctl.paused:
                # Do not burn the one-shot approval on a paused
                # session; it stays usable after a legitimate resume.
                raise DesktopPausedError(
                    f"paused ({ctl.pause_origin}: {ctl.pause_reason}); "
                    "explicit resume required")
            # Verify + consume atomically BEFORE executing: marking
            # consumed only after fn() let concurrent callers with
            # the same approval_id all execute (probe: 3 of 4 ran).
            with self._guard:
                self._verify_approved(sess, approval_id, kind, params)
                self._consumed_approvals.add(str(approval_id))
                self._approval_bindings.pop(str(approval_id), None)
            # One-shot execution: swap in an approver that approves THIS
            # action only (the canonical decision already happened in the
            # workflow approvals face), then restore fail-closed default.
            original = ctl._approver
            ctl._approver = lambda k, p: True
            try:
                result = fn(ctl, params)
            finally:
                ctl._approver = original
            if sess["pending_approval_id"] == str(approval_id):
                sess["pending_approval_id"] = ""
                if sess["status"] == "awaiting_approval":
                    sess["status"] = "active"
            return {"status": "executed", "approval_id": str(approval_id),
                    "result": _result_dict(result)}

        result = fn(ctl, params)
        return {"status": "executed", "result": _result_dict(result)}

    def _request_approval(self, sess: Dict[str, Any], kind: str,
                          params: Dict[str, Any]) -> Dict[str, Any]:
        store = self._store()
        if store is None:
            # Fail-closed: no canonical approval face wired -> let the
            # controller's default gate DENY (raises BlockedError).
            return self._deny_via_controller(sess, kind, params)
        operation = _approval_operation(kind, params)
        approval = store.create_approval(
            run_id="", step_id="", node_id="", def_id="desktop_control",
            title=f"电脑操控审批（{TOOL_CATEGORY}）",
            operation=operation,
            reason="电脑操控属高危动作，未经机主在待批面批准不得执行；超时默认失效。",
            approvers=[sess["owner_account_id"]] if sess["owner_account_id"] else [],
            submitted_by=sess["actor"] or sess["bot_key"],
            owner_account_id=sess["owner_account_id"],
            timeout_seconds=self._approval_timeout,
            kind=APPROVAL_KIND, ref_id=sess["session_id"],
            proposer=sess["bot_key"], action_text=operation,
            space_id=sess.get("space_id", ""),
            agent_id=sess.get("bot_key", ""),
        )
        with self._guard:
            self._approval_bindings[str(approval["approval_id"])] = (
                sess["session_id"], kind,
                _params_fingerprint(kind, params))
        sess["pending_approval_id"] = str(approval["approval_id"])
        sess["status"] = "awaiting_approval"
        return {"status": "pending_approval", "approval_id": approval["approval_id"],
                "kind": kind, "session_id": sess["session_id"],
                "message": "已在既有待批面建单，机主批准后凭 approval_id 执行一次；未批不执行。"}

    def _deny_via_controller(self, sess, kind, params):
        fn = self._DISPATCH[kind]
        return fn(sess["controller"], params)  # raises BlockedError (default DENY)

    def _verify_approved(self, sess: Dict[str, Any], approval_id: str,
                         kind: str, params: Dict[str, Any]) -> None:
        store = self._store()
        if store is None:
            raise BlockedError("approval_required_no_approver", kind)
        if str(approval_id) in self._consumed_approvals:
            raise BlockedError("approval_already_consumed", kind)
        approval = store.get_approval(str(approval_id))
        if approval is None:
            raise BlockedError("approval_not_found", kind)
        if str(approval.get("kind") or "") != APPROVAL_KIND or \
                str(approval.get("ref_id") or "") != sess["session_id"]:
            raise BlockedError("approval_not_for_this_session", kind)
        approval_space = str(approval.get("space_id") or "")
        if approval_space and approval_space != sess.get("space_id", ""):
            raise BlockedError("approval_cross_space", kind)
        # The approval must be for THIS exact action: same session,
        # same kind, same params fingerprint as proposed.  Approving
        # a click at (5,6) never authorises (999,999) or a navigate.
        # This fingerprint registry is the SOLE approval-binding
        # authority (A/B merge): it hashes the full kind+params --
        # coordinates AND observation token included -- with no
        # truncation, and an approval this process never proposed
        # (e.g. after a restart, when the consumed-set is also gone)
        # fails closed instead of replaying.  The stored operation
        # text is owner-facing display only, never re-compared as a
        # second binding (its 500-char display truncation would
        # leave a long-params tail unbound).
        binding = self._approval_bindings.get(str(approval_id))
        if binding != (sess["session_id"], kind,
                       _params_fingerprint(kind, params)):
            raise BlockedError("approval_action_mismatch", kind)
        if str(approval.get("status") or "") != "approved":
            raise BlockedError(f"approval_not_approved:{approval.get('status')}", kind)
        # Approved-but-stale proposals expire: the decision window
        # (expires_at) bounds execution too, not just deciding.
        expires_at = approval.get("expires_at")
        if expires_at is not None and float(expires_at) <= time.time():
            raise BlockedError("approval_expired", kind)


def _approval_operation(kind: str, params: Dict[str, Any]) -> str:
    """Owner-facing approval text for kind+params (sorted keys, so
    dict order never matters).  Display only: the binding authority
    is the _params_fingerprint registry checked in _verify_approved,
    which covers the full untruncated params."""
    import json

    return (f"电脑操控动作 {kind}："
            f"{json.dumps(params, ensure_ascii=False, sort_keys=True)[:500]}")


def _image_media_type(data: bytes) -> Optional[str]:
    """Real image bytes (PNG/JPEG/BMP/GIF/WebP) media type; else None.

    Format identification is the Pillow sole authority
    (src/common/image_format.py probe_image); forged/truncated
    headers are rejected, never rendered as a fake frame.
    """
    from src.common.image_format import probe_image

    probe = probe_image(data, allowed_formats={"PNG", "JPEG", "BMP", "GIF", "WEBP"})
    return probe.media_type if probe is not None else None


def _browser_state_result(controller: DesktopController) -> Any:
    st = controller.browser_state()
    from .models import ActionResult

    return ActionResult(kind="wait", ok=True, verified=True, detail=dict(st))


def _result_dict(result: Any) -> Dict[str, Any]:
    return {"kind": result.kind, "ok": bool(result.ok),
            "verified": bool(result.verified), "detail": dict(result.detail or {})}


def _make_default_service() -> DesktopSessionService:
    service = DesktopSessionService()
    try:
        from src.ai.governance_control import (
            is_tool_allowed as _gov_is_tool_allowed,
        )

        service.set_whitelist_check(_gov_is_tool_allowed)
    except Exception:  # noqa: BLE001 - stay fail-closed deny-all
        pass
    return service


# 进程单例唯一权威 LazySingleton（backend-five18 分片 B）
_default_singleton: LazySingleton[DesktopSessionService] = LazySingleton(
    lambda: _make_default_service())


def get_default_service() -> DesktopSessionService:
    """Process-wide singleton shared by gateway router and chat tools.

    S3-4 merge wiring: the singleton's whitelist seam is bound to the
    GOV B3 data plane (``src.ai.governance_control.is_tool_allowed``),
    so the high-risk 电脑操控 category is granted per-Bot by the Owner
    only. If the governance module cannot be imported the service
    keeps its fail-closed deny-all default."""
    return _default_singleton.get()


def reset_default_service() -> None:
    _default_singleton.reset()


__all__ = [
    "APPROVAL_KIND", "TOOL_CATEGORY", "TOOL_NAME", "DesktopSessionService",
    "SessionClosedError", "SessionNotFoundError",
    "SpaceDesktopDisabledError", "WhitelistDeniedError",
    "deny_all_whitelist", "get_default_service", "reset_default_service",
]
