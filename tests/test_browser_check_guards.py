"""Browser-check guards: residual shape judgement fail-closed.

Before this batch garbage shapes crashed raw (classify meta str,
navigate url list, wait timeout str/NaN, save path int), echoed
repr into errors (wait_until/action/approval record containers,
javascript: URL), bool tab index switched tabs, container fill
value was held as a list secret then crashed redaction after the
fill, dispatch str()-ified host identity (space 0 dropped Space
isolation, agent 123 became session "123"), approval consume
received repr def_id, and secret-hold redaction missed dict keys,
sets and bytes.
"""
from __future__ import annotations

import pytest

from src.ai.tools import browser_tools as bt
from src.ai.tools.browser_tools import (
    BrowserError,
    BrowserSession,
    classify_sensitive_field,
)

SECRET = "SECRETZZ-browser-check"


class _Locator:
    def __init__(self, meta=None, is_submit=False):
        self.meta = meta or {"type": "password"}
        self.is_submit = is_submit
        self.filled = None
        self.clicked = 0
        self.selected = None

    @property
    def first(self):
        return self

    def count(self):
        return 1

    def wait_for(self, **kw):
        return None

    def evaluate(self, js):
        if "autocomplete" in js:
            return self.meta
        if "e.form" in js:
            return self.is_submit
        if "href" in js:
            return ""
        return {"tag": "button", "text": "Go"}

    def fill(self, value, timeout=None):
        self.filled = value

    def input_value(self, timeout=None):
        return self.filled

    def click(self, timeout=None):
        self.clicked += 1

    def select_option(self, value=None, label=None, timeout=None):
        self.selected = value or label
        return [self.selected]


class _Page:
    url = "https://example.test/"

    def __init__(self, locator):
        self._locator = locator

    def title(self):
        return "t"

    def locator(self, selector):
        return self._locator

    def wait_for_load_state(self, *a, **kw):
        return None

    def bring_to_front(self):
        return None


def _session(locator=None):
    sess = BrowserSession()
    page = _Page(locator or _Locator())
    sess._ensure = lambda: page  # noqa: SLF001
    sess._page = page  # noqa: SLF001
    sess._pages = [page, page]  # noqa: SLF001
    return sess, page


def test_classify_meta_garbage_fail_closed_no_crash():
    assert classify_sensitive_field("password")["sensitive"] is True
    assert classify_sensitive_field({"type": ["password"]})["sensitive"]
    assert classify_sensitive_field(
        {"name": ["x", SECRET]})["sensitive"] is True
    assert classify_sensitive_field({}) == {
        "sensitive": False, "kind": ""}
    assert classify_sensitive_field({"type": "text", "name": "city"}) == {
        "sensitive": False, "kind": ""}


def test_constructor_and_handle_shapes_refused():
    # "false" must never mean headed; garbage lands headless (safer).
    assert BrowserSession(headless="false")._headless is True  # noqa: SLF001
    assert BrowserSession(headless=False)._headless is False  # noqa: SLF001
    for kw in ({"cdp_endpoint": ["ws://x", SECRET]},
               {"channel": ["msedge"]},
               {"executable_path": 123},
               {"download_dir": 123},
               {"storage_state_path": 123},
               {"profile_base": 123},
               {"space_id": ["sp"]},
               {"agent_id": 123},
               {"page_factory": "not-callable"}):
        with pytest.raises(BrowserError) as exc:
            BrowserSession(**kw)
        assert SECRET not in str(exc.value)
    with pytest.raises(BrowserError):
        BrowserSession().save_storage_state(123)
    with pytest.raises(BrowserError):
        bt.BotBrowserHandle(["bot", SECRET])
    with pytest.raises(BrowserError):
        bt.BotBrowserHandle("bot", space_id=0)


def test_navigate_wait_read_garbage_refused_without_echo():
    sess, _ = _session()
    for call in (
            lambda: sess.navigate(["https://example.test", SECRET]),
            lambda: sess.navigate("https://example.test",
                                  wait_until=["load", SECRET]),
            lambda: sess.navigate(f"javascript:alert('{SECRET}')"),
            lambda: sess.navigate("https://example.test/\ud800"),
            lambda: sess.wait_for(selector=["#x", SECRET]),
            lambda: sess.wait_for(selector="#x", timeout_ms="abc"),
            lambda: sess.wait_for(selector="#x", timeout_ms=float("nan")),
            lambda: sess.wait_for(selector="#x", timeout_ms=float("inf")),
            lambda: sess.wait_for(selector="#x", timeout_ms=True),
            lambda: sess.wait_for(text=["hi", SECRET], state=["visible"]),
            lambda: sess.read(selector=["#x", SECRET])):
        with pytest.raises(BrowserError) as exc:
            call()
        assert SECRET not in str(exc.value)


def test_index_bool_and_garbage_never_act():
    loc = _Locator()
    sess, page = _session(loc)
    sess._snapshot = {"url": page.url, "elements": [  # noqa: SLF001
        {"selector": "#a", "tag": "button", "text": "Go"},
        {"selector": "#b", "tag": "button", "text": "Go"}]}
    for bad in (True, "1", 1.0, [1]):
        with pytest.raises(BrowserError):
            sess.click(index=bad)
        with pytest.raises(BrowserError):
            sess.switch_tab(bad)
        with pytest.raises(BrowserError):
            sess.close_tab(bad)
    assert loc.clicked == 0
    for bad in ("0", 0.0, [0]):
        out = bt.browser_click(index=bad, session=sess)
        assert out["success"] is False
        out = bt.browser_tabs(action="switch", index=bad, session=sess)
        assert out["success"] is False
    out = bt.browser_tabs(action=["list", SECRET], session=sess)
    assert out["success"] is False and SECRET not in str(out)
    assert loc.clicked == 0


def test_fill_select_container_value_never_filled_or_held():
    loc = _Locator()
    sess, _ = _session(loc)
    for bad in ([SECRET], 12345, {"v": SECRET}):
        with pytest.raises(BrowserError) as exc:
            sess.fill("#pw", bad)
        assert SECRET not in str(exc.value)
    assert loc.filled is None
    assert sess._held_secrets == []  # noqa: SLF001
    with pytest.raises(BrowserError):
        sess.fill(["#pw", SECRET], "x")
    with pytest.raises(BrowserError) as exc:
        sess.select_option("#s", [SECRET])
    assert SECRET not in str(exc.value)
    assert loc.selected is None
    # Legit sensitive fill still held + redacted.
    out = sess.fill("#pw", SECRET)
    assert out["value"] == "[redacted]" and SECRET not in str(out)


def test_dispatch_identity_garbage_refused_no_session():
    bt.close_all_bot_sessions()
    for kwargs in ({"space_id": 0, "agent_id": "bot"},
                   {"space_id": False, "agent_id": "bot"},
                   {"space_id": ["sp"], "agent_id": "bot"},
                   {"agent_id": 123},
                   {"agent_id": ["bot", SECRET]}):
        with pytest.raises(BrowserError) as exc:
            bt._dispatch(None, kwargs, lambda s: s)  # noqa: SLF001
        assert SECRET not in str(exc.value)
    assert bt._bot_sessions == {}  # noqa: SLF001


def test_approval_shapes_no_repr_consume():
    out = bt.browser_submit(approval_id=["ap", SECRET],
                            session=BrowserSession(), store=object())
    assert out["success"] is False and SECRET not in str(out)

    class _Store:
        def __init__(self, record):
            self.record = record
            self.consume_kwargs = None

        def get_approval(self, approval_id):
            return self.record

        def consume_approval(self, approval_id, **kw):
            self.consume_kwargs = kw
            return True

    for record in (
            {"status": ["approved", SECRET],
             "operation": "browser.submit", "expires_at": 9999999999},
            {"status": "approved",
             "operation": ["browser.submit", SECRET],
             "expires_at": 9999999999}):
        ok, _status, error = bt.verify_browser_approval(
            "ap-1", store=_Store(record))
        assert ok is False and SECRET not in error

    loc = _Locator(is_submit=True)
    sess, _ = _session(loc)
    store = _Store({
        "status": "approved", "operation": "browser.submit",
        "expires_at": 9999999999, "def_id": ["d", SECRET],
        "owner_account_id": 123, "submitted_by": None})
    out = sess.submit("ap-1", selector="#go", store=store)
    assert out["submitted"] is True
    assert SECRET not in str(store.consume_kwargs)
    assert store.consume_kwargs["def_id"] == ""
    assert store.consume_kwargs["owner_account_id"] == ""


def test_redaction_covers_keys_sets_bytes_evidence():
    sess, _ = _session()
    sess._hold_secret(SECRET)  # noqa: SLF001
    out = sess._redact_obj({  # noqa: SLF001
        SECRET: 1, "a": {SECRET}, "b": frozenset({SECRET}),
        "c": SECRET.encode(), "d": (SECRET,)})
    assert SECRET not in str(out)
    sess._record("x", True, {SECRET: "v"})  # noqa: SLF001
    assert SECRET not in str(sess.evidence())
    # Non-string held values are never held (redaction cannot crash).
    sess._hold_secret([SECRET])  # noqa: SLF001
    assert sess._held_secrets == [SECRET]  # noqa: SLF001
