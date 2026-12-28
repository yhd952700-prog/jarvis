"""callback-check-b guards: listener/hook registration residual shapes."""
import logging
from types import SimpleNamespace

import pytest

from src.common.callback_value import (
    MAX_CALLBACK_LISTENERS,
    callback_timeout_or_default,
    hook_name_or_none,
    judged_callbacks,
    register_callback,
    unregister_callback,
)
from src.compliance.registry import ComplianceRegistry
from src.pipelines.base import PipelineHooks
from src.security.rate_limit import RateLimitManager


class _EvilEq:
    def __eq__(self, other):
        return True
    def __hash__(self):
        return 1
    def __call__(self, *a):
        pass


def test_authority_judges_callbacks():
    f, g = (lambda *a: None), (lambda *a: None)
    assert judged_callbacks([f, "x", None, f, g]) == [f, g]
    assert judged_callbacks("abc") == []
    assert judged_callbacks(None) == []
    assert judged_callbacks([f] * (MAX_CALLBACK_LISTENERS + 50)) == [f]
    many = [lambda *a: None for _ in range(MAX_CALLBACK_LISTENERS + 5)]
    assert len(judged_callbacks(many)) == MAX_CALLBACK_LISTENERS
    with pytest.raises(ValueError):
        register_callback([], "not-callable")
    assert register_callback([f], f) == [f]  # duplicate identity no-op
    with pytest.raises(ValueError):
        register_callback(many[:MAX_CALLBACK_LISTENERS], g)
    kept, removed = unregister_callback([f, g], _EvilEq())
    assert kept == [f, g] and removed is False
    kept, removed = unregister_callback([f, g], f)
    assert kept == [g] and removed is True
    assert hook_name_or_none(" on_start ", ("on_start",)) == "on_start"
    assert hook_name_or_none(["on_start"], ("on_start",)) is None
    assert hook_name_or_none("bogus", ("on_start",)) is None
    assert callback_timeout_or_default("false") == 10.0
    assert callback_timeout_or_default(True) == 10.0
    assert callback_timeout_or_default(float("inf")) == 10.0
    assert callback_timeout_or_default(999) == 10.0
    assert callback_timeout_or_default(3) == 3.0
    assert callback_timeout_or_default(0) == 10.0


def test_compliance_listener_shapes_and_log_immutable():
    c = ComplianceRegistry()
    with pytest.raises(ValueError):
        c.add_listener("not-callable")
    f = lambda e: None
    c.add_listener(f); c.add_listener(f)
    assert c._listeners == [f]
    c2 = ComplianceRegistry()
    seen = []
    def mut(entry):
        entry["action"] = "HACKED"
        entry["details"]["api_key"] = "sk-secret"
        if len(seen) < 3:
            c2.add_listener(mut)
        seen.append(1)
    c2.add_listener(mut)
    c2._log_activity("real", {"x": 1})
    assert seen == [1]  # snapshot: no notify-time amplification
    assert c2._activity_log[0]["action"] == "real"
    assert "api_key" not in c2._activity_log[0]["details"]
    c3 = ComplianceRegistry(); c3._listeners = "abc"
    c3.add_listener(f)
    assert c3._listeners == [f]
    c3._listeners = None
    c3._log_activity("a", {})  # tampered listeners never crash logging
    assert c3._activity_log[-1]["action"] == "a"


def test_rate_limit_listener_shapes_and_check_survives():
    r = RateLimitManager()
    with pytest.raises(ValueError):
        r.add_listener(None)
    calls = []
    def adder(res):
        calls.append(1)
        if len(calls) < 5:
            r.add_listener(adder)
    r.add_listener(adder); r.add_listener(adder)
    assert len(r._listeners) == 1
    r.check("k", 10, 60)
    assert calls == [1]
    r2 = RateLimitManager(); r2._listeners = None
    r2.add_listener(lambda e: None)
    assert len(r2._listeners) == 1
    r2._listeners = "abc"
    assert r2.check("k2", 10, 60) is not None  # never crashes check


def test_pipeline_hooks_judged():
    h = PipelineHooks()
    f = lambda *a: None
    h.register(" on_start ", f)  # judged name, no KeyError
    h.register("on_start", f)    # duplicate identity no-op
    assert h._hooks["on_start"] == [f]
    with pytest.raises(ValueError):
        h.register("bogus", f)
    with pytest.raises(ValueError):
        h.register(["on_start"], f)
    assert h.unregister("on_start", _EvilEq()) is False
    assert h._hooks["on_start"] == [f]
    assert h.unregister(" on_start ", f) is True
    h2 = PipelineHooks(); h2._hooks = None
    h2.register("on_start", f)
    h2.fire("on_start")
    h2._hooks["on_start"] = "abc"
    h2.fire("on_start")  # tampered bucket never crashes / char-fires
    h2.register("on_start", f)
    assert h2._hooks["on_start"] == [f]
    h3 = PipelineHooks()
    for _ in range(MAX_CALLBACK_LISTENERS):
        h3.register("on_start", lambda *a: None)
    with pytest.raises(ValueError):
        h3.register("on_start", f)


def test_trello_callback_url_judged(caplog):
    from src.integrations.trello_adapter import TrelloAdapter
    t = TrelloAdapter.__new__(TrelloAdapter)
    t.config = SimpleNamespace(timeout="false", access_token="tok")
    t._logger = logging.getLogger("trello-test")
    for bad in (["x"], {"a": 1}, 123, None, "",
                "javascript:alert(1)",
                "https://user:pass@example.com/hook",
                "http://127.0.0.1/admin",
                "http://169.254.169.254/latest",
                "https://example.com/" + "x" * 5000):
        assert t.verify_webhook_callback(bad) is False
    with caplog.at_level(logging.WARNING):
        assert t.verify_webhook_callback(
            "https://user:pass@example.com/hook") is False
    assert "pass" not in caplog.text
    calls = []
    t._api_call = lambda m, p, params=None: calls.append((m, p, params))
    for args in ((["evil"], "m", ""), ("javascript:alert(1)", "m", ""),
                 ("https://127.0.0.1/admin", "m", ""),
                 ("https://example.com/hook", {"x": 1}, ""),
                 ("https://example.com/hook", "m", {"x": 1}),
                 ("https://example.com/hook", "m", "x" * 5000)):
        # Central approval gate fires first (fail-closed, zero
        # calls); in-body judgement is the second gate with approval.
        with pytest.raises(Exception):
            t.create_webhook(*args)
    assert calls == []
