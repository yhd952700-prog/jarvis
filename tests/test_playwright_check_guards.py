"""playwright-check guards: pages password exfil, backend silent
target drop, garbage session isolation drop, download symlink,
error echo/raw exceptions, attach event wiring."""
import os
import sys
import types

import pytest

from src.ai.tools import browser_tools as bt
from src.ai.tools.browser_tools import BrowserError, BrowserSession
from src.computer.backends.browser import BrowserComputerBackend

S = "SECRETXYZ"


def test_pages_check_refuses_non_loopback_base_and_env(monkeypatch):
    from src.selfupgrade import pages_check

    monkeypatch.setenv("MY_API_KEY", S)
    monkeypatch.setenv("JARVIS_PAGES_PASSWORD", "pw")
    # Arbitrary env var name must never be read into a page.
    assert pages_check.main(
        ["--base", "http://127.0.0.1:18080/",
         "--password-env", "MY_API_KEY"]) == 2
    # Password must never be filled into a non-loopback base.
    assert pages_check.main(
        ["--base", "https://evil.example.com/"]) == 2
    assert pages_check.main(
        ["--base", "http://user:pw@127.0.0.1:18080/"]) == 2
    assert pages_check.main(["--base", "file:///etc/passwd"]) == 2


def test_pages_check_garbage_count_neutral(monkeypatch):
    from src.selfupgrade import pages_check

    monkeypatch.setenv("JARVIS_PAGES_PASSWORD", "pw")

    class Loc:
        def __init__(self):
            self.first = self

        def count(self):
            return "false"

        def get_attribute(self, n):
            return "true"

        def click(self):
            raise RuntimeError(S)

        def filter(self, has_text=None):
            return self

    class Page:
        def goto(self, *a, **k):
            pass

        def wait_for_selector(self, *a, **k):
            pass

        def locator(self, sel):
            return Loc()

        def fill(self, *a):
            pass

        def wait_for_timeout(self, n):
            pass

    class Browser:
        def new_page(self, **k):
            return Page()

        def close(self):
            pass

    class PW:
        chromium = types.SimpleNamespace(launch=lambda **k: Browser())

        def __enter__(self):
            return self

        def __exit__(self, *a):
            pass

    fake = types.ModuleType("playwright")
    fake_sync = types.ModuleType("playwright.sync_api")
    fake_sync.sync_playwright = lambda: PW()
    fake.sync_api = fake_sync
    monkeypatch.setitem(sys.modules, "playwright", fake)
    monkeypatch.setitem(sys.modules, "playwright.sync_api", fake_sync)
    rc = pages_check.main(["--base", "http://127.0.0.1:18080/"])
    assert rc in (1, 2)


def test_backend_garbage_ctor_refused_not_dropped():
    for kw in ({"cdp_endpoint": ["http://127.0.0.1:9222"]},
               {"executable_path": ["/bin/chrome"]},
               {"page_factory": "not-callable"},
               {"session": object()}):
        with pytest.raises(BrowserError):
            BrowserComputerBackend(**kw)


def test_backend_type_text_sensitive_and_state_judged():
    class Sess:
        started = True

        def fill(self, sel, text):
            return {"value": "[redacted]", "filled": True,
                    "sensitive": True}

        def state(self):
            return {"url": ["x"], "title": {"t": S}}

        def read(self):
            return {"text": "x"}

        def close(self):
            pass

        def navigate(self, url):
            pass

        def click(self, sel):
            pass

    backend = BrowserComputerBackend(session=Sess())
    backend.type_text("#pw", S)  # redacted read-back is success
    state = backend.state()
    assert state["url"] == "" and state["title"] == ""
    assert S not in repr(state)


def test_dispatch_garbage_session_refused():
    result = bt.browser_evidence(session=object())
    assert result.get("success") is not True


def test_download_dangling_symlink_not_followed(tmp_path):
    dl = tmp_path / "dl"
    dl.mkdir()
    victim = tmp_path / "victim.txt"
    os.symlink(victim, dl / "report.txt")
    sess = BrowserSession(download_dir=str(dl))

    class DL:
        suggested_filename = "report.txt"
        url = "https://example.com/report.txt"

        def save_as(self, path):
            with open(path, "w") as fh:
                fh.write("data")

        def failure(self):
            return None

    sess._on_download(DL())
    assert not victim.exists()
    assert sess._downloads and sess._downloads[0]["saved"] is True
    assert sess._downloads[0]["filename"] != "report.txt"


class _Loc:
    def __init__(self, count=1):
        self._count = count
        self.first = self

    def count(self):
        return self._count

    def wait_for(self, **k):
        raise RuntimeError(S)

    def evaluate(self, js):
        return False

    def select_option(self, **k):
        raise RuntimeError(S)

    def click(self, **k):
        raise RuntimeError(S)


class _Page:
    url = "https://example.com/"

    def __init__(self, loc=None, on_fail=False):
        self.loc = loc or _Loc()
        self.on_fail = on_fail

    def title(self):
        return "t"

    def route(self, *a):
        pass

    def on(self, *a):
        if self.on_fail:
            raise RuntimeError(S)

    def close(self):
        pass

    def locator(self, sel):
        return self.loc

    def get_by_text(self, text, exact=False):
        return self.loc

    def wait_for_load_state(self, **k):
        pass


def test_error_echo_and_raw_exceptions_neutral():
    sess = BrowserSession(page_factory=lambda: _Page())
    sess._ensure()
    for fn in (lambda: sess.wait_for(text=S),
               lambda: sess.select_option(selector="#s", value=S),
               lambda: sess.click(selector="#s")):
        with pytest.raises(BrowserError) as exc:
            fn()
        assert S not in str(exc.value)
    sess0 = BrowserSession(page_factory=lambda: _Page(_Loc(count=0)))
    sess0._ensure()
    with pytest.raises(BrowserError) as exc:
        sess0.click(selector="#" + S)
    assert S not in str(exc.value)


def test_attach_event_wiring_failure_refused():
    sess = BrowserSession(page_factory=lambda: _Page(on_fail=True))
    with pytest.raises(BrowserError):
        sess._ensure()
    assert sess._pages == []
