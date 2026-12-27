"""唯一 browser 面影子验证：BrowserComputerBackend over BrowserSession。

旧 PlaywrightBrowserBackend 第二引擎已删；本适配器与 bot 工具共用
BrowserSession（SSRF 守卫 + 提交控件审批闸）。影子对照 fake 后端
同协议同 controller；真 chromium 可用时本地 HTTP 页端到端。
"""
import sys
import threading
import types
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from src.ai.desktop_control.backend import BrowserBackend
from src.ai.desktop_control.controller import DesktopController
from src.ai.tools.browser_tools import BrowserError
from src.computer.backends.browser import BrowserComputerBackend
from src.computer.backends.fake import FakeComputerBackend

PAGES = {"https://example.test/": {"title": "Home", "text": "welcome",
         "elements": {"#go": {}, "#q": {}}}}


@pytest.fixture(autouse=True)
def _example_test_dns(monkeypatch):
    """example.test 是假页面域名：给 SSRF 守卫一个公网解析结果，
    其余域名走真实解析（守卫本身仍真跑）。"""
    import socket as _socket

    import src.ai.tools.browser_tools as bt

    real = _socket.getaddrinfo

    def fake(host, port, *args, **kwargs):
        if host == "example.test":
            return [(_socket.AF_INET, _socket.SOCK_STREAM, 6, "",
                     ("93.184.216.34", port or 443))]
        return real(host, port, *args, **kwargs)

    monkeypatch.setattr(bt.socket, "getaddrinfo", fake)


class _Locator:
    def __init__(self, page, selector):
        self._page, self._selector = page, selector

    @property
    def first(self):
        return self

    def count(self):
        if self._selector in ("body", "a[href]"):
            return 1
        return 1 if self._selector in PAGES[self._page.url]["elements"] else 0

    def wait_for(self, state=None, timeout=None):
        pass

    def evaluate(self, js):
        if "autocomplete" in js:  # field-meta JS returns a dict
            return {"tag": "input", "type": "text", "autocomplete": "",
                    "name": "", "id": "", "label": "", "placeholder": ""}
        if "e.href" in js:  # href JS returns a string (real shape)
            return ""
        return False  # not a submit control

    def evaluate_all(self, js):
        return []

    def click(self, timeout=None):
        self._page.calls.append(("click", self._selector))
        if self._selector not in PAGES[self._page.url]["elements"]:
            raise LookupError(self._selector)

    def fill(self, text, timeout=None):
        self._page.calls.append(("fill", self._selector, text))
        self._page.values[self._selector] = text

    def input_value(self, timeout=None):
        return self._page.values.get(self._selector, "")

    def inner_text(self, timeout=None):
        return PAGES[self._page.url]["text"]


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
        return types.SimpleNamespace(status=200)

    def locator(self, selector):
        return _Locator(self, selector)

    def route(self, pattern, handler):
        pass

    def on(self, event, handler):
        pass

    def evaluate(self, js, arg=None):
        # read() 的元素快照 JS：假页面无可交互元素清单，返回空表；
        # 缺此方法会让 state() 吞掉 read 异常、正文变空（影子对照失真）。
        return []

    def wait_for_load_state(self, state=None, timeout=None):
        pass

    def title(self):
        return self._title

    def close(self):
        self.calls.append(("close",))


def make_backend():
    page = FakePage()
    return BrowserComputerBackend(page_factory=lambda: page), page


def test_protocol_and_lazy_start():
    backend, page = make_backend()
    assert isinstance(backend, BrowserBackend)
    assert not backend.started
    assert backend.state() == {"url": "about:blank", "title": "",
                               "text": "", "elements": {}}
    assert page.calls == []


def test_shadow_parity_with_fake_backend_through_controller():
    results = {}
    for name, browser in (
        ("fake", FakeComputerBackend(pages=PAGES)),
        ("browser", make_backend()[0]),
    ):
        c = DesktopController(FakeComputerBackend(), browser,
                              approver=lambda k, p: True)
        nav = c.browser_navigate("https://example.test/")
        click = c.browser_click("#go")
        typed = c.browser_type("#q", "hello")
        st = c.browser_state()
        results[name] = (nav.verified, nav.detail["title"], click.verified,
                         typed.verified, st["url"], st["title"], st["text"])
    assert results["browser"] == results["fake"]


def test_type_text_read_back_mismatch_is_error(monkeypatch):
    backend, page = make_backend()
    backend.navigate("https://example.test/")
    orig = _Locator.input_value
    monkeypatch.setattr(_Locator, "input_value",
                        lambda self, timeout=None: "tampered")
    try:
        with pytest.raises(BrowserError):
            backend.type_text("#q", "hello")
    finally:
        monkeypatch.setattr(_Locator, "input_value", orig)


def test_connect_over_cdp_uses_playwright_native_path(monkeypatch):
    page = FakePage()
    seen = {}

    class FakeContext:
        pages = [page]

    class FakeChromium:
        def connect_over_cdp(self, endpoint):
            seen["endpoint"] = endpoint
            return types.SimpleNamespace(contexts=[FakeContext()],
                                         close=lambda: None)

        def launch(self, **kw):  # pragma: no cover
            raise AssertionError("launch used despite cdp_endpoint")

    fake_pw = types.SimpleNamespace(chromium=FakeChromium(), stop=lambda: None)
    module = types.ModuleType("playwright.sync_api")
    module.sync_playwright = lambda: types.SimpleNamespace(start=lambda: fake_pw)
    monkeypatch.setitem(sys.modules, "playwright.sync_api", module)
    monkeypatch.setitem(sys.modules, "playwright", types.ModuleType("playwright"))

    backend = BrowserComputerBackend(cdp_endpoint="http://127.0.0.1:9222")
    backend.navigate("https://example.test/")
    assert seen["endpoint"] == "http://127.0.0.1:9222"
    assert backend.state()["title"] == "Home"
    backend.close()
    assert not backend.started


def test_missing_playwright_fails_honestly(monkeypatch):
    monkeypatch.setitem(sys.modules, "playwright.sync_api", None)
    backend = BrowserComputerBackend()
    with pytest.raises(BrowserError):
        backend.navigate("https://example.test/")


def test_non_http_and_metadata_ip_rejected_before_launch():
    backend = BrowserComputerBackend()
    with pytest.raises(BrowserError):
        backend.navigate("data:text/html,<title>x</title>")
    with pytest.raises(BrowserError):
        backend.navigate("https://169.254.169.254/latest/meta-data/")
    assert not backend.started


def test_real_headless_chromium_end_to_end():
    pytest.importorskip("playwright")
    html = (b"<title>Shadow</title><body>welcome"
            b"<button id=go onclick=\"document.title='Clicked'\">go</button>"
            b"<input id=q></body>")

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(html)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    backend = BrowserComputerBackend(headless=True)
    try:
        backend.navigate(f"http://127.0.0.1:{server.server_port}/")
    except BrowserError as exc:
        server.shutdown()
        pytest.skip(f"no usable chromium here: {exc}")
    try:
        st = backend.state()
        assert st["title"] == "Shadow" and "welcome" in st["text"]
        backend.type_text("#q", "hello")
        backend.click("#go")
        assert backend.state()["title"] == "Clicked"
    finally:
        backend.close()
        server.shutdown()
