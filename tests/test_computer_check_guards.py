"""computer-check guards (docs/COMPUTER-CHECK-20261226.md)."""
import json
import math
import time

import pytest

from src.automation.contracts import ActionRequest, Observation
from src.computer.backends import ComputerBackendUnavailable, create_computer_backend
from src.computer.backends.agent_desktop import (
    AgentDesktopBackend, _forbidden_param_keys, find_agent_desktop_binary)
from src.computer.backends.browser import BrowserComputerBackend
from src.computer.backends.fake import FakeComputerBackend
from src.computer.guard import (
    ActionRule, Guard, GuardDecision, ParamConstraint, check_page_state,
    check_url, is_always_ask, requires_approval, target_matches)


def req(action="click", target="notepad", params=None):
    return ActionRequest("s1", 1, action, target_ref=target, params=params or {})


def test_guard_allowlist_and_rules_bare_string_not_chars():
    guard = Guard(allowlist="notepad",
                  action_rules=ActionRule(action="click", targets="notepad"))
    assert guard.allowlist == ("notepad",)
    assert guard.check(req(target="n"), None).allowed is False
    assert guard.check(req(), None).allowed is True
    assert Guard(allowlist=[{"token": "x"}, " Editor "]).allowlist == ("editor",)
    assert Guard(allowlist=None).check(req(), None).allowed is False
    rule = Guard(allowlist=["a"], action_rules=[
        ActionRule(action="click", allow_unknown_params="false")]).action_rules[0]
    assert rule.allow_unknown_params is False
    assert target_matches({"x": 1}, "a") is False
    assert target_matches("edit*", "EDITOR-1") is True


def test_guard_forbidden_failure_age_and_clock_fail_closed():
    assert Guard(allowlist=["notepad"], forbidden_markers="password").check(
        req(), None).allowed is True
    assert Guard(allowlist=["password-box"],
                 forbidden_markers="password").check(
                     req(target="password-box"), None).allowed is False
    for markers in (None, ({"x": 1},)):
        # Garbage markers fall back to shipped defaults (fail-closed).
        decision = Guard(allowlist=["password-box"],
                         forbidden_markers=markers).check(
                             req(target="password-box"), None)
        assert decision.allowed is False
    assert Guard(allowlist=["notepad"],
                 forbidden_markers=("",)).check(req(), None).allowed is True
    for limit in (math.nan, "3", True, 0, -1):
        guard = Guard(allowlist=["a"], failure_limit=limit)
        guard.record_failure(); guard.record_failure()
        assert guard.tripped is False
        guard.record_failure()
        assert guard.tripped is True
    old = Observation(captured_at=time.time() - 10000)
    for age in (math.nan, math.inf, "30", -1):
        assert Guard(allowlist=["notepad"], max_observation_age=age).check(
            req(), old).allowed is False
    guard = Guard(allowlist=["notepad"])
    guard.record_attempt("now"); guard.record_attempt(math.nan)
    assert guard.check(req(), None).allowed is True
    assert Guard(allowlist=["notepad"], clock="x").check(req(), None).allowed is True
    assert GuardDecision(allowed="false").allowed is False


def test_guard_param_constraints_judged():
    def check(constraint, params):
        guard = Guard(allowlist=["notepad"], action_rules=[
            ActionRule(action="click", params={"x": constraint})])
        return guard.check(req(params=params), None)
    assert check(ParamConstraint(kind="number", min=math.nan), {"x": 1}).allowed is False
    mutated = req(params={"x": 1})
    object.__setattr__(mutated, "params", {"x": math.inf})
    guard = Guard(allowlist=["notepad"], action_rules=[ActionRule(
        action="click", params={"x": ParamConstraint(
            kind="number", min=0, max=10)})])
    assert guard.check(mutated, None).allowed is False
    assert check(ParamConstraint(kind="string", max_length=2.5),
                 {"x": "a"}).allowed is False
    assert check(ParamConstraint(allowed_values="abc"), {"x": "a"}).allowed is False
    assert check(ParamConstraint(allowed_values="abc"), {"x": "abc"}).allowed is True
    assert check(ParamConstraint(required="false", kind="string"), {}).allowed is True


def test_page_url_approval_shapes_fail_closed():
    with pytest.raises(Exception):
        check_page_state([("title", "ok")])
    check_page_state({"title": {"captcha": 1}})  # container not repr-scanned
    with pytest.raises(Exception) as exc:
        check_url("https://example.test/captcha?token=secret-value")
    assert "secret-value" not in str(exc.value)
    with pytest.raises(Exception):
        check_url({"u": "https://example.test"})
    assert requires_approval({"k": "purchase"}) is True
    assert requires_approval("click", "checkout") is True
    cycle = {}; cycle["self"] = cycle
    assert requires_approval("click", cycle) is False
    assert requires_approval("click", {"opts": {"sudo ": True}}) is True
    assert is_always_ask({"k": "purchase"}) is False


def test_factory_fake_only_true_true():
    for flag in ("false", 1, [True]):
        with pytest.raises(ComputerBackendUnavailable):
            create_computer_backend("fake", allow_fake=flag)
    with pytest.raises(ComputerBackendUnavailable) as exc:
        create_computer_backend({"k": "fake"}, allow_fake=True)
    assert "fake" not in str(exc.value).split("backend")[-1] or "{'" not in str(exc.value)


def _runner(argv, input=None, timeout=None):
    cmd = argv[1]
    data = {"ref": "@s:e1", "value": 1, "property": "x"} if cmd == "get" \
        else {"ref_count": 1}
    return type("P", (), {"returncode": 0, "stdout": json.dumps(
        {"version": "2.7", "ok": True, "command": cmd, "data": data})})()


def test_agent_desktop_shapes():
    assert find_agent_desktop_binary({"p": "/bin/true"}) is None
    with pytest.raises(ValueError):
        AgentDesktopBackend(binary="/bin/true", space_id={"s": "x"})
    backend = AgentDesktopBackend(binary="/bin/true", runner=_runner,
                                  timeout_s=math.nan, estop_active=lambda: False)
    assert backend._timeout_s == 30.0
    cycle = {}; cycle["opts"] = cycle
    assert _forbidden_param_keys(cycle) == set()
    assert _forbidden_param_keys({"opts": {"clipboard"}}) == {"clipboard"}
    for action, params in (
            ("scroll_ref", {"ref": "@s:e1", "dy": "abc"}),
            ("scroll_ref", {"ref": "@s:e1", "dy": True}),
            ("scroll_ref", {"ref": "@s:e1", "dy": 2.9}),
            ("type_ref", {"ref": "@s:e1", "text": {"t": "secret"}}),
            ("open", {"app": {"a": "notepad"}})):
        result = backend.execute(req(action, "@s:e1", params))
        assert result.ok is False, (action, params, result)
    stopped = AgentDesktopBackend(
        binary="/bin/true", runner=_runner,
        estop_active=lambda: (_ for _ in ()).throw(RuntimeError("boom")))
    assert stopped.execute(req("click_ref", "@s:e1", {"ref": "@s:e1"})).ok is False
    assert backend.rollback(request=req("click_ref"),
                            result=type("R", (), {"ok": "false"})()).ok is False


def test_browser_adapter_shapes_no_echo():
    class Session:
        started = "false"
        def navigate(self, url): pass
        def click(self, selector): pass
        def state(self): return {"url": {"u": 1}, "title": ["t"]}
        def read(self): return {"text": {"x": 1}}
        def fill(self, selector, text): return {"value": "other"}
        def close(self): pass
    backend = BrowserComputerBackend(session=Session())
    assert backend.started is False
    assert backend.state()["url"] == "about:blank"
    Session.started = True
    assert backend.state() == {"url": "", "title": "", "text": "", "elements": {}}
    with pytest.raises(Exception) as exc:
        backend.type_text("#pw", "secret-value")
    assert "secret-value" not in str(exc.value) and "#pw" not in str(exc.value)


def test_fake_backend_shapes_and_no_plaintext():
    fake = FakeComputerBackend(width="wide", height=-1, pages={
        "u": {"title": {"t": 1}, "elements": {"#a": "x", "#b": {}}}})
    assert (fake.width, fake.height) == (1280, 800)
    fake.navigate("u")
    assert fake.state()["title"] == ""
    fake.key_press("ctrl")
    assert fake.keys == [["ctrl"]]
    with pytest.raises((TypeError, ValueError)):
        fake.mouse_move(True, 2)
    with pytest.raises((TypeError, ValueError)):
        fake.mouse_click(1, 2, button="middle")
    fake.key_text("secret-value")
    assert b"secret-value" not in fake.screenshot()
    assert "secret-value" not in json.dumps(fake.log)
    with pytest.raises((TypeError, ValueError)):
        fake.key_text({"t": "x"})
    with pytest.raises((LookupError, TypeError, ValueError)):
        fake.click(["#a"])
