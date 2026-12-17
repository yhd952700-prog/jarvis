"""Playwright implementation of BrowserBackend (replace-audit B #11).

Replaces the hand-rolled RFC6455/CDP client (cdp_client.py, deleted): that
transport spoke an invented ``click:<selector>`` Runtime.evaluate protocol a
real Chrome never understood, so the path never worked against a real
browser. Playwright (Apache-2.0, already the stack behind
src/ai/tools/browser_tools.py) is now the single browser engine:

- default: ``chromium.launch()`` a fresh browser (headless by default);
- ``cdp_endpoint``: ``chromium.connect_over_cdp(endpoint)`` to take over an
  already-running Chrome/Edge -- Playwright's native CDP support, no
  hand-framed WebSocket messages.

The BrowserBackend protocol surface is unchanged (navigate / click /
type_text / state), so DesktopController and its approval/guard gates see
exactly the same API. State is read back from the live page, never assumed.
Lazy start: constructing the backend launches nothing; a missing Playwright
install fails honestly on first use instead of silently faking a browser.
"""
from __future__ import annotations

import threading
from typing import Any, Callable, Dict, Optional

NAVIGATE_TIMEOUT_MS = 30_000
ACTION_TIMEOUT_MS = 15_000


class PlaywrightBrowserError(RuntimeError):
    """Playwright missing or the browser could not be started/driven."""


class PlaywrightBrowserBackend:
    """BrowserBackend on Playwright sync API; one browser + one page.

    ``page_factory`` is a test seam: a callable returning a page-like object
    (goto/click/fill/url/title/inner_text/input_value/close). Production
    code leaves it None and gets a real Playwright page.
    """

    def __init__(
        self,
        *,
        headless: bool = True,
        cdp_endpoint: Optional[str] = None,
        executable_path: Optional[str] = None,
        page_factory: Optional[Callable[[], Any]] = None,
    ) -> None:
        self._headless = headless
        self._cdp_endpoint = cdp_endpoint
        self._executable_path = executable_path
        self._page_factory = page_factory
        self._lock = threading.Lock()
        self._playwright = None
        self._browser = None
        self._page = None

    # -- lifecycle ------------------------------------------------------- #
    def _ensure_page(self):
        if self._page is not None:
            return self._page
        if self._page_factory is not None:
            self._page = self._page_factory()
            return self._page
        try:
            from playwright.sync_api import sync_playwright
        except ImportError as exc:
            raise PlaywrightBrowserError(
                "playwright is not installed; browser backend unavailable "
                "(install the 'deploy-closure' extra)"
            ) from exc
        try:
            self._playwright = sync_playwright().start()
            if self._cdp_endpoint:
                # Take over an existing Chrome/Edge via Playwright's native
                # CDP connection -- the supported replacement for the old
                # hand-rolled WebSocket CDP transport.
                self._browser = self._playwright.chromium.connect_over_cdp(
                    self._cdp_endpoint
                )
                contexts = self._browser.contexts
                context = contexts[0] if contexts else self._browser.new_context()
                pages = context.pages
                self._page = pages[0] if pages else context.new_page()
            else:
                launch: Dict[str, Any] = {"headless": self._headless}
                if self._executable_path:
                    launch["executable_path"] = self._executable_path
                self._browser = self._playwright.chromium.launch(**launch)
                self._page = self._browser.new_page()
        except Exception as exc:
            self.close()
            raise PlaywrightBrowserError(
                f"browser start failed: {exc}"
            ) from exc
        return self._page

    @property
    def started(self) -> bool:
        """Whether a page exists yet (does not trigger launch)."""
        return self._page is not None

    def close(self) -> None:
        """Close page/browser/Playwright; safe to call repeatedly.

        For connect_over_cdp this detaches Playwright; the external browser
        process itself is left running by Playwright semantics.
        """
        for obj, method in (
            (self._page, "close"),
            (self._browser, "close"),
            (self._playwright, "stop"),
        ):
            try:
                if obj is not None:
                    getattr(obj, method)()
            except Exception:
                pass
        self._page = None
        self._browser = None
        self._playwright = None

    # -- BrowserBackend protocol ----------------------------------------- #
    def navigate(self, url: str) -> None:
        with self._lock:
            page = self._ensure_page()
            page.goto(url, wait_until="domcontentloaded",
                      timeout=NAVIGATE_TIMEOUT_MS)

    def click(self, selector: str) -> None:
        with self._lock:
            page = self._ensure_page()
            page.click(selector, timeout=ACTION_TIMEOUT_MS)

    def type_text(self, selector: str, text: str) -> None:
        with self._lock:
            page = self._ensure_page()
            page.fill(selector, text, timeout=ACTION_TIMEOUT_MS)
            # Read back, never assume: a fill that did not land is an error,
            # mirroring the controller's element-value verification.
            try:
                actual = page.input_value(selector, timeout=ACTION_TIMEOUT_MS)
            except Exception:
                actual = text  # non-input element: fill already succeeded
            if actual != text:
                raise PlaywrightBrowserError(
                    f"type_text read-back mismatch on {selector!r}: "
                    f"{actual!r} != {text!r}"
                )

    def state(self) -> Dict[str, Any]:
        """Live read-back {url, title, text, elements}.

        ``elements`` stays empty: unlike FakeBrowserBackend there is no
        in-memory element registry to report, and the controller treats a
        missing element entry as "verify by action success + url/title".
        Before first navigation this reports the un-started state honestly
        instead of launching a browser just to answer.
        """
        if self._page is None:
            return {"url": "about:blank", "title": "", "text": "",
                    "elements": {}}
        with self._lock:
            page = self._page
            try:
                text = page.inner_text("body", timeout=ACTION_TIMEOUT_MS)
            except Exception:
                text = ""
            return {
                "url": page.url or "",
                "title": page.title() or "",
                "text": text or "",
                "elements": {},
            }
