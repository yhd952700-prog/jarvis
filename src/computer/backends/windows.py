"""唯一 Windows Computer 后端（第四批分片C 合一）。

看/开面：WindowsObserver 只读观察 + pywinauto 聚焦/关闭 + 白名单程序
启动（只按名，不接受任意路径/命令行）。键鼠/截图面：ctypes/Win32
SendInput + GDI BitBlt，全部懒调用、非 win32 抛错。两面同属一类、
同一 kind=native，不再双计数。
"""

from __future__ import annotations

import os
import threading
import time
from typing import Any, Dict, Optional

from ...automation.contracts import (
    ActionCapability,
    ActionRequest,
    AutomationActionResult,
    AutomationBackend,
    AutomationError,
    BackendKind,
    Observation,
    Reversibility,
    TargetScope,
)
from ...automation.observe import ObservationService, get_observation_policy
from ...automation.windows_observer import WindowsObserver
from src.common.windows_value import (
    allowed_apps_or_raise, bgra_shape, bounds_dict as _judged_bounds,
    button_or_raise, center_or_none, children_list, coord_or_raise,
    key_text_or_raise, keys_or_raise, locator_index,
    offscreen_or_true, safe_attr, text_or_empty,
)


def _win32():
    import sys

    if sys.platform != "win32":
        raise RuntimeError(
            "WindowsComputerBackend requires win32 (real-machine pending)")
    import ctypes

    return ctypes, ctypes.windll.user32, ctypes.windll.gdi32  # type: ignore[attr-defined]


VK = {"ctrl": 0x11, "alt": 0x12, "shift": 0x10, "enter": 0x0D,
      "esc": 0x1B, "tab": 0x09, "space": 0x20}
MOUSEEVENTF_MOVE, MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP = 0x0001, 0x0002, 0x0004
MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP, MOUSEEVENTF_WHEEL = 0x0008, 0x0010, 0x0800
KEYEVENTF_KEYUP, KEYEVENTF_UNICODE = 0x0002, 0x0004

#: 允许打开的程序（只按名，不接受路径/参数）。键是动作里传的 ``app``，
#: 值是 ``(可执行名, 启动方式)``；启动方式只用 ``start`` + 裸程序名。
ALLOWED_APPS: Dict[str, Dict[str, str]] = {
    # 记事本：最小验证用（打开 → 前台能看到 → 关闭）。
    "notepad": {"exe": "notepad.exe", "label": "记事本"},
    # 文件资源管理器：explorer.exe 直接起会打开一个新窗口。
    "explorer": {"exe": "explorer.exe", "label": "文件资源管理器"},
    # 默认浏览器：用系统默认浏览器打开一个空白页（不指定网址）。
    "browser": {"exe": "", "label": "默认浏览器"},
}

#: 本轮开放的动作（白名单之外一律 ``unsupported_action``）。
ALLOWED_ACTIONS = frozenset({"open", "focus", "close", "foreground", "list_windows"})

#: 可逆动作：focus / foreground 只是换焦点，执行前记下原焦点即可恢复；
#: open / close 不可逆（关掉的窗口找不回来），必须在确认前告知。
_REVERSIBLE_ACTIONS = frozenset({"focus", "foreground"})


def _bgra_to_png(raw: bytes, width: int, height: int) -> bytes:
    """GDI GetDIBits 32bpp 裸像素（BGRA、自上而下）-> PNG 字节。

    Pillow 唯一编码权威，不手写 BMP/PNG 头。尺寸与长度对不上
    一律 ValueError（fail-closed，绝不编造画面）；GDI alpha 通道
    常为 0，转 RGB 丢弃，免得整屏透明。
    """
    data, width, height = bgra_shape(raw, width, height)
    import io

    from PIL import Image

    image = Image.frombuffer("RGBA", (width, height), data, "raw", "BGRA")
    out = io.BytesIO()
    image.convert("RGB").save(out, format="PNG")
    return out.getvalue()


#: 定位面单次返回的元素上限（前台窗口子控件通常远少于此；超限如实标 truncated）。
_MAX_LOCATOR_ELEMENTS = 200


def _bounds_dict(rect: Any) -> Optional[Dict[str, int]]:
    """uiautomation BoundingRectangle -> {left,top,right,bottom}；无效矩形回 None。

    零面积/反转矩形（隐藏控件常见）不编造坐标，定位时跳过。
    形状判定唯一权威 windows_value.bounds_dict。
    """
    return _judged_bounds(rect)


def element_locator(child: Any, index: int) -> Dict[str, Any]:
    """单个控件的屏幕定位记录：类型 + AutomationId + 边界 + 中心点。

    刻意不读 Name/Value（可能是用户输入/聊天内容，沿用既有隐私口径）；
    AutomationId 是开发者写死的标识符，足够按名定位。中心点即键鼠面
    mouse_click 的落点坐标。
    """
    bounds = _bounds_dict(safe_attr(child, "BoundingRectangle"))
    center = None
    if bounds is not None:
        center = {
            "x": (bounds["left"] + bounds["right"]) // 2,
            "y": (bounds["top"] + bounds["bottom"]) // 2,
        }
    return {
        "index": locator_index(index),
        "control_type": text_or_empty(safe_attr(child, "ControlTypeName"), 512),
        "automation_id": text_or_empty(safe_attr(child, "AutomationId"), 512),
        "bounds": bounds,
        "center": center,
        "offscreen": offscreen_or_true(safe_attr(child, "IsOffscreen")),
    }


def foreground_elements_payload(control: Any) -> Dict[str, Any]:
    """前台控件 -> 观察载荷（计数 + 类型集 + 可定位元素表）。

    纯函数（只读控件属性），非 Windows 也可单测；真读面在
    read_foreground_elements 做平台/依赖闸门后调用本函数。
    """
    try:
        raw_children = control.GetChildren()
    except Exception:
        raw_children = None
    judged = children_list(raw_children)
    children = [c for c in judged if c is not None] \
        if judged is not None else None
    if children is None:
        return {
            "supported": False,
            "count": 0,
            "reason": "uiautomation_children_shape",
            "control_types": [],
            "elements": [],
            "truncated": False,
        }
    elements = [
        element_locator(child, index)
        for index, child in enumerate(children[:_MAX_LOCATOR_ELEMENTS])
    ]
    return {
        "supported": True,
        "count": len(children),
        "reason": "",
        "control_types": sorted(
            {element["control_type"] for element in elements if element["control_type"]}
        )[:20],
        "elements": elements,
        "truncated": len(children) > _MAX_LOCATOR_ELEMENTS,
    }


def locate_element(
    elements: Any,
    *,
    automation_id: str = "",
    control_type: str = "",
    index: Optional[int] = None,
) -> Optional[Dict[str, Any]]:
    """在定位元素表里找第一个可点击落点（有中心点且不在屏外）。

    automation_id / control_type 给了就必须全等匹配，index 给了就必须
    同序号；都不给等于取第一个可定位元素。找不到回 None，不编造坐标。
    """
    if not isinstance(elements, (list, tuple)):
        return None
    if not isinstance(automation_id, str) \
            or not isinstance(control_type, str):
        return None
    judged_index = None
    if index is not None:
        from src.common.policy_value import strict_int
        judged_index = strict_int(index)
        if judged_index is None or judged_index < 0:
            return None
    for element in elements:
        if not isinstance(element, dict):
            continue
        if center_or_none(element.get("center")) is None \
                or element.get("offscreen") is not False:
            continue
        if automation_id and element.get("automation_id") != automation_id:
            continue
        if control_type and element.get("control_type") != control_type:
            continue
        if judged_index is not None \
                and locator_index(element.get("index")) != judged_index:
            continue
        return element
    return None


class WindowsComputerBackend(AutomationBackend):
    """唯一 Windows 真后端：AutomationBackend（看/开）+ DesktopBackend（键鼠/截图）。

    合并旧 automation NativeWindowsBackend 与 desktop_control
    WindowsDesktopBackend 双面；非 Windows 一律如实失败，绝不降级 fake。
    键鼠/截图 REAL-MACHINE PENDING（未在真 Windows 跑过，见原证据清单）。
    """

    is_real_backend = True

    kind = BackendKind.NATIVE

    def __init__(
        self,
        *,
        observer: Optional[WindowsObserver] = None,
        allowed_apps: Optional[Dict[str, Dict[str, str]]] = None,
    ) -> None:
        self._observer = observer
        self._allowed_apps = allowed_apps_or_raise(
            allowed_apps if allowed_apps is not None else ALLOWED_APPS)
        self._lock = threading.Lock()
        self._focus: Optional[str] = None
        self._revision = 0
        self._undo: Dict[tuple, Optional[str]] = {}

    # ------------------------------------------------------------------ 看
    def _require_windows(self) -> None:
        """非 Windows 或缺依赖时如实失败，不伪造结果。"""
        if os.name != "nt":
            raise AutomationError(
                "native_backend_unavailable",
                "电脑操控真后端只在 Windows 上可用（本机是 Linux，未执行任何操作）",
            )

    def _observer_or_raise(self) -> WindowsObserver:
        self._require_windows()
        if self._observer is None:
            self._observer = WindowsObserver()
        return self._observer

    def observe(self, scope: TargetScope = TargetScope.SCREEN) -> Observation:
        observer = self._observer_or_raise()
        # 复用只读观察的节流/审计（与 FakeWindowObserver 同一条管线）。
        service = ObservationService(observer, policy=get_observation_policy())
        observation = service.observe(principal="native-backend", scope=scope)
        with self._lock:
            foreground = observation.foreground
            self._focus = (
                (foreground.process_name or foreground.title) if foreground else None
            )
            self._revision += 1
        return observation

    def read_foreground_elements(self) -> Dict[str, Any]:
        """用 uiautomation 只读前台窗口的控件结构与屏幕定位（不读控件文本）。

        返回 ``{"supported", "count", "reason", "control_types",
        "elements", "truncated"}``；elements 每项含 control_type /
        automation_id / bounds / center / offscreen，可经 locate_element
        找点击落点。读不到就如实报原因，不编造元素。控件 Name/Value
        刻意不读（可能是用户输入/聊天内容）。
        """
        self._require_windows()
        try:
            import uiautomation as auto  # type: ignore[import-not-found]
        except Exception as exc:  # noqa: BLE001 - 缺依赖如实上报
            return {
                "supported": False,
                "count": 0,
                "reason": f"uiautomation_unavailable:{type(exc).__name__}",
            }
        try:
            control = auto.GetForegroundControl()
            if control is None:
                return {"supported": False, "count": 0, "reason": "no_foreground_control"}
            return foreground_elements_payload(control)
        except Exception as exc:  # noqa: BLE001 - 读不到如实报
            return {
                "supported": False,
                "count": 0,
                "reason": f"uiautomation_read_failed:{type(exc).__name__}",
            }

    # ------------------------------------------------------------------ 能力
    def capability(self, request: ActionRequest) -> ActionCapability:
        action = str(request.action or "").strip().lower()
        if action not in ALLOWED_ACTIONS:
            return ActionCapability(
                action=action or "<empty>",
                reversibility=Reversibility.IRREVERSIBLE,
                reason="unsupported_action",
            )
        if action in _REVERSIBLE_ACTIONS:
            return ActionCapability(
                action=action,
                reversibility=Reversibility.REVERSIBLE,
                reason="focus_snapshot_available",
            )
        return ActionCapability(
            action=action,
            reversibility=Reversibility.IRREVERSIBLE,
            reason="open_or_close_cannot_be_undone",
        )

    # ------------------------------------------------------------------ 做
    def execute(self, request: ActionRequest) -> AutomationActionResult:
        self._require_windows()
        action = str(request.action or "").strip().lower()
        if action not in ALLOWED_ACTIONS:
            return self._failed(request, "unsupported_action")
        with self._lock:
            self._undo[(request.session_id, request.step_no)] = self._focus
            if action == "list_windows":
                try:
                    observation = self.observe(TargetScope.SCREEN)
                except AutomationError as exc:
                    return self._failed(request, exc.reason)
                return self._executed(request, "windows_listed", observation)
            if action == "foreground":
                try:
                    observation = self.observe(TargetScope.WINDOW)
                except AutomationError as exc:
                    return self._failed(request, exc.reason)
                return self._executed(request, "foreground_read", observation)
            if action == "open":
                return self._open(request)
            if action == "focus":
                return self._focus_window(request)
            if action == "close":
                return self._close_window(request)
            return self._failed(request, "unsupported_action")

    def _open(self, request: ActionRequest) -> AutomationActionResult:
        app = str(request.params.get("app") or request.target_ref or "").strip().lower()
        spec = self._allowed_apps.get(app)
        if spec is None:
            return self._failed(request, "app_not_allowed")
        try:
            import subprocess

            if app == "browser":
                # 默认浏览器空白页：不指定网址，不往地址栏输任何东西。
                os.startfile("about:blank")  # noqa: S606 - 白名单内的固定值
            else:
                subprocess.Popen(  # noqa: S603 - 白名单内的裸程序名，无参数
                    [spec["exe"]],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
        except Exception as exc:  # noqa: BLE001 - 启动失败如实报
            return self._failed(request, f"open_failed:{type(exc).__name__}")
        self._focus = spec["label"]
        return self._executed(request, "app_opened", self._observe_best_effort())

    def _pywinauto(self) -> Any:
        try:
            from pywinauto import Application  # type: ignore[import-not-found]
        except Exception as exc:  # noqa: BLE001
            raise AutomationError(
                "native_backend_unavailable",
                f"pywinauto 不可用：{type(exc).__name__}（未执行任何操作）",
            ) from exc
        return Application

    def _focus_window(self, request: ActionRequest) -> AutomationActionResult:
        title = str(request.params.get("window_title") or request.target_ref or "").strip()
        if not title:
            return self._failed(request, "focus_target_missing")
        try:
            Application = self._pywinauto()
            app = Application(backend="uia").connect(title_re=f".*{_regex_escape(title)}.*")
            window = app.top_window()
            window.set_focus()
        except AutomationError:
            raise
        except Exception as exc:  # noqa: BLE001 - 找不到窗口如实报
            return self._failed(request, f"focus_failed:{type(exc).__name__}")
        self._focus = title
        return self._executed(request, "focus_applied", self._observe_best_effort())

    def _close_window(self, request: ActionRequest) -> AutomationActionResult:
        title = str(request.params.get("window_title") or request.target_ref or "").strip()
        if not title:
            return self._failed(request, "close_target_missing")
        try:
            Application = self._pywinauto()
            app = Application(backend="uia").connect(title_re=f".*{_regex_escape(title)}.*")
            window = app.top_window()
            window.close()
        except AutomationError:
            raise
        except Exception as exc:  # noqa: BLE001 - 关不掉如实报
            return self._failed(request, f"close_failed:{type(exc).__name__}")
        self._focus = None
        return self._executed(request, "window_closed", self._observe_best_effort())

    def rollback(self, *, request: ActionRequest, result: AutomationActionResult) -> AutomationActionResult:
        """只恢复焦点（focus/foreground）；open/close 不可逆，如实拒绝。"""
        self._require_windows()
        with self._lock:
            if not result.ok:
                return self._failed(request, "rollback_of_failed_action")
            if str(request.action or "").strip().lower() not in _REVERSIBLE_ACTIONS:
                return self._failed(request, "action_not_reversible")
            key = (request.session_id, request.step_no)
            previous = self._undo.pop(key, None)
            if previous is None:
                return self._failed(request, "rollback_not_available")
            self._focus = previous
            self._revision += 1
            return self._executed(request, "rolled_back", self._observe_best_effort())

    # -- DesktopBackend（键鼠/截图，REAL-MACHINE PENDING） ----------------

    def mouse_position(self):
        ctypes, user32, _ = _win32()

        class POINT(ctypes.Structure):
            _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
        pt = POINT()
        user32.GetCursorPos(ctypes.byref(pt))
        return (int(pt.x), int(pt.y))

    def mouse_move(self, x, y):
        x, y = coord_or_raise(x, "x"), coord_or_raise(y, "y")
        _, user32, _ = _win32()
        user32.SetCursorPos(x, y)

    def mouse_click(self, x, y, button="left"):
        x, y = coord_or_raise(x, "x"), coord_or_raise(y, "y")
        button = button_or_raise(button)
        _, user32, _ = _win32()
        user32.SetCursorPos(x, y)
        down, up = (MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP) if button == "right" else (MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP)
        user32.mouse_event(down, 0, 0, 0, 0)
        user32.mouse_event(up, 0, 0, 0, 0)

    def mouse_scroll(self, dx, dy):
        coord_or_raise(dx, "dx")
        dy = coord_or_raise(dy, "dy")
        _, user32, _ = _win32()
        user32.mouse_event(MOUSEEVENTF_WHEEL, 0, 0, dy, 0)

    def key_press(self, keys):
        keys = keys_or_raise(keys, VK)
        _, user32, _ = _win32()
        codes = [VK[k] if k in VK else ord(k.upper()) for k in keys]
        for c in codes:
            user32.keybd_event(c, 0, 0, 0)
        for c in reversed(codes):
            user32.keybd_event(c, 0, KEYEVENTF_KEYUP, 0)

    def key_text(self, text):
        text = key_text_or_raise(text)
        _, user32, _ = _win32()
        for ch in text:
            user32.keybd_event(0, ord(ch), KEYEVENTF_UNICODE, 0)
            user32.keybd_event(0, ord(ch), KEYEVENTF_UNICODE | KEYEVENTF_KEYUP, 0)

    def screenshot(self) -> bytes:
        """GDI BitBlt 虚拟屏 -> 真 PNG 字节。REAL-MACHINE PENDING。

        旧版返回 ``BMPRAW32:`` + 裸 BGRA——不是任何图片格式，
        service 的 probe_image 判 None，真机画面永远渲染不出、
        也喂不了 OCR/视觉。现经 Pillow（运行期锁 13.0.0）编码
        PNG，与浏览器截图同一口径。
        """
        ctypes, user32, gdi32 = _win32()
        w, h = user32.GetSystemMetrics(76), user32.GetSystemMetrics(77)  # SM_CXVIRTUALSCREEN/Y
        x, y = user32.GetSystemMetrics(76 + 2), user32.GetSystemMetrics(77 + 2)
        hdc = user32.GetDC(0)
        mem = gdi32.CreateCompatibleDC(hdc)
        bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
        gdi32.SelectObject(mem, bmp)
        gdi32.BitBlt(mem, 0, 0, w, h, hdc, x, y, 0x00CC0020)  # SRCCOPY
        # Header + pixel buffer via GetDIBits (BITMAPINFO construction kept minimal; real-machine pending).
        buf = ctypes.create_string_buffer(w * h * 4)

        class BIH(ctypes.Structure):
            _fields_ = [("biSize", ctypes.c_ulong), ("biWidth", ctypes.c_long), ("biHeight", ctypes.c_long),
                        ("biPlanes", ctypes.c_ushort), ("biBitCount", ctypes.c_ushort), ("biCompression", ctypes.c_ulong),
                        ("biSizeImage", ctypes.c_ulong), ("biXPels", ctypes.c_long), ("biYPels", ctypes.c_long),
                        ("biClrUsed", ctypes.c_ulong), ("biClrImportant", ctypes.c_ulong)]
        bih = BIH(ctypes.sizeof(BIH), w, -h, 1, 32, 0, w * h * 4, 0, 0, 0, 0)
        gdi32.GetDIBits(mem, bmp, 0, h, buf, ctypes.byref(bih), 0)
        gdi32.DeleteObject(bmp)
        gdi32.DeleteDC(mem)
        user32.ReleaseDC(0, hdc)
        return _bgra_to_png(bytes(buf), w, h)

    # ---------------------------------------------------------------- helpers
    def _observe_best_effort(self) -> Optional[Observation]:
        try:
            return self._observer_or_raise().observe(TargetScope.WINDOW)
        except Exception:  # noqa: BLE001 - 观察失败不掩盖执行结果
            return Observation(
                focus=self._focus, scope=TargetScope.WINDOW, captured_at=time.time()
            )

    def _executed(
        self, request: ActionRequest, detail: str, observation: Optional[Observation] = None
    ) -> AutomationActionResult:
        self._revision += 1
        return AutomationActionResult(
            status="executed",
            action=request.action,
            ok=True,
            observation=observation or self._observe_best_effort(),
            detail={"detail": detail, "revision": self._revision, "backend": "native"},
        )

    def _failed(self, request: ActionRequest, error: str) -> AutomationActionResult:
        return AutomationActionResult(
            status="failed",
            action=request.action,
            ok=False,
            error=error,
            observation=self._observe_best_effort(),
        )


def _regex_escape(text: str) -> str:
    """标题做正则转义：用户输入的标题不能变成正则注入。"""
    import re

    return re.escape(text)


__all__ = ["ALLOWED_ACTIONS", "ALLOWED_APPS", "WindowsComputerBackend"]
