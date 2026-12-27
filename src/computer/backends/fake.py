"""唯一 fake Computer 后端：仅测试注入，绝不冒充真机。

合并旧三面（ai/desktop_control FakeDesktop+FakeBrowser、
automation FakeAutomation）为一类，同时实现 DesktopBackend /
BrowserBackend / AutomationBackend 三协议。生产工厂默认拒绝 fake
（见 __init__.create_computer_backend），只有显式 allow_fake=True
的测试注入才能拿到它；is_real_backend=False 供 UI/截图诚实标注。
不保存输入明文（自动化面只记长度），桌面面 typed 仅为虚拟帧哈希。
"""
from __future__ import annotations

import hashlib
import threading
import time
from typing import Any, Dict, List, Optional

from ...automation.contracts import (
    ActionCapability,
    ActionRequest,
    AutomationActionResult,
    BackendKind,
    Observation,
    Reversibility,
    TargetScope,
)

_REVERSIBLE_ACTIONS = frozenset({"focus", "type", "click", "key", "noop"})
_IRREVERSIBLE_ACTIONS = {"delete": "destructive_action"}


class FakeComputerBackend:
    """内存虚拟电脑（测试专用）。"""

    kind = BackendKind.FAKE
    is_real_backend = False

    def __init__(self, *, width: int = 1280, height: int = 800,
                 pages: Optional[Dict[str, Any]] = None,
                 initial_focus: Optional[str] = None) -> None:
        self.width, self.height = width, height
        self.pos = (0, 0)
        self.log: List[dict] = []
        self.typed = ""
        self.keys: List[list] = []
        self.fail_move = False  # test hook: simulate verification mismatch
        self.pages = pages or {}
        self.url = "about:blank"
        self.title = ""
        self.text = ""
        self.elements: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()
        self._focus = initial_focus
        self._revision = 0
        self._last_typed_len: Optional[int] = None
        self._undo: Dict[tuple, tuple] = {}

    # -- DesktopBackend -------------------------------------------------
    def screenshot(self) -> bytes:
        return (f"FAKEFRAME {self.width}x{self.height} pos={self.pos} "
                f"typed={self.typed!r}").encode()

    def screenshot_hash(self) -> str:
        return hashlib.sha256(self.screenshot()).hexdigest()

    def mouse_position(self):
        return self.pos

    def mouse_move(self, x, y):
        self.log.append({"op": "move", "x": x, "y": y})
        if not self.fail_move:
            self.pos = (int(x), int(y))

    def mouse_click(self, x, y, button="left"):
        self.pos = (int(x), int(y))
        self.log.append({"op": "click", "x": x, "y": y, "button": button})

    def mouse_scroll(self, dx, dy):
        self.log.append({"op": "scroll", "dx": dx, "dy": dy})

    def key_press(self, keys):
        self.keys.append(list(keys))
        self.log.append({"op": "key_press", "keys": list(keys)})

    def key_text(self, text):
        self.typed += text
        self.log.append({"op": "key_text", "text": text})

    # -- BrowserBackend ---------------------------------------------------
    def navigate(self, url):
        self.log.append({"op": "navigate", "url": url})
        page = self.pages.get(url, {})
        self.url = url
        self.title = page.get("title", "")
        self.text = page.get("text", "")
        self.elements = {k: dict(v)
                         for k, v in page.get("elements", {}).items()}

    def click(self, selector):
        self.log.append({"op": "click", "selector": selector})
        if selector not in self.elements:
            raise LookupError(f"no element {selector}")
        self.elements[selector]["clicked"] = True

    def type_text(self, selector, text):
        self.log.append({"op": "type", "selector": selector, "text": text})
        if selector not in self.elements:
            raise LookupError(f"no element {selector}")
        self.elements[selector]["value"] = text

    def state(self):
        return {"url": self.url, "title": self.title, "text": self.text,
                "elements": {k: dict(v) for k, v in self.elements.items()}}

    # -- AutomationBackend ------------------------------------------------
    @property
    def focus(self) -> Optional[str]:
        with self._lock:
            return self._focus

    def observe(self, scope: TargetScope = TargetScope.SCREEN) -> Observation:
        with self._lock:
            return self._observe_locked(scope)

    def capability(self, request: ActionRequest) -> ActionCapability:
        action = str(request.action or "").strip().lower()
        if action in _REVERSIBLE_ACTIONS:
            return ActionCapability(
                action=action, reversibility=Reversibility.REVERSIBLE,
                reason="state_snapshot_available")
        if action in _IRREVERSIBLE_ACTIONS:
            return ActionCapability(
                action=action, reversibility=Reversibility.IRREVERSIBLE,
                reason=_IRREVERSIBLE_ACTIONS[action])
        return ActionCapability(
            action=action or "<empty>",
            reversibility=Reversibility.IRREVERSIBLE,
            reason="unknown_action")

    def execute(self, request: ActionRequest) -> AutomationActionResult:
        with self._lock:
            action = str(request.action or "")
            self._undo[(request.session_id, request.step_no)] = (
                self._focus, self._last_typed_len)
            if action == "delete":
                return self._failed(request, "irreversible_action")
            if action == "focus":
                app = str(request.params.get("app")
                          or request.target_ref or "")
                if not app:
                    return self._failed(request, "focus_target_missing")
                self._focus = app
                return self._executed(request, "focus_applied")
            if action == "type":
                # 只保留长度：假后端也不保存用户输入明文。
                self._last_typed_len = len(str(request.params.get("text") or ""))
                return self._executed(request, "text_typed")
            if action == "click":
                return self._executed(request, "clicked")
            if action in ("key", "noop"):
                return self._executed(request, "noop")
            return self._failed(request, "unsupported_action")

    def rollback(self, *, request: ActionRequest,
                 result: AutomationActionResult) -> AutomationActionResult:
        with self._lock:
            if not result.ok:
                return self._failed(request, "rollback_of_failed_action")
            snapshot = self._undo.pop(
                (request.session_id, request.step_no), None)
            if snapshot is None:
                return self._failed(request, "rollback_not_available")
            self._focus, self._last_typed_len = snapshot
            self._revision += 1
            return self._executed(request, "rolled_back")

    def _executed(self, request: ActionRequest, detail: str) -> AutomationActionResult:
        self._revision += 1
        return AutomationActionResult(
            status="executed", action=request.action, ok=True,
            observation=self._observe_locked(request.target),
            detail={"detail": detail, "revision": self._revision})

    def _failed(self, request: ActionRequest, error: str) -> AutomationActionResult:
        return AutomationActionResult(
            status="failed", action=request.action, ok=False, error=error,
            observation=self._observe_locked(request.target))

    def _observe_locked(self, scope: TargetScope) -> Observation:
        summary: Dict[str, Any] = {"revision": self._revision}
        if self._last_typed_len is not None:
            summary["last_typed_len"] = self._last_typed_len
        return Observation(focus=self._focus, scope=scope,
                           captured_at=time.time(), summary=summary,
                           backend="fake")


__all__ = ["FakeComputerBackend"]
