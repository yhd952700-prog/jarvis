"""host-check-b: host-command models residual shapes (2026-12-26)."""
import pytest

from src.ai.host_command.models import (
    DecisionOutcome, HostCommandDecision, HostCommandRequest, SandboxSpec)


def test_sandbox_direct_garbage_refused():
    for kw in (dict(network="false"), dict(readonly_fs=1),
               dict(max_cpu_seconds=-5), dict(max_cpu_seconds=float("nan")),
               dict(max_memory_bytes="x"), dict(max_memory_bytes=0),
               dict(cwd=["/tmp"]), dict(allowed_binaries=[{"x": 1}]),
               dict(allowed_binaries=["a/b"])):
        with pytest.raises(ValueError):
            SandboxSpec(**kw)
    sb = SandboxSpec(cwd="/tmp", network=True, max_cpu_seconds=5,
                     max_memory_bytes=1024, allowed_binaries="ls")
    assert sb.allowed_binaries == ["ls"] and sb.max_cpu_seconds == 5.0


def test_decision_outcome_and_ids_judged():
    req = HostCommandRequest(command="ls")
    d = HostCommandDecision("allow", "ok", req, approval_id="a-1")
    assert d.outcome is DecisionOutcome.ALLOW
    for kw in (dict(outcome="banana"), dict(outcome=None),
               dict(reason={"r": 1}), dict(approval_id={"a": 1}),
               dict(correlation_id=["c"]), dict(sandbox={"cwd": "/"})):
        base = dict(outcome=DecisionOutcome.DENY, reason="no", request=req)
        base.update(kw)
        with pytest.raises(ValueError):
            HostCommandDecision(**base)


def test_as_dict_cleans_mutated_garbage():
    req = HostCommandRequest(command="ls", actor="bot")
    d = HostCommandDecision(DecisionOutcome.ALLOW, "ok", req,
                            sandbox=SandboxSpec(network=True))
    req.command = ["ls"]; req.actor = {"token": "x"}
    d.reason = {"r": 1}; d.approval_id = {"a": 1}
    d.sandbox.network = "false"; d.sandbox.allowed_binaries = "ls"
    d.sandbox.max_cpu_seconds = -1
    out = d.as_dict()
    assert out["command"] == "" and out["actor"] == ""
    assert out["reason"] == "" and out["approval_id"] is None
    assert out["sandbox"]["network"] is False
    assert out["sandbox"]["allowed_binaries"] == ["ls"]
    assert out["sandbox"]["max_cpu_seconds"] is None


def test_broker_gate_correlation_and_source():
    from src.ai.host_command.broker import HostCommandBroker
    broker = HostCommandBroker()
    for kw in (dict(correlation_id={"x": 1}), dict(source=["owner_direct"]),
               dict(source="bad source")):
        # Direct construction now refuses garbage outright; the
        # broker face must still deny a tampered request shape.
        req = HostCommandRequest(command="ls")
        for field, value in kw.items():
            setattr(req, field, value)
        d = broker.submit(req)
        assert d.outcome is DecisionOutcome.DENY
        assert "shape" in d.reason
