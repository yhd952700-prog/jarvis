"""automation-check-b guards: garbage verdicts/tickets/tools args
must fail closed, never execute/register/close-all or ride secrets."""
import json

from src.automation.audit import AutomationAudit
from src.automation.contracts import (
    AutomationActionResult, BackendKind, Observation)
from src.automation.confirm import SqliteConfirmationBroker
from src.automation.estop import EmergencyStop
from src.automation.gate import GateDecision
from src.automation.sessions import AutomationSession
from src.automation.tools import build_automation_tools

SECRET = "sk-" "probe-secret-1234567890"


import pytest


@pytest.fixture(autouse=True)
def _no_sidecar_latch(monkeypatch):
    # Emergency-stop triggers must not latch the real sidecar
    # for later tests in the same process.
    monkeypatch.setattr(
        "src.dual_engine.computer.emergency_stop_default_sidecar",
        lambda: {"latched": False, "state": "test"})


def _decision(**over):
    base = dict(allowed=True, reason="ok", assembly_open=True,
                backend_open=True, principal_open=True,
                backend_kind=BackendKind.NATIVE,
                principal_kind="human", space_open=True,
                space_id="s1")
    base.update(over)
    return GateDecision(**base)


class _Gate:
    def __init__(self, decision):
        self.decision = decision

    def evaluate(self, principal, metadata=None, space_id=""):
        return self.decision


def test_garbage_gate_decision_registers_no_tools():
    for over in ({"allowed": "false"}, {"allowed": 1},
                 {"allowed": [SECRET]},
                 {"assembly_open": False},
                 {"backend_open": "false"},
                 {"principal_open": 1}, {"space_open": "false"},
                 {"backend_kind": [SECRET]},
                 {"principal_kind": [SECRET]},
                 {"principal_kind": "service"},
                 {"space_id": [SECRET]}, {"reason": [SECRET]}):
        tools = build_automation_tools(
            "alice", space_id="s1", gate=_Gate(_decision(**over)))
        assert tools == [], over
    assert build_automation_tools(
        "alice", space_id="s1", gate=_Gate(_decision())) != []
    assert build_automation_tools(
        "alice", space_id="s1", gate=_Gate({"allowed": True})) == []
    assert build_automation_tools(
        "alice", space_id="s1", gate=_Gate(None)) == []


class _Registry:
    def __init__(self):
        self.closed_all = 0
        self.closed = []

    def close(self, sid, principal=None):
        self.closed.append(sid)
        return False

    def close_all(self, principal=None):
        self.closed_all += 1
        return 3

    def status(self, principal=None):
        return {"principal": principal, "sessions": []}

    def freeze_all(self, reason):
        return 0


def test_tool_args_garbage_never_close_all_or_ride_secret():
    registry = _Registry()
    tools = build_automation_tools(
        "alice", space_id="s1", gate=_Gate(_decision()),
        registry=registry, broker=object(), audit=object(),
        estop=EmergencyStop())
    close = [t for t in tools if t.name.endswith("close")][0]
    for arg in (0, False, [], {"api_key": SECRET}, 123, "x" * 5000):
        registry.closed_all = 0
        registry.closed = []
        out = close.fn(arg)
        assert registry.closed_all == 0, arg
        assert SECRET not in out
    registry.closed_all = 0
    assert json.loads(close.fn())["closed"] == 3
    assert registry.closed_all == 1
    emergency = [t for t in tools if "emergency" in t.name][0]
    assert SECRET not in emergency.fn({"api_key": SECRET})
    open_tool = [t for t in tools if t.name.endswith("open")][0]
    assert SECRET not in open_tool.fn({"api_key": SECRET})


def test_estop_exception_and_tampered_state():
    def bad(combo):
        raise RuntimeError(SECRET)

    estop = EmergencyStop(registrar=bad)
    registration = estop.register()
    assert registration.registered is False
    assert SECRET not in json.dumps(registration.attempts)
    estop._registration = "garbage"
    assert estop.register().registered is False
    assert estop.unregister()["unregistered"] is False
    estop._event = "false"
    assert estop.active is True  # garbage state reads stopped
    report = estop.trigger({"api_key": SECRET})
    assert SECRET not in json.dumps(report, default=str)


class _Store:
    def __init__(self):
        self.events = []

    def log_event(self, **kw):
        self.events.append(kw)
        return type("E", (), {"event_id": "e1"})()


def test_audit_param_key_and_fingerprint_not_plaintext():
    store = _Store()
    audit = AutomationAudit(store=store)
    audit.record_action(
        principal="alice", session_id="s1", step_no=1, action="click",
        outcome="allow",
        params={SECRET: 1, "nested": {SECRET: 2}, "api_key": SECRET},
        fingerprint=SECRET)
    assert SECRET not in json.dumps(store.events, default=str)
    audit.record_action(
        principal="alice", session_id="s1", step_no=1, action="click",
        outcome="allow", params={"x": 0.5},
        fingerprint="a" * 64)
    assert store.events[-1]["details"]["action_fingerprint"] == "a" * 64


class _Backend:
    kind = None

    def __init__(self):
        self.executed = 0

    def observe(self, scope):
        return Observation()

    def execute(self, plan):
        self.executed += 1
        result = AutomationActionResult(
            status="executed", action=plan.action, ok=True)
        result.detail = {"api_key": SECRET}
        return result


class _Guard:
    tripped = False
    consecutive_failures = 0

    def __init__(self, decision):
        self.decision = decision

    def check(self, plan, observation):
        return self.decision

    def record_attempt(self):
        pass

    def record_success(self):
        pass

    def record_failure(self):
        pass


def _session(tmp_path, guard):
    backend = _Backend()
    session = AutomationSession(
        principal="alice", principal_kind="human", backend=backend,
        guard=guard,
        broker=SqliteConfirmationBroker(str(tmp_path / "t.db")),
        audit=AutomationAudit(store=_Store()), estop=EmergencyStop())
    return session, backend


def test_guard_false_string_and_garbage_ticket_never_execute(tmp_path):
    for decision in (
            type("D", (), {"allowed": "false", "reason": SECRET,
                           "message": SECRET,
                           "detail": {"api_key": SECRET}})(),
            None, "false", {"allowed": True}):
        session, backend = _session(tmp_path, _Guard(decision))
        plan = session.plan("click")
        ticket = session.request_confirmation(plan)
        result = session.execute(plan, ticket)
        assert backend.executed == 0
        assert result.ok is False
        assert SECRET not in json.dumps(result.detail, default=str)
        assert SECRET not in (result.error or "")
    ok = type("D", (), {"allowed": True, "reason": "",
                        "message": "", "detail": {}})()
    for ticket in (None, "x", {"ticket": SECRET}, 123):
        session, backend = _session(tmp_path, _Guard(ok))
        plan = session.plan("click")
        result = session.execute(plan, ticket)
        assert backend.executed == 0
        assert result.ok is False
        assert SECRET not in (result.error or "")


def test_result_detail_secret_cleaned(tmp_path):
    ok = type("D", (), {"allowed": True, "reason": "",
                        "message": "", "detail": {}})()
    session, backend = _session(tmp_path, _Guard(ok))
    plan = session.plan("click")
    ticket = session.request_confirmation(plan)
    result = session.execute(plan, ticket)
    assert backend.executed == 1
    assert result.ok is True
    assert SECRET not in json.dumps(result.detail, default=str)
