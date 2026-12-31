"""Broker check guards (2026-12-26): approval/policy/executor shapes.

Probe-proven before fix: approvals.consume() returning the string
"false" read truthy and EXECUTED a deferred command; a list
granted_id crashed submit; a garbage policy decision crashed
submit; a policy could swap in a different request so audit showed
another command; executor exit_code containers rode into audit;
local-proof wait timeout inf hung forever / str crashed.
"""
import pytest

from src.ai.host_command.approval import ApprovalInterface
from src.ai.host_command.broker import HostCommandBroker
from src.ai.host_command.capability import (
    CapabilityCatalog, HostCommandCapability)
from src.ai.host_command.enablement import ENV_VAR, reload
from src.ai.host_command.harness import FakeExecutor
from src.ai.host_command.models import (
    DecisionOutcome, HostCommandDecision, HostCommandRequest)
from src.ai.host_command.policy import CapabilityBasedPolicy


@pytest.fixture(autouse=True)
def _gate(monkeypatch):
    monkeypatch.setenv(ENV_VAR, "true")
    reload()
    yield
    reload()


def _mk(**kw):
    cat = CapabilityCatalog()
    cat.register(HostCommandCapability(
        "git", program="git", arg_patterns=["*"]))
    args = dict(catalog=cat, policy=CapabilityBasedPolicy(),
                approvals=ApprovalInterface(), executor=FakeExecutor(),
                event_sink=lambda e, x: None)
    args.update(kw)
    return HostCommandBroker(**args)


class _Defer:
    def evaluate(self, req, cat):
        return HostCommandDecision(DecisionOutcome.DEFER, "defer", req)


def test_consume_false_string_never_executes():
    class Appr:
        def granted_id_for(self, req):
            return "abc123"

        def consume(self, gid):
            return "false"

        def request(self, req, reason):
            class R:
                approval_id = "new123"
            return R()

    ex = FakeExecutor()
    dec = _mk(policy=_Defer(), approvals=Appr(), executor=ex).submit(
        HostCommandRequest(command="git status"))
    assert dec.outcome is DecisionOutcome.DEFER
    assert ex.calls == []


def test_garbage_granted_id_and_request_id_fail_closed():
    class Appr:
        def granted_id_for(self, req):
            return ["x"]

        def consume(self, gid):  # pragma: no cover - must not run
            raise AssertionError

        def request(self, req, reason):
            return None

    events = []
    dec = _mk(policy=_Defer(), approvals=Appr(),
              event_sink=lambda e, x: events.append((e, x))).submit(
        HostCommandRequest(command="git status"))
    assert dec.outcome is DecisionOutcome.DEFER
    assert all(not isinstance(x.get("approval_id"), (dict, list))
               for _e, x in events)


def test_garbage_policy_decision_is_error_not_crash():
    class Garbage:
        def evaluate(self, req, cat):
            return "allow"

    ex = FakeExecutor()
    dec = _mk(policy=Garbage(), executor=ex).submit(
        HostCommandRequest(command="git status"))
    assert dec.outcome is DecisionOutcome.ERROR
    assert ex.calls == []


def test_policy_cannot_swap_request():
    class Swap:
        def evaluate(self, req, cat):
            other = HostCommandRequest(command="git push --force")
            return HostCommandDecision(DecisionOutcome.ALLOW, "ok", other)

    ex = FakeExecutor()
    dec = _mk(policy=Swap(), executor=ex).submit(
        HostCommandRequest(command="git status"))
    assert dec.outcome is DecisionOutcome.ERROR
    assert ex.calls == []


def test_executor_result_shape_cleaned():
    events = []
    broker = _mk(
        executor=lambda req: {"exit_code": {"token": "SECRET"},
                              "stdout": "hi", "approval_id": "x"},
        event_sink=lambda e, x: events.append((e, x)))
    dec = broker.submit(HostCommandRequest(command="git status"))
    assert dec.outcome is DecisionOutcome.ALLOW
    executed = [x for e, x in events if e == "host_command_executed"]
    assert executed and executed[0]["result"]["exit_code"] is None
    assert "approval_id" not in executed[0]["result"]
    audit = [x for e, x in events if e == "host_command_executed_audit"]
    assert audit and audit[0]["exit_code"] is None

    broker2 = _mk(executor=lambda req: "done")
    dec2 = broker2.submit(HostCommandRequest(command="git status"))
    assert dec2.outcome is DecisionOutcome.ERROR


def test_local_proof_wait_timeout_judged():
    from src.gateway.local_proof import _Broker

    broker = _Broker("/tmp/nonexistent-broker-check.sock")
    for bad in ("2", None, float("nan"), float("inf"), True, -1):
        assert broker.wait_until_ready(bad) is False
