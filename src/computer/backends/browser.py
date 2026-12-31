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

from ...common.browser_value import (
    browser_text_or_none, is_absent, label_or_none, page_title_or_empty,
    page_url_or_empty, path_or_none, session_like_or_none)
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
            from ...ai.tools.browser_tools import BrowserError, BrowserSession

            # playwright-check: garbage cdp/executable/page_factory
            # was silently dropped, launching a different browser
            # (or a real one instead of the injected fake) than the
            # caller asked for. Refuse; never silently retarget.
            if not is_absent(cdp_endpoint) \
                    and label_or_none(cdp_endpoint, 2048) is None:
                raise BrowserError("cdp_endpoint 不合法")
            if not is_absent(executable_path) \
                    and path_or_none(executable_path) is None:
                raise BrowserError("executable_path 不合法")
            if page_factory is not None and not callable(page_factory):
                raise BrowserError("page_factory 不合法")
            session = BrowserSession(
                # Garbage headless lands headless (safer), never headed.
                headless=headless if type(headless) is bool else True,
                cdp_endpoint=label_or_none(cdp_endpoint, 2048),
                executable_path=(
                    str(path_or_none(executable_path))
                    if not is_absent(executable_path) else None),
                page_factory=page_factory)
        elif session_like_or_none(session) is None:
            from ...ai.tools.browser_tools import BrowserError

            raise BrowserError("浏览器会话形状不合格")
        self._session = session

    @property
    def started(self) -> bool:
        return flag_or_false(getattr(self._session, "started", False))

    def close(self) -> None:
        try:
            self._session.close()
        except Exception:  # noqa: BLE001 - close never crashes caller
            pass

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
        if type(result) is not dict or result.get("filled") is not True:
            from ...ai.tools.browser_tools import BrowserError
            raise BrowserError("type_text read-back mismatch")
        if result.get("sensitive") is True:
            # Redacted read-back is the success shape for secrets;
            # comparing it to the typed value faked a failure.
            return
        actual = result.get("value")
        if type(actual) is not str or actual != text:
            from ...ai.tools.browser_tools import BrowserError
            # Never echo selector/text: typed text may be a credential.
            raise BrowserError("type_text read-back mismatch")

    def state(self) -> Dict[str, Any]:
        if not self.started:
            return {"url": "about:blank", "title": "", "text": "",
                    "elements": {}}
        try:
            current = self._session.state()
        except Exception:  # noqa: BLE001 - 状态读不到如实空
            current = {}
        if type(current) is not dict:
            current = {}
        url = page_url_or_empty(current.get("url"))
        title = page_title_or_empty(current.get("title"))
        text = ""
        if url and url != "about:blank":
            try:
                read = self._session.read()
                if type(read) is dict:
                    text = browser_text_or_none(
                        read.get("text"), 100_000) or ""
            except Exception:  # noqa: BLE001 - 状态读不到正文如实空
                text = ""
        return {"url": url, "title": title, "text": text, "elements": {}}


__all__ = ["BrowserComputerBackend"]
