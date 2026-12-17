"""Replace-audit B #11 shadow validation: Playwright BrowserBackend.

The hand-rolled CDP client (cdp_client.py) is deleted; Playwright is the
single browser stack. These tests shadow the new backend against
FakeBrowserBackend (same protocol, same controller) and, when a real
Playwright chromium is available, drive a real headless page end to end.
"""
import sys
import types

import pytest

from src.ai.desktop_control.backend import BrowserBackend
from src.ai.desktop_control.controller import DesktopController
from src.ai.desktop_control.fake_backend import FakeBrowserBackend, FakeDesktopBackend
from src.ai.desktop_control.playwright_backend import (
    PlaywrightBrowserBackend,
    PlaywrightBrowserError,
)

PAGES = {"https://example.test/": {"title": "Home", "text": "welcome",
         "elements": {"#go": {}, "#q": {}}}}


class FakePage:
    """Page-like stand-in recording the exact Playwright calls made."""

    def __init__(self):
        self.url = "about:blank"
        self._title = ""
        self.calls = []
        self.values = {}

    def goto(self, url, wait_until=None, timeout=None):
        self.calls.append(("goto", url, wait_until))
        self.url = url
        self._title = PAGES[url]["title"]

    def click(self, selector, timeout=None):
        self.calls.append(("click", selector))
        if selector not in PAGES[self.url]["elements"]:
            raise LookupError(selector)

    def fill(self, selector, text, timeout=None):
        self.calls.append(("fill", selector, text))
        self.values[selector] = text

    def input_value(self, selector, timeout=None):
        return self.values.get(selector, "")

    def title(self):
        return self._title

    def inner_text(self, selector, timeout=None):
        return PAGES[self.url]["text"]

    def close(self):
        self.calls.append(("close",))


def make_backend():
    page = FakePage()
    return PlaywrightBrowserBackend(page_factory=lambda: page), page


def test_protocol_and_lazy_start():
    backend, page = make_backend()
    assert isinstance(backend, BrowserBackend)
    assert not backend.started  # construction launches nothing
    assert backend.state() == {"url": "about:blank", "title": "",
                               "text": "", "elements": {}}
    assert page.calls == []  # state() before navigate launches nothing


def test_shadow_parity_with_fake_backend_through_controller():
    """Same action sequence, same controller verdicts, both backends."""
    results = {}
    for name, browser in (
        ("fake", FakeBrowserBackend(PAGES)),
        ("playwright", make_backend()[0]),
    ):
        c = DesktopController(FakeDesktopBackend(), browser,
                              approver=lambda k, p: True)
        nav = c.browser_navigate("https://example.test/")
        click = c.browser_click("#go")
        typed = c.browser_type("#q", "hello")
        st = c.browser_state()
        results[name] = (nav.verified, nav.detail["title"], click.verified,
                         typed.verified, st["url"], st["title"], st["text"])
    assert results["playwright"] == results["fake"]


def test_type_text_read_back_mismatch_is_error():
    backend, page = make_backend()
    backend.navigate("https://example.test/")
    page.input_value = lambda selector, timeout=None: "tampered"
    with pytest.raises(PlaywrightBrowserError):
        backend.type_text("#q", "hello")


def test_connect_over_cdp_uses_playwright_native_path(monkeypatch):
    """cdp_endpoint must go through chromium.connect_over_cdp, no raw frames."""
    page = FakePage()
    seen = {}

    class FakeContext:
        pages = [page]

    class FakeChromium:
        def connect_over_cdp(self, endpoint):
            seen["endpoint"] = endpoint
            return types.SimpleNamespace(contexts=[FakeContext()],
                                         close=lambda: None)

        def launch(self, **kw):  # pragma: no cover - must not be used
            raise AssertionError("launch used despite cdp_endpoint")

    fake_pw = types.SimpleNamespace(
        chromium=FakeChromium(), stop=lambda: None)
    module = types.ModuleType("playwright.sync_api")
    module.sync_playwright = lambda: types.SimpleNamespace(
        start=lambda: fake_pw)
    monkeypatch.setitem(sys.modules, "playwright.sync_api", module)
    monkeypatch.setitem(sys.modules, "playwright",
                        types.ModuleType("playwright"))

    backend = PlaywrightBrowserBackend(cdp_endpoint="http://127.0.0.1:9222")
    backend.navigate("https://example.test/")
    assert seen["endpoint"] == "http://127.0.0.1:9222"
    assert backend.state()["title"] == "Home"
    backend.close()
    assert not backend.started


def test_missing_playwright_fails_honestly(monkeypatch):
    monkeypatch.setitem(sys.modules, "playwright.sync_api", None)
    backend = PlaywrightBrowserBackend()
    with pytest.raises(PlaywrightBrowserError):
        backend.navigate("https://example.test/")


def test_real_headless_chromium_end_to_end():
    """Real browser shadow run; skips honestly where no chromium exists."""
    pytest.importorskip("playwright")
    backend = PlaywrightBrowserBackend(headless=True)
    html = ("data:text/html,<title>Shadow</title><body>welcome"
            "<button id=go onclick=\"document.title='Clicked'\">go</button>"
            "<input id=q></body>")
    try:
        backend.navigate(html)
    except PlaywrightBrowserError as exc:
        pytest.skip(f"no usable chromium here: {exc}")
    try:
        st = backend.state()
        assert st["title"] == "Shadow" and "welcome" in st["text"]
        backend.type_text("#q", "hello")
        backend.click("#go")
        assert backend.state()["title"] == "Clicked"
    finally:
        backend.close()
