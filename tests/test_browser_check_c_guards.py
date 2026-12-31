"""browser-check-c guards: bool verdicts, route/DNS fail-closed,
storage tmp symlink, exact shapes, redact bounds, guard attach."""
import os

import pytest

from src.ai.tools import browser_tools as bt
from src.ai.tools.browser_tools import BrowserError, BrowserSession
from src.common import browser_value as bv

S = "SECRETXYZ"


class _Loc:
    def __init__(self, submit_val=False, href=""):
        self.submit_val = submit_val
        self.href = href
        self.clicked = False

    def wait_for(self, **k):
        pass

    def evaluate(self, js):
        return self.submit_val if "form" in js else self.href

    def click(self, **k):
        self.clicked = True


class _Page:
    url = "https://example.com/"

    def __init__(self, loc=None):
        self.loc = loc or _Loc()

    def title(self):
        return "t"

    def route(self, *a):
        pass

    def on(self, *a):
        pass

    def close(self):
        pass

    def locator(self, sel):
        return self

    @property
    def first(self):
        return self.loc

    def count(self):
        return 1

    def wait_for_load_state(self, **k):
        pass


def _session(loc=None):
    s = BrowserSession(page_factory=lambda: _Page(loc))
    s._ensure()
    return s


def test_consume_and_submit_bool_verdicts_exact():
    class Store:
        def consume_approval(self, *a, **k):
            return "false"

    assert bt._consume_browser_approval(
        "a1", {"def_id": "d"}, Store()) is False

    class SStore:
        def get_approval(self, aid):
            return {"status": "approved",
                    "operation": "browser.submit", "expires_at": None}

        def consume_approval(self, *a, **k):
            return True

    for val in ("false", [], 1, None):
        loc = _Loc(val)
        s = _session(loc)
        with pytest.raises(BrowserError):
            s.submit("a1", selector="#del", store=SStore())
        assert loc.clicked is False


def test_click_submit_and_href_garbage_fail_closed():
    for val in ([], "", 0, None, "false", 1):
        loc = _Loc(val)
        s = _session(loc)
        with pytest.raises(BrowserError):
            s.click("#x")
        assert loc.clicked is False
    for href in ("\x01javascript:alert(1)", "java\nscript:alert(1)",
                 "java\tscript:alert(1)", {"u": S}, 123):
        loc = _Loc(False, href)
        s = _session(loc)
        with pytest.raises(BrowserError):
            s.click("#x")
        assert loc.clicked is False
    loc = _Loc(False, "https://example.com/next")
    _session(loc).click("#x")
    assert loc.clicked is True


def test_route_guard_and_dns_fail_closed(monkeypatch):
    class Route:
        def __init__(self, url):
            self.request = type("R", (), {"url": url})()
            self.action = None

        def abort(self):
            self.action = "abort"

        def continue_(self):
            self.action = "continue"

    for url in ("file:///etc/passwd", "javascript:alert(1)",
                "http://169.254.169.254/", {"u": S}, "", None):
        r = Route(url)
        bt._route_guard(r)
        assert r.action == "abort", url

    class BoomReq:
        @property
        def url(self):
            raise RuntimeError(S)

    r = Route("https://example.com/")
    r.request = BoomReq()
    bt._route_guard(r)
    assert r.action == "abort"
    r = Route("https://example.com/")
    bt._route_guard(r)
    assert r.action == "continue"

    monkeypatch.setattr(bt.socket, "getaddrinfo", lambda *a, **k: [])
    with pytest.raises(BrowserError):
        bt._assert_browsable("http://evil.example/")
    monkeypatch.setattr(
        bt.socket, "getaddrinfo",
        lambda *a, **k: [(2, 1, 6, "", ([S], 80))])
    with pytest.raises(BrowserError):
        bt._assert_browsable("http://evil.example/")


def test_strict_locator_count_judged():
    class Loc:
        def __init__(self, c):
            self.c = c
            self.first = self

        def count(self):
            return self.c

    class Page:
        def __init__(self, c):
            self.c = c

        def locator(self, sel):
            return Loc(self.c)

    s = BrowserSession()
    for c in (1.5, -1, True, "1", None, 0, 2):
        with pytest.raises(BrowserError):
            s._strict_locator(Page(c), "#x")
    assert s._strict_locator(Page(1), "#x") is not None


def test_storage_tmp_symlink_never_overwrites(tmp_path):
    victim = tmp_path / "victim.txt"
    victim.write_text("orig")
    target = tmp_path / "sess.state"
    os.symlink(victim, str(target) + ".tmp")
    s = BrowserSession(storage_state_path=target)

    class Ctx:
        def storage_state(self):
            return {"cookies": [], "origins": []}

    s._context = Ctx()
    assert s.save_storage_state()["saved"] is True
    assert victim.read_text() == "orig"
    # symlink as the state file itself: refused on load
    link = tmp_path / "link.state"
    os.symlink(target, link)
    s2 = BrowserSession(storage_state_path=link)
    with pytest.raises(BrowserError):
        s2._load_storage_state()


def test_exact_shapes_evil_subclasses_never_run_hooks():
    class EvilStr(str):
        def strip(self, *a):
            raise RuntimeError(S)

        def __len__(self):
            raise RuntimeError(S)

    class EvilDict(dict):
        def get(self, k, d=None):
            raise RuntimeError(S)

        def items(self):
            raise RuntimeError(S)

    class EvilList(list):
        def __iter__(self):
            raise RuntimeError(S)

        def __len__(self):
            raise RuntimeError(S)

    assert bv.url_or_none(EvilStr("https://e.com")) is None
    assert bv.label_or_none(EvilStr("x")) is None
    assert bv.page_title_or_empty(EvilStr("t")) == ""
    assert bv.judged_elements([EvilDict()]) == []
    assert bv.download_record_or_none(EvilDict()) is None
    assert bv.evidence_entry_or_none(EvilDict()) is None
    assert bv.judged_links(EvilList([1])) is None
    assert bv.judged_downloads(EvilList([1])) == []
    assert bv.list_len_or_zero(EvilList([1])) == 0
    assert bv.chosen_values(EvilList(["a"])) == []
    assert bv.index_or_none(True) is None


def test_redact_cycle_deep_and_attach_guard_failure():
    s = BrowserSession()
    s._hold_secret(S)
    cyc = {"v": S}
    cyc["self"] = cyc
    out = s._redact_obj(cyc)
    assert S not in str(out)
    deep = cur = {}
    for _ in range(3000):
        cur["a"] = {}
        cur = cur["a"]
    s._redact_obj(deep)  # bounded, no RecursionError

    class BadPage(_Page):
        def route(self, *a):
            raise RuntimeError("no guard")

    s2 = BrowserSession(page_factory=lambda: BadPage())
    with pytest.raises(BrowserError):
        s2._ensure()
