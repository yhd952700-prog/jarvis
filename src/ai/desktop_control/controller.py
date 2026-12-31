"""DesktopController: platform-independent control plane.

Guarantees (each covered by tests):
- Shared-desktop serialisation: one holder at a time (non-blocking acquire; second task -> LockBusyError).
- Pause semantics: pause() stops further actions; NEVER auto-resumes (no timers/retries); resume() is explicit only.
- Verify-after-step: every important step reads back state (cursor pos / screenshot hash / page url+title /
  element state); mismatch -> VerificationFailedError and the controller pauses itself (fail-closed stop).
- Verify-before-click (NOCA gate): a coordinate mouse_click must carry the
  observation token issued by capture_screenshot (epoch + sha256). Immediately
  before clicking the screen is re-observed and compared: missing / superseded
  / expired / forged token, a changed screen, or an expected_element that has
  moved or disappeared all fail closed WITHOUT clicking. One observation
  authorises exactly one click; other mutating actions invalidate it.
- Approval & audit: actions pass an approval gate aligned with host_command's approval/allowlist facility
  (inject `approver(kind, params)->bool` and/or `allowed_kinds`; default for APPROVAL_REQUIRED_KINDS with no
  approver is DENY). Every action + verification outcome is appended to the audit log (and optional sink).
- Record hook (TEACH contract): record_hook(event) with event={kind, params, ts} -- see models.py.
- Hard rules: captcha/login-wall -> BlockedError + self-pause; no bypass code exists in this package.
"""
from __future__ import annotations
import hashlib
import logging
import threading
import time
from contextlib import contextmanager
from typing import Any, Callable, Dict, Optional
from src.common.callback_value import (
    copy_for_hook,
    hook_or_none,
    hook_or_raise,
)
from src.computer import guard
from src.common.clock_value import monotonic_or_none, monotonic_reading
from src.common.interval_value import interval_or_raise
from src.common.owner_value import owner_actor_or_empty, owner_flag
from src.common.screen_value import (
    element_covers,
    element_identity_or_none,
    elements_payload_supported,
    frame_bytes_or_none,
    judged_click_point,
    observation_matches,
    real_backend_flag,
)
from .backend import BrowserBackend, DesktopBackend
from .models import (RECORD_KINDS, DesktopActionResult, DesktopAuditEntry, BlockedError,
                     DesktopPausedError, LockBusyError,
                     VerificationFailedError, make_record_event)

logger = logging.getLogger(__name__)

#: How long a screenshot observation may authorise a coordinate click.
#: Bounds the approval wait too: an older token must be re-observed and
#: re-approved, never clicked on a stale picture of the screen.
CLICK_OBSERVATION_TTL_SECONDS = 120.0


class DesktopController:
    def __init__(self, desktop: Optional[DesktopBackend] = None,
                 browser: Optional[BrowserBackend] = None, *, actor: str = "",
                 approver: Optional[Callable[[str, Dict[str, Any]], bool]] = None,
                 allowed_kinds: Optional[set] = None,
                 record_hook: Optional[Callable[[Dict[str, Any]], None]] = None,
                 audit_sink: Optional[Callable[[DesktopAuditEntry], None]] = None,
                 cross_lock=None,
                 clock: Callable[[], float] = time.monotonic):
        # 平台 seam 契约（backend.py 的 Protocol）在此真接线：注入的后端
        # 必须实现协议全集，不合契约当场拒绝，不许鸭子类型蒙混。
        if desktop is not None and not isinstance(desktop, DesktopBackend):
            raise TypeError("desktop backend does not implement DesktopBackend protocol")
        if browser is not None and not isinstance(browser, BrowserBackend):
            raise TypeError("browser backend does not implement BrowserBackend protocol")
        self._desktop, self._browser = desktop, browser
        self.actor = owner_actor_or_empty(actor)
        # hook-check: garbage hooks refused at construction
        self._approver = hook_or_raise(approver, "approver")
        self._allowed = allowed_kinds
        self._record_hook = hook_or_raise(record_hook, "record_hook")
        self._audit_sink = hook_or_raise(audit_sink, "audit_sink")
        self.audit: list = []
        self._cross_lock = cross_lock  # optional DesktopCrossProcessLock (S3-4)
        self._lock = threading.Lock()
        self._holder: Optional[str] = None
        self._paused = False
        self._pause_reason = ""
        self._pause_origin = ""
        self._clock = clock
        # Latest issued click observation {epoch, sha256, issued_at};
        # only this epoch may authorise a coordinate click.
        self._observation_epoch = 0
        self._observation: Optional[Dict[str, Any]] = None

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
    #: Pause origins a remote/bot resume may NOT clear.  "owner" /
    #: "takeover" (the owner stepped in) and "safety" (captcha /
    #: login wall / verification failure) need an explicit owner
    #: resume; "physical" (local physical stop) cannot be cleared
    #: remotely at all -- only clear_physical_pause(), which no
    #: gateway/chat surface exposes.
    _STICKY_ORIGINS = frozenset({"owner", "takeover", "safety"})
    _PHYSICAL_ORIGIN = "physical"

    def pause(self, reason: str = "manual", origin: str = "manual"):
        # A sticky/physical pause is never downgraded by a later
        # weaker pause call.
        # Garbage origin fails closed as sticky safety pause; only
        # known vocabulary keeps its (possibly weaker) meaning.
        if isinstance(origin, str) and origin.strip().lower() in (
                "manual", "owner", "takeover", "safety", "physical"):
            new_origin = origin.strip().lower()
        elif origin is None or origin == "":
            new_origin = "manual"
        else:
            new_origin = "safety"
        if self._paused and self._pause_origin == self._PHYSICAL_ORIGIN:
            return
        if (self._paused and self._pause_origin in self._STICKY_ORIGINS
                and new_origin not in self._STICKY_ORIGINS
                and new_origin != self._PHYSICAL_ORIGIN):
            return
        self._paused = True
        self._pause_reason = owner_actor_or_empty(reason, max_len=500) or "manual"
        self._pause_origin = new_origin

    def resume(self, *, by_owner: bool = False):
        if not self._paused:
            return
        if self._pause_origin == self._PHYSICAL_ORIGIN:
            raise DesktopPausedError(
                "physical pause cannot be cleared remotely; "
                "local clear_physical_pause() required")
        if self._pause_origin in self._STICKY_ORIGINS and not owner_flag(by_owner):
            raise DesktopPausedError(
                f"paused ({self._pause_origin}: {self._pause_reason}); "
                "explicit owner resume required")
        self._paused, self._pause_reason, self._pause_origin = False, "", ""

    def clear_physical_pause(self):
        """Local-only clear for a physical pause.  Deliberately not
        wired to any gateway/chat/tool surface."""
        if self._pause_origin == self._PHYSICAL_ORIGIN:
            self._paused, self._pause_reason, self._pause_origin = False, "", ""

    @property
    def paused(self):
        return self._paused

    @property
    def pause_origin(self):
        return self._pause_origin if self._paused else ""

    @property
    def pause_reason(self):
        return self._pause_reason if self._paused else ""

    # ---- internals ----
    def _gate(self, kind, params):
        if self._paused:
            raise DesktopPausedError(f"paused ({self._pause_reason}); explicit resume() required")
        if kind in guard.APPROVAL_REQUIRED_KINDS:
            approver = hook_or_none(self._approver)
            if approver is not None:
                # approver sees a copy: it cannot mutate the
                # params that will actually execute
                if not owner_flag(approver(kind, copy_for_hook(params))):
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
        e = DesktopAuditEntry(kind=kind, params=dict(params), ok=ok, verified=verified, error=error, actor=self.actor)
        self.audit.append(e)
        sink = hook_or_none(self._audit_sink)
        if sink is not None:
            try:
                sink(copy_for_hook(e))
            except Exception:
                pass

    def _emit(self, kind, params):
        # Teach 录制契约只收 RECORD_KINDS 动作；screenshot 等只读
        # 观察仍进 audit，但绝不喂录制器（否则 make_record_event
        # 断言会把一次成功的截图打成 500）。
        hook = hook_or_none(self._record_hook)
        if hook is not None and kind in RECORD_KINDS:
            try:
                hook(make_record_event(kind, copy_for_hook(params)))
            except Exception as exc:  # noqa: BLE001
                # action already done+logged; a record-hook
                # failure must not turn it into a caller error
                # (retry would repeat the desktop action)
                logger.warning(
                    "desktop record hook failed: %s",
                    type(exc).__name__)

    def _fail_verify(self, kind, params, msg):
        self._log(kind, params, False, False, msg)
        self.pause(f"verification_failed: {msg}", origin="safety")
        raise VerificationFailedError(msg)

    def _done(self, kind, params, detail=None):
        self._log(kind, params, True, True)
        self._emit(kind, params)
        return DesktopActionResult(kind=kind, ok=True, verified=True, detail=detail or {})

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
        # Only a literal True counts -- "false"/1/raising flags are
        # not real (screen-check).
        return real_backend_flag(self._desktop)

    @property
    def browser_backend_real(self) -> bool:
        return real_backend_flag(self._browser)

    def capture_frame(self) -> bytes:
        """Raw screenshot bytes for the owner screen view (H1).

        Same pause gate + audit record as capture_screenshot; the caller
        (service) decides whether the bytes are a real image worth
        showing -- a fake backend's frame must never be rendered as a
        screen."""
        self._gate("wait", {})
        data = frame_bytes_or_none(self._desktop.screenshot())
        if data is None:
            # Garbage/empty/oversize frame: honest audit failure,
            # empty bytes so the caller reports unavailable --
            # never a converted or fake-success frame.
            self._log("screenshot", {}, False, False,
                      "invalid_frame_bytes")
            return b""
        self._log("screenshot", {}, True, True)
        return data

    # ---- desktop actions ----
    def capture_screenshot(self) -> DesktopActionResult:
        self._gate("wait", {})  # screenshot is read-only; gated only by pause
        data = frame_bytes_or_none(self._desktop.screenshot())
        if data is None:
            # No observation token for an empty/garbage frame: a
            # later click must never verify against nothing.
            self._fail_verify(
                "screenshot", {},
                "invalid_frame_bytes: backend returned no usable "
                "screen frame; not issuing an observation token")
        digest = hashlib.sha256(data).hexdigest()
        self._observation_epoch += 1
        self._observation = {"epoch": self._observation_epoch,
                             "sha256": digest,
                             "issued_at": monotonic_reading(self._clock)}
        # 371 retest: a screenshot used to return DesktopActionResult(kind="wait")
        # without logging anything, so the session audit trail had no
        # record of the read. Log it as its own kind via _done. The
        # returned epoch+sha256 is the observation token a later
        # mouse_click must present (verify-before-click).
        return self._done("screenshot", {},
                          {"sha256": digest, "bytes": len(data),
                           "observation_epoch": self._observation_epoch,
                           "observation_ttl_seconds":
                               CLICK_OBSERVATION_TTL_SECONDS})

    def _invalidate_observation(self) -> None:
        self._observation = None

    def _verify_click_observation(self, p, expected_observation,
                                  expected_element, x, y) -> str:
        """Re-observe and compare before a coordinate click.

        Returns the pre-click screenshot hash. Any doubt raises without
        clicking: missing token -> BlockedError; stale/superseded/
        expired/forged token, changed screen, or a moved/disappeared
        expected element -> VerificationFailedError + self-pause.
        """
        if not isinstance(expected_observation, dict) or \
                not expected_observation.get("sha256"):
            self._log("mouse_click", p, False, False,
                      "observation_required")
            raise BlockedError(
                "observation_required",
                "coordinate click requires the observation token from "
                "capture_screenshot (epoch + sha256); observe first")
        issued = self._observation
        if issued is None or not observation_matches(
                expected_observation, issued):
            self._fail_verify(
                "mouse_click", p,
                "stale_observation: token is not the latest issued "
                "observation (superseded, consumed, or forged)")
        issued_at = monotonic_or_none(issued.get("issued_at"))
        if issued_at is None or \
                monotonic_reading(self._clock) - issued_at > \
                CLICK_OBSERVATION_TTL_SECONDS:
            self._fail_verify(
                "mouse_click", p,
                "stale_observation: observation expired; re-observe "
                "and re-approve before clicking")
        frame = frame_bytes_or_none(self._desktop.screenshot())
        if frame is None:
            self._fail_verify(
                "mouse_click", p,
                "invalid_frame_bytes: re-observed screen is not a "
                "usable frame; not clicking")
        before = hashlib.sha256(frame).hexdigest()
        if before != issued["sha256"]:
            self._fail_verify(
                "mouse_click", p,
                "screen_changed_since_observation: re-observed screen "
                "differs from the observed screen; not clicking")
        if expected_element is not None:
            self._verify_expected_element(p, expected_element, x, y)
        return before

    def _verify_expected_element(self, p, expected_element, x, y) -> None:
        """The named element must still cover the click point NOW."""
        reader = getattr(self._desktop, "read_foreground_elements", None)
        payload = reader() if callable(reader) else None
        if not elements_payload_supported(payload):
            self._fail_verify(
                "mouse_click", p,
                "expected_element_unverifiable: backend cannot "
                "re-observe foreground elements; not clicking")
        wanted = element_identity_or_none(expected_element)
        if wanted is None:
            self._fail_verify(
                "mouse_click", p,
                "expected_element_unverifiable: no element identity given")
        covers = element_covers(payload, wanted, x, y)
        if covers is True:
            return
        if covers is False:
            self._fail_verify(
                "mouse_click", p,
                "expected_element_moved: element no longer covers "
                "the click point; not clicking")
        self._fail_verify(
            "mouse_click", p,
            "expected_element_disappeared: element not in the "
            "re-observed foreground; not clicking")

    def mouse_move(self, x, y):
        point = judged_click_point(x, y)
        if point is None:
            self._fail_verify(
                "mouse_move", {},
                "invalid_coordinates: exact bounded ints only; "
                "not moving")
        x, y = point
        p = {"x": x, "y": y}
        self._gate("mouse_move", p)
        self._desktop.mouse_move(x, y)
        if tuple(self._desktop.mouse_position()) != (x, y):
            self._fail_verify("mouse_move", p, f"cursor at {self._desktop.mouse_position()} != {(x, y)}")
        return self._done("mouse_move", p)

    def mouse_click(self, x, y, button="left", expected_observation=None,
                    expected_element=None):
        point = judged_click_point(x, y)
        if point is None:
            self._fail_verify(
                "mouse_click", {},
                "invalid_coordinates: exact bounded ints only; "
                "not clicking")
        x, y = point
        p = {"x": x, "y": y, "button": button}
        if type(expected_observation) is dict and \
                type(expected_observation.get("epoch")) is int:
            # Only a judged epoch rides the audit params; a raw
            # evil/container epoch crashed the audit entry and the
            # fail-closed pause never landed (screen-check).
            p["observation_epoch"] = expected_observation["epoch"]
        self._gate("mouse_click", p)
        before = self._verify_click_observation(
            p, expected_observation, expected_element, x, y)
        # One observation authorises exactly one click, whatever happens
        # next: consume it before the click lands.
        epoch = self._observation["epoch"] if self._observation else None
        self._invalidate_observation()
        self._desktop.mouse_click(x, y, button)
        if tuple(self._desktop.mouse_position()) != (x, y):
            self._fail_verify("mouse_click", p, "cursor position mismatch after click")
        after_frame = frame_bytes_or_none(self._desktop.screenshot())
        if after_frame is None:
            self._fail_verify(
                "mouse_click", p,
                "invalid_frame_bytes: post-click screen is not a "
                "usable frame")
        after = hashlib.sha256(after_frame).hexdigest()
        return self._done("mouse_click", p,
                          {"screenshot_before": before,
                           "screenshot_after": after,
                           "observation_epoch": epoch})

    def mouse_scroll(self, dx, dy):
        p = {"dx": int(dx), "dy": int(dy)}
        self._gate("scroll", p)
        self._invalidate_observation()
        self._desktop.mouse_scroll(dx, dy)
        return self._done("scroll", p)

    def key_press(self, keys):
        p = {"keys": list(keys)}
        self._gate("key_press", p)
        self._invalidate_observation()
        self._desktop.key_press(list(keys))
        return self._done("key_press", p)

    def key_text(self, text):
        p = {"text": text}
        self._gate("key_text", p)
        self._invalidate_observation()
        self._desktop.key_text(text)
        return self._done("key_text", p)

    def wait(self, seconds: float):
        # interval-check-b: bare float()+sleep crashed on garbage,
        # bool read 1s, inf/huge parked the desktop thread forever.
        judged = interval_or_raise(seconds)
        p = {"seconds": judged}
        self._gate("wait", p)
        time.sleep(judged)
        return self._done("wait", p)

    # ---- browser actions (via BrowserBackend = Playwright; never via simulated mouse on browser UI) ----
    def browser_navigate(self, url):
        from src.common.navigation_value import (
            navigate_url_or_none, navigation_state_or_none)

        judged = navigate_url_or_none(url)
        # Audit/gate only ever see the judged URL (or empty):
        # container/secret shapes never ride.
        p = {"url": judged or ""}
        self._gate("browser_navigate", p)
        self._invalidate_observation()
        try:
            guard.check_url(judged)
        except BlockedError as e:
            if e.reason != "invalid_url":
                self.pause(e.reason, origin="safety")
            self._log("browser_navigate", p, False, False, e.reason)
            raise
        self._browser.navigate(judged)
        st = self._browser.state()
        try:
            guard.check_page_state(st)
        except BlockedError as e:
            self.pause(e.reason, origin="safety")
            self._log("browser_navigate", p, False, False, e.reason)
            raise
        detail = navigation_state_or_none(st, judged)
        if detail is None:
            self._fail_verify("browser_navigate", p, "url mismatch")
        return self._done("browser_navigate", p, detail)

    def browser_click(self, selector):
        p = {"selector": selector}
        self._gate("browser_click", p)
        self._invalidate_observation()
        self._browser.click(selector)
        st = self._browser.state()
        el = (st.get("elements") or {}).get(selector)
        if el is not None and not el.get("clicked"):
            self._fail_verify("browser_click", p, "element not marked clicked")
        return self._done("browser_click", p, {"url": st.get("url")})

    def browser_type(self, selector, text):
        p = {"selector": selector, "text": text}
        self._gate("browser_type", p)
        self._invalidate_observation()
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
