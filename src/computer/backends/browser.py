"""唯一 browser 面：DesktopController 的 BrowserBackend 适配器。

引擎只有一份——src.ai.tools.browser_tools.BrowserSession（Playwright
+ SSRF 守卫 + 提交控件审批闸）。旧 desktop_control
PlaywrightBrowserBackend 自带第二套 launch/CDP 逻辑且 navigate 无
SSRF 守卫，已删除；本适配器只做协议形状转换，不再启动第二浏览器。
提交控件点击由 BrowserSession 拒绝（须 browser_submit 审批），
桌面面不再绕过。
"""
from __future__ import annotations

from typing import Any, Callable, Dict, Optional


class BrowserComputerBackend:
    """BrowserBackend over the single BrowserSession engine."""

    is_real_backend = True

    def __init__(self, *, headless: bool = True,
                 cdp_endpoint: Optional[str] = None,
                 executable_path: Optional[str] = None,
                 page_factory: Optional[Callable[[], Any]] = None,
                 session: Any = None) -> None:
        if session is None:
            from ...ai.tools.browser_tools import BrowserSession

            session = BrowserSession(
                headless=headless, cdp_endpoint=cdp_endpoint,
                executable_path=executable_path, page_factory=page_factory)
        self._session = session

    @property
    def started(self) -> bool:
        return bool(self._session.started)

    def close(self) -> None:
        self._session.close()

    def navigate(self, url: str) -> None:
        self._session.navigate(url)

    def click(self, selector: str) -> None:
        self._session.click(selector)

    def type_text(self, selector: str, text: str) -> None:
        result = self._session.fill(selector, text)
        actual = result.get("value")
        if actual != text:
            from ...ai.tools.browser_tools import BrowserError

            raise BrowserError(
                f"type_text read-back mismatch on {selector!r}: "
                f"{actual!r} != {text!r}")

    def state(self) -> Dict[str, Any]:
        if not self._session.started:
            return {"url": "about:blank", "title": "", "text": "",
                    "elements": {}}
        current = self._session.state()
        text = ""
        if current.get("url") and current["url"] != "about:blank":
            try:
                text = self._session.read().get("text", "")
            except Exception:  # noqa: BLE001 - 状态读不到正文如实空
                text = ""
        return {"url": current.get("url", ""), "title": current.get("title", ""),
                "text": text, "elements": {}}


__all__ = ["BrowserComputerBackend"]
