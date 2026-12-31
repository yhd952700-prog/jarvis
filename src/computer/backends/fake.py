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

from ...common.computer_value import (
    label_or_empty, positive_int_or_default, strict_coord, text_or_none)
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
        self.width = positive_int_or_default(width, 1280, high=16384)
        self.height = positive_int_or_default(height, 800, high=16384)
        self.pos = (0, 0)
        self.log: List[dict] = []
        self._typed_hash = hashlib.sha256(b"").hexdigest()
        self._typed_len = 0
        self.keys: List[list] = []
        self.fail_move = False  # test hook: simulate verification mismatch
        self.pages = {}
        if isinstance(pages, dict):
            for url, page in pages.items():
                if not isinstance(url, str) or not isinstance(page, dict):
                    continue
                elements = page.get("elements")
                self.pages[url] = {
                    "title": page.get("title")
                    if isinstance(page.get("title"), str) else "",
                    "text": page.get("text")
                    if isinstance(page.get("text"), str) else "",
                    "elements": {
                        key: dict(value) for key, value in elements.items()
                        if isinstance(key, str) and isinstance(value, dict)}
                    if isinstance(elements, dict) else {},
                }
        self.url = "about:blank"
        self.title = ""
        self.text = ""
        self.elements: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()
        self._focus = label_or_empty(initial_focus) or None
        self._revision = 0
        self._last_typed_len: Optional[int] = None
        self._undo: Dict[tuple, tuple] = {}

    @property
    def typed(self) -> str:
        # Plaintext is never retained; only length+hash (frame change).
        return ""

    @typed.setter
    def typed(self, value: Any) -> None:
        text = value if isinstance(value, str) else ""
        self._typed_len = len(text)
        self._typed_hash = hashlib.sha256(text.encode()).hexdigest()

    # -- DesktopBackend -------------------------------------------------
    def screenshot(self) -> bytes:
        return (f"FAKEFRAME {self.width}x{self.height} pos={self.pos} "
                f"typed_len={self._typed_len} "
                f"typed_sha256={self._typed_hash}").encode()

    def screenshot_hash(self) -> str:
        return hashlib.sha256(self.screenshot()).hexdigest()

    def mouse_position(self):
        return self.pos

    def mouse_move(self, x, y):
        cx, cy = strict_coord(x), strict_coord(y)
        if cx is None or cy is None:
            raise ValueError("mouse coordinates must be integers")
        self.log.append({"op": "move", "x": cx, "y": cy})
        if not self.fail_move:
            self.pos = (cx, cy)

    def mouse_click(self, x, y, button="left"):
        cx, cy = strict_coord(x), strict_coord(y)
        if cx is None or cy is None or button not in ("left", "right"):
            raise ValueError("mouse click shape mismatch")
        self.pos = (cx, cy)
        self.log.append({"op": "click", "x": cx, "y": cy, "button": button})

    def mouse_scroll(self, dx, dy):
        cx, cy = strict_coord(dx), strict_coord(dy)
        if cx is None or cy is None:
            raise ValueError("scroll deltas must be integers")
        self.log.append({"op": "scroll", "dx": cx, "dy": cy})

    def key_press(self, keys):
        if isinstance(keys, str):
            judged = [keys] if label_or_empty(keys, 64) else []
        elif isinstance(keys, (list, tuple)):
            judged = [key for key in keys if label_or_empty(key, 64)]
            if len(judged) != len(keys):
                raise ValueError("key names must be bounded text")
        else:
            raise ValueError("keys must be text or a list of text")
        if not judged:
            raise ValueError("keys must not be empty")
        self.keys.append(list(judged))
        self.log.append({"op": "key_press", "keys": list(judged)})

    def key_text(self, text):
        if text_or_none(text) is None:
            raise ValueError("key_text must be bounded text")
        self._typed_len += len(text)
        self._typed_hash = hashlib.sha256(
            (self._typed_hash + text).encode()).hexdigest()
        self.log.append({"op": "key_text", "text_len": len(text)})

    # -- BrowserBackend ---------------------------------------------------
    def navigate(self, url):
        from ...common.navigation_value import exact_text_or_empty

        judged = exact_text_or_empty(url, 8192)
        if not judged.strip():
            raise ValueError("navigate url must be bounded text")
        self.log.append({"op": "navigate", "url": judged})
        pages = self.pages if type(self.pages) is dict else {}
        page = dict.get(pages, judged)
        if type(page) is not dict:
            page = {}
        self.url = judged
        self.title = exact_text_or_empty(dict.get(page, "title"), 512)
        self.text = exact_text_or_empty(dict.get(page, "text"), 100000)
        elements = dict.get(page, "elements")
        self.elements = {
            exact_text_or_empty(k, 2048): dict(v)
            for k, v in list(elements.items())[:200]
            if exact_text_or_empty(k, 2048) and type(v) is dict
        } if type(elements) is dict else {}

    def click(self, selector):
        if not label_or_empty(selector, 2048):
            raise ValueError("selector must be bounded text")
        self.log.append({"op": "click", "selector": selector})
        if selector not in self.elements:
            raise LookupError("no such element")
        self.elements[selector]["clicked"] = True

    def type_text(self, selector, text):
        if not label_or_empty(selector, 2048) or text_or_none(text) is None:
            raise ValueError("type_text arguments must be bounded text")
        self.log.append({"op": "type", "selector": selector,
                         "text_len": len(text)})
        if selector not in self.elements:
            raise LookupError("no such element")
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
        action = label_or_empty(getattr(request, "action", ""), 160).lower()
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
            action = label_or_empty(getattr(request, "action", ""), 160).lower()
            if not isinstance(getattr(request, "params", None), dict):
                return self._failed(request, "params_invalid")
            self._undo[(request.session_id, request.step_no)] = (
                self._focus, self._last_typed_len)
            if action == "delete":
                return self._failed(request, "irreversible_action")
            if action == "focus":
                app = label_or_empty(request.params.get("app")
                                     or getattr(request, "target_ref", ""))
                if not app:
                    return self._failed(request, "focus_target_missing")
                self._focus = app
                return self._executed(request, "focus_applied")
            if action == "type":
                # 只保留长度：假后端也不保存用户输入明文。
                text = text_or_none(request.params.get("text", ""))
                if text is None:
                    return self._failed(request, "invalid_type_text")
                self._last_typed_len = len(text)
                return self._executed(request, "text_typed")
            if action == "click":
                return self._executed(request, "clicked")
            if action in ("key", "noop"):
                return self._executed(request, "noop")
            return self._failed(request, "unsupported_action")

    def rollback(self, *, request: ActionRequest,
                 result: AutomationActionResult) -> AutomationActionResult:
        with self._lock:
            if getattr(result, "ok", None) is not True:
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
            status="executed", action=label_or_empty(getattr(request, "action", ""), 160), ok=True,
            observation=self._observe_locked(request.target),
            detail={"detail": detail, "revision": self._revision})

    def _failed(self, request: ActionRequest, error: str) -> AutomationActionResult:
        return AutomationActionResult(
            status="failed", action=label_or_empty(getattr(request, "action", ""), 160), ok=False, error=error,
            observation=self._observe_locked(request.target))

    def _observe_locked(self, scope: TargetScope) -> Observation:
        summary: Dict[str, Any] = {"revision": self._revision}
        if self._last_typed_len is not None:
            summary["last_typed_len"] = self._last_typed_len
        return Observation(focus=self._focus, scope=scope,
                           captured_at=time.time(), summary=summary,
                           backend="fake")


__all__ = ["FakeComputerBackend"]
