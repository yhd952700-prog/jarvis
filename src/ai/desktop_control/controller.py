"""DesktopController: platform-independent control plane.

Guarantees (each covered by tests):
- Shared-desktop serialisation: one holder at a time (non-blocking acquire; second task -> LockBusyError).
- Pause semantics: pause() stops further actions; NEVER auto-resumes (no timers/retries); resume() is explicit only.
- Verify-after-step: every important step reads back state (cursor pos / screenshot hash / page url+title /
  element state); mismatch -> VerificationFailedError and the controller pauses itself (fail-closed stop).
- Approval & audit: actions pass an approval gate aligned with host_command's approval/allowlist facility
  (inject `approver(kind, params)->bool` and/or `allowed_kinds`; default for APPROVAL_REQUIRED_KINDS with no
  approver is DENY). Every action + verification outcome is appended to the audit log (and optional sink).
- Record hook (TEACH contract): record_hook(event) with event={kind, params, ts} -- see models.py.
- Hard rules: captcha/login-wall -> BlockedError + self-pause; no bypass code exists in this package.
"""
from __future__ import annotations
import hashlib
import threading
import time
from contextlib import contextmanager
from typing import Any, Callable, Dict, Optional
from src.computer import guard
from .backend import BrowserBackend, DesktopBackend
from .models import (RECORD_KINDS, ActionResult, AuditEntry, BlockedError,
                     DesktopPausedError, LockBusyError,
                     VerificationFailedError, make_record_event)


class DesktopController:
    def __init__(self, desktop: Optional[DesktopBackend] = None,
                 browser: Optional[BrowserBackend] = None, *, actor: str = "",
                 approver: Optional[Callable[[str, Dict[str, Any]], bool]] = None,
                 allowed_kinds: Optional[set] = None,
                 record_hook: Optional[Callable[[Dict[str, Any]], None]] = None,
                 audit_sink: Optional[Callable[[AuditEntry], None]] = None,
                 cross_lock=None):
        # 平台 seam 契约（backend.py 的 Protocol）在此真接线：注入的后端
        # 必须实现协议全集，不合契约当场拒绝，不许鸭子类型蒙混。
        if desktop is not None and not isinstance(desktop, DesktopBackend):
            raise TypeError("desktop backend does not implement DesktopBackend protocol")
        if browser is not None and not isinstance(browser, BrowserBackend):
            raise TypeError("browser backend does not implement BrowserBackend protocol")
        self._desktop, self._browser = desktop, browser
        self.actor, self._approver, self._allowed = actor, approver, allowed_kinds
        self._record_hook, self._audit_sink = record_hook, audit_sink
        self.audit: list = []
        self._cross_lock = cross_lock  # optional DesktopCrossProcessLock (S3-4)
        self._lock = threading.Lock()
        self._holder: Optional[str] = None
        self._paused = False
        self._pause_reason = ""

    # ---- serialisation ----
    @contextmanager
    def acquire(self, task_id: str):
        if not self._lock.acquire(blocking=False):
            raise LockBusyError(f"desktop held by {self._holder!r}; task {task_id!r} refused (no concurrent control)")
        self._holder = task_id
        cross_acquired = False
        try:
            if self._cross_lock is not None:
                # Cross-process layer (S3-4): a second gateway process is
                # refused here even though its in-process lock is free.
                self._cross_lock.acquire(task_id, actor=self.actor)
                cross_acquired = True
            yield self
        finally:
            if cross_acquired:
                try:
                    self._cross_lock.release()
                except Exception:
                    pass
            self._holder = None
            self._lock.release()

    @property
    def holder(self):
        return self._holder

    # ---- pause semantics (explicit resume only; no auto-resume path exists) ----
    def pause(self, reason: str = "manual"):
        self._paused, self._pause_reason = True, reason

    def resume(self):
        self._paused, self._pause_reason = False, ""  # ONLY explicit call clears pause

    @property
    def paused(self):
        return self._paused

    # ---- internals ----
    def _gate(self, kind, params):
        if self._paused:
            raise DesktopPausedError(f"paused ({self._pause_reason}); explicit resume() required")
        if kind in guard.APPROVAL_REQUIRED_KINDS:
            if self._approver is not None:
                if not self._approver(kind, params):
                    self._log(kind, params, False, False, "approval_denied")
                    raise BlockedError("approval_denied", kind)
            elif self._allowed is not None:
                if kind not in self._allowed:
                    self._log(kind, params, False, False, "not_allowlisted")
                    raise BlockedError("not_allowlisted", kind)
            else:
                self._log(kind, params, False, False, "approval_required_no_approver")
                raise BlockedError("approval_required_no_approver", kind)

    def _log(self, kind, params, ok, verified, error=None):
        e = AuditEntry(kind=kind, params=dict(params), ok=ok, verified=verified, error=error, actor=self.actor)
        self.audit.append(e)
        if self._audit_sink:
            try:
                self._audit_sink(e)
            except Exception:
                pass

    def _emit(self, kind, params):
        # Teach 录制契约只收 RECORD_KINDS 动作；screenshot 等只读
        # 观察仍进 audit，但绝不喂录制器（否则 make_record_event
        # 断言会把一次成功的截图打成 500）。
        if self._record_hook and kind in RECORD_KINDS:
            self._record_hook(make_record_event(kind, params))

    def _fail_verify(self, kind, params, msg):
        self._log(kind, params, False, False, msg)
        self.pause(f"verification_failed: {msg}")
        raise VerificationFailedError(msg)

    def _done(self, kind, params, detail=None):
        self._log(kind, params, True, True)
        self._emit(kind, params)
        return ActionResult(kind=kind, ok=True, verified=True, detail=detail or {})

    # ---- backend identity (H1: UI must know real vs fake, never guess) ----
    @property
    def desktop_backend_name(self) -> str:
        return type(self._desktop).__name__ if self._desktop is not None else ""

    @property
    def browser_backend_name(self) -> str:
        return type(self._browser).__name__ if self._browser is not None else ""

    @property
    def desktop_backend_real(self) -> bool:
        # Explicit attribute, never class-name guessing: unknown/fake
        # backends are not real (fail-closed for screen rendering).
        return bool(getattr(self._desktop, "is_real_backend", False))

    @property
    def browser_backend_real(self) -> bool:
        return bool(getattr(self._browser, "is_real_backend", False))

    def capture_frame(self) -> bytes:
        """Raw screenshot bytes for the owner screen view (H1).

        Same pause gate + audit record as capture_screenshot; the caller
        (service) decides whether the bytes are a real image worth
        showing -- a fake backend's frame must never be rendered as a
        screen."""
        self._gate("wait", {})
        data = self._desktop.screenshot()
        self._log("screenshot", {}, True, True)
        return bytes(data or b"")

    # ---- desktop actions ----
    def capture_screenshot(self) -> ActionResult:
        self._gate("wait", {})  # screenshot is read-only; gated only by pause
        data = self._desktop.screenshot()
        # 371 retest: a screenshot used to return ActionResult(kind="wait")
        # without logging anything, so the session audit trail had no
        # record of the read. Log it as its own kind via _done.
        return self._done("screenshot", {},
                          {"sha256": hashlib.sha256(data).hexdigest(),
                           "bytes": len(data)})

    def mouse_move(self, x, y):
        p = {"x": int(x), "y": int(y)}
        self._gate("mouse_move", p)
        self._desktop.mouse_move(x, y)
        if tuple(self._desktop.mouse_position()) != (int(x), int(y)):
            self._fail_verify("mouse_move", p, f"cursor at {self._desktop.mouse_position()} != {(x, y)}")
        return self._done("mouse_move", p)

    def mouse_click(self, x, y, button="left"):
        p = {"x": int(x), "y": int(y), "button": button}
        self._gate("mouse_click", p)
        before = hashlib.sha256(self._desktop.screenshot()).hexdigest()
        self._desktop.mouse_click(x, y, button)
        if tuple(self._desktop.mouse_position()) != (int(x), int(y)):
            self._fail_verify("mouse_click", p, "cursor position mismatch after click")
        after = hashlib.sha256(self._desktop.screenshot()).hexdigest()
        return self._done("mouse_click", p, {"screenshot_before": before, "screenshot_after": after})

    def mouse_scroll(self, dx, dy):
        p = {"dx": int(dx), "dy": int(dy)}
        self._gate("scroll", p)
        self._desktop.mouse_scroll(dx, dy)
        return self._done("scroll", p)

    def key_press(self, keys):
        p = {"keys": list(keys)}
        self._gate("key_press", p)
        self._desktop.key_press(list(keys))
        return self._done("key_press", p)

    def key_text(self, text):
        p = {"text": text}
        self._gate("key_text", p)
        self._desktop.key_text(text)
        return self._done("key_text", p)

    def wait(self, seconds: float):
        p = {"seconds": float(seconds)}
        self._gate("wait", p)
        time.sleep(float(seconds))
        return self._done("wait", p)

    # ---- browser actions (via BrowserBackend = Playwright; never via simulated mouse on browser UI) ----
    def browser_navigate(self, url):
        p = {"url": url}
        self._gate("browser_navigate", p)
        try:
            guard.check_url(url)
        except BlockedError as e:
            self.pause(e.reason)
            self._log("browser_navigate", p, False, False, e.reason)
            raise
        self._browser.navigate(url)
        st = self._browser.state()
        try:
            guard.check_page_state(st)
        except BlockedError as e:
            self.pause(e.reason)
            self._log("browser_navigate", p, False, False, e.reason)
            raise
        if st.get("url") != url:
            self._fail_verify("browser_navigate", p, f"url {st.get('url')!r} != {url!r}")
        return self._done("browser_navigate", p, {"url": st.get("url"), "title": st.get("title")})

    def browser_click(self, selector):
        p = {"selector": selector}
        self._gate("browser_click", p)
        self._browser.click(selector)
        st = self._browser.state()
        el = (st.get("elements") or {}).get(selector)
        if el is not None and not el.get("clicked"):
            self._fail_verify("browser_click", p, "element not marked clicked")
        return self._done("browser_click", p, {"url": st.get("url")})

    def browser_type(self, selector, text):
        p = {"selector": selector, "text": text}
        self._gate("browser_type", p)
        self._browser.type_text(selector, text)
        st = self._browser.state()
        el = (st.get("elements") or {}).get(selector)
        if el is not None and el.get("value") != text:
            self._fail_verify("browser_type", p, "element value mismatch")
        return self._done("browser_type", p)

    def browser_state(self) -> Dict[str, Any]:
        st = self._browser.state()
        guard.check_page_state(st)
        return st
