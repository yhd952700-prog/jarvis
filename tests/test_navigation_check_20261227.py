"""navigation-check guards: desktop browser navigation + breadcrumb."""
import pytest

from src.ai.desktop_control.controller import DesktopController
from src.ai.desktop_control.models import BlockedError
from src.ai.desktop_control.service import DesktopSessionService
from src.ai.knowledge.service import _breadcrumb
from src.computer import guard
from src.computer.backends.browser import BrowserComputerBackend
from src.computer.backends.fake import FakeComputerBackend

SECRET = "SECRET-NAV-VALUE"


def test_check_url_only_http_no_credentials():
    for bad in ["javascript:alert(1)", "file:///etc/passwd",
                "data:text/html,x", "https://user:pass@example.com/",
                "https://exam ple.com/", "x" * 9000,
                {"api_key": SECRET}, 123, "", "example.com"]:
        with pytest.raises(BlockedError):
            guard.check_url(bad)
    guard.check_url("https://example.com/path?q=1")


def test_controller_rejects_non_http_and_accepts_trailing_slash():
    ctl = DesktopController(browser=FakeComputerBackend(),
                            approver=lambda k, p: True)
    for bad in ["javascript:alert(1)", "file:///etc/passwd",
                {"api_key": SECRET}]:
        with pytest.raises(BlockedError):
            ctl.browser_navigate(bad)
        assert SECRET not in str(ctl.audit[-1].params)
    class Redirect(FakeComputerBackend):
        def navigate(self, url):
            self.url = "https://example.com/"
            self.title = "T"
    ctl2 = DesktopController(browser=Redirect(),
                             approver=lambda k, p: True)
    result = ctl2.browser_navigate("https://example.com")
    assert result.ok and result.detail["url"] == "https://example.com/"
    assert not ctl2.paused


def test_controller_garbage_state_neutral_no_secret():
    class Garbage(FakeComputerBackend):
        def navigate(self, url):
            pass
        def state(self):
            return {"url": {"api_key": SECRET}, "title": [SECRET]}
    ctl = DesktopController(browser=Garbage(), approver=lambda k, p: True)
    with pytest.raises(Exception) as exc:
        ctl.browser_navigate("https://example.com/")
    assert SECRET not in str(exc.value)
    assert SECRET not in str(ctl.audit[-1].params)
    assert SECRET not in str(ctl.audit[-1].error)
    assert SECRET not in str(ctl.pause_reason)


def test_page_state_evil_dict_blocked_not_crash():
    class Evil(dict):
        def get(self, k, d=None):
            raise RuntimeError(SECRET)
    with pytest.raises(BlockedError) as exc:
        guard.check_page_state(Evil())
    assert SECRET not in str(exc.value)
    guard.check_page_state({"title": {"captcha": 1}})


def test_breadcrumb_cycle_and_garbage_rows():
    cats = {"a": {"name": "A", "parent_id": "b"},
            "b": {"name": "B", "parent_id": "a"}}
    assert _breadcrumb(cats, "a") == ["B", "A"]
    assert _breadcrumb({"a": {"parent_id": None}}, "a") == []
    assert _breadcrumb(
        {"a": {"name": {"api_key": SECRET}, "parent_id": None}},
        "a") == []
    assert _breadcrumb(
        {"a": {"name": "x" * 100000, "parent_id": None}}, "a") == []
    assert _breadcrumb(
        {"a": {"name": "A", "parent_id": ["x"]}}, "a") == ["A"]
    assert _breadcrumb({"a": {"name": "A", "parent_id": None}},
                       ["x"]) == []
    assert _breadcrumb("garbage", "a") == []
    assert _breadcrumb({"a": "garbage"}, "a") == []
    ok = {"a": {"name": "Root", "parent_id": None},
          "b": {"name": "Child", "parent_id": "a"}}
    assert _breadcrumb(ok, "b") == ["Root", "Child"]


def test_dispatch_and_adapter_and_fake_shapes():
    seen = []
    class Ctl:
        def browser_navigate(self, url):
            seen.append(url)
    DesktopSessionService._DISPATCH["browser_navigate"](
        Ctl(), {"url": {"api_key": SECRET}})
    assert seen == [""] and SECRET not in str(seen)

    class Sess:
        started = True
        def navigate(self, url):
            seen.append(url)
        def click(self, selector): pass
        def fill(self, selector, text): return {"filled": True}
        def state(self): return {}
        def close(self): pass
    backend = BrowserComputerBackend(session=Sess())
    with pytest.raises(Exception):
        backend.navigate("javascript:alert(1)")
    assert "javascript:alert(1)" not in seen

    fake = FakeComputerBackend(pages={
        "https://x/": {"title": {"api_key": SECRET},
                       "text": [SECRET],
                       "elements": {"#a": "garbage", "#b": {}}}})
    fake.navigate("https://x/")
    state = fake.state()
    assert state["title"] == "" and SECRET not in str(state)
