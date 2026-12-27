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

from ...common.computer_value import flag_or_false, label_or_empty, text_or_none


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
                # Garbage headless lands headless (safer), never headed.
                headless=headless if isinstance(headless, bool) else True,
                cdp_endpoint=cdp_endpoint if isinstance(cdp_endpoint, str)
                else None,
                executable_path=executable_path
                if isinstance(executable_path, str) else None,
                page_factory=page_factory if callable(page_factory) else None)
        self._session = session

    @property
    def started(self) -> bool:
        return flag_or_false(getattr(self._session, "started", False))

    def close(self) -> None:
        self._session.close()

    def navigate(self, url: str) -> None:
        from ...common.navigation_value import navigate_url_or_none

        judged = navigate_url_or_none(url)
        if judged is None:
            from ...ai.tools.browser_tools import BrowserError
            raise BrowserError("navigate url must be http(s)")
        self._session.navigate(judged)

    def click(self, selector: str) -> None:
        if not label_or_empty(selector, 2048):
            from ...ai.tools.browser_tools import BrowserError
            raise BrowserError("click selector must be bounded text")
        self._session.click(selector)

    def type_text(self, selector: str, text: str) -> None:
        if not label_or_empty(selector, 2048) or text_or_none(text) is None:
            from ...ai.tools.browser_tools import BrowserError
            raise BrowserError("type_text arguments must be bounded text")
        result = self._session.fill(selector, text)
        actual = result.get("value") if isinstance(result, dict) else None
        if actual != text:
            from ...ai.tools.browser_tools import BrowserError
            # Never echo selector/text: typed text may be a credential.
            raise BrowserError("type_text read-back mismatch")

    def state(self) -> Dict[str, Any]:
        if not self.started:
            return {"url": "about:blank", "title": "", "text": "",
                    "elements": {}}
        current = self._session.state()
        if not isinstance(current, dict):
            current = {}
        url = current.get("url") if isinstance(current.get("url"), str) else ""
        title = current.get("title") \
            if isinstance(current.get("title"), str) else ""
        text = ""
        if url and url != "about:blank":
            try:
                read = self._session.read()
                if isinstance(read, dict) and isinstance(read.get("text"), str):
                    text = read["text"]
            except Exception:  # noqa: BLE001 - 状态读不到正文如实空
                text = ""
        return {"url": url, "title": title, "text": text, "elements": {}}


__all__ = ["BrowserComputerBackend"]
