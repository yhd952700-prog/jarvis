"""browser-check-b guards: page/download/storage/summary shapes."""
import pytest

from src.ai.tools import browser_tools as bt
from src.ai.tools.browser_tools import BrowserError, BrowserSession

S = "SECRETXYZ"


class _Page:
    url = {"k": S}

    def title(self):
        return ["t", S]

    def screenshot(self, type=None):
        return [137, 80, 78, 71]

    def route(self, *a):
        pass

    def on(self, *a):
        pass

    def close(self):
        pass

    def locator(self, sel):
        raise AssertionError(sel)


def _session(page=None):
    s = BrowserSession(page_factory=lambda: page or _Page())
    s._ensure()
    return s


def test_page_shape_garbage_never_rides_exits():
    s = _session()
    assert s.state()["url"] == "" and s.state()["title"] == ""
    tab = s.tabs()["tabs"][0]
    assert tab["url"] == "" and tab["title"] == ""
    with pytest.raises(BrowserError):
        s.screenshot_png()  # list-of-ints is not a PNG


def test_download_record_judged_and_tampered_lists():
    s = _session()

    class DL:
        suggested_filename = {"x": S}
        url = {"u": S}

        def failure(self):
            return "fail " + S + "x" * 5000

    s._hold_secret(S)
    s._on_download(DL())
    rec = s.downloads()["downloads"][0]
    assert rec["url"] == "" and S not in rec["failure"]
    assert len(rec["failure"]) <= 200
    s._downloads = "abc"
    assert s.downloads() == {"downloads": [], "count": 0}
    s._evidence = "abc"
    assert s.evidence()["actions"] == []
    s._record("x", True, "not-a-dict")
    assert s.evidence()["action_count"] == 1


def test_storage_state_shape_and_counts_honest(tmp_path):
    s = BrowserSession(storage_state_path=tmp_path / "state")

    class Ctx:
        def storage_state(self):
            return {"cookies": "abc", "origins": {"a": 1}}

    s._context = Ctx()
    with pytest.raises(BrowserError):
        s.save_storage_state()
    assert not (tmp_path / "state").exists()

    class Ctx2:
        def storage_state(self):
            return {"cookies": [{"name": "a", "value": "v"}], "origins": []}

    s._context = Ctx2()
    out = s.save_storage_state()
    assert out == {"saved": True, "cookies": 1, "origins": 0}
    assert s._load_storage_state()["cookies"][0]["name"] == "a"


def test_read_elements_navigate_garbage_fail_closed(monkeypatch):
    monkeypatch.setattr(bt, "_assert_browsable", lambda u: None)

    class Loc:
        def count(self):
            return 1

        def inner_text(self, timeout=None):
            return {"t": S}

        def evaluate_all(self, js):
            return {"href": S}

    class Page(_Page):
        url = "https://example.com/"

        def title(self):
            return "T"

        def locator(self, sel):
            return Loc()

        def evaluate(self, js, arg=None):
            return {"bad": S}

        def goto(self, *a, **k):
            return type("R", (), {"status": {"s": S}})()

    s = _session(Page())
    with pytest.raises(BrowserError):
        s.read()
    with pytest.raises(BrowserError):
        s.elements()
    out = s.navigate("https://example.com/")
    assert out["status"] is None and S not in repr(out)


def test_factory_summary_handle_garbage():
    for fac in (lambda: None, lambda: "page", lambda: 42):
        s = BrowserSession(page_factory=fac)
        with pytest.raises(BrowserError):
            s._ensure()
        assert not s.started

    class H:
        started = "false"

        class _session:
            _pages = "abc"
            _downloads = None

    bt._bot_sessions["x"] = H()
    try:
        out = bt.browser_sessions_summary()
    finally:
        bt._bot_sessions.pop("x", None)
    assert out["sessions_started"] == 0
    assert out["tabs"] == 0 and out["downloads"] == 0

    h = bt.BotBrowserHandle.__new__(bt.BotBrowserHandle)
    from concurrent.futures import ThreadPoolExecutor
    h._executor = ThreadPoolExecutor(max_workers=1)
    h._closed = "false"
    try:
        assert h._run(lambda: 1, 5) == 1  # "false" is not closed
        with pytest.raises(BrowserError):
            h._run(lambda: 1, "5")
        with pytest.raises(BrowserError):
            h._run("not-callable", 5)
    finally:
        h._executor.shutdown(wait=False)


def test_snapshot_and_submit_count_tamper():
    class Page(_Page):
        url = "https://example.com/"

        def title(self):
            return "T"

        def locator(self, sel):
            raise AssertionError("garbage selector must not reach page")

    s = _session(Page())
    s._snapshot = {"url": "https://example.com/", "elements": "abc"}
    with pytest.raises(BrowserError):
        s._resolve_index_locked(s._page, 0)
    s._snapshot = {"url": "https://example.com/",
                   "elements": [{"selector": {"x": S}}]}
    with pytest.raises(BrowserError):
        s._resolve_index_locked(s._page, 0)

    class Loc:
        def count(self):
            return "3"

    class Page2(Page):
        def locator(self, sel):
            return Loc()

    assert s._find_submit_locked(Page2()) is None
