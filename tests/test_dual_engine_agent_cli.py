"""Dual-engine 301st batch A: agent CLI
judgement sole authority is the TS core
(agent.cli)."""
import pytest

from src.cli.agent_commands import AgentManager


def test_contract_registered():
    from src.dual_engine import agent_cli_judgement as contract
    from src.dual_engine.protocol import METHOD_SCHEMAS

    assert "agent.cli" in METHOD_SCHEMAS
    assert frozenset({"agent_cli"}) == contract.METHODS


def _seeded():
    manager = AgentManager()
    a = manager.create_agent(
        "Alpha", role="researcher", config={"k": 1})
    b = manager.create_agent("Beta", role="analyst")
    c = manager.create_agent(
        "Gamma", role="researcher", config={})
    return manager, a, b, c


def test_create_and_get_rules():
    manager, a, _b, c = _seeded()
    assert a["status"] == "idle"
    assert a["config"] == {"k": 1}
    assert c["config"] == {}  # falsy config falls back
    got = manager.get_agent(a["id"])
    assert got["name"] == "Alpha"
    assert got["total_tasks"] == 0
    with pytest.raises(ValueError, match="Agent not found"):
        manager.get_agent("missing")


def test_list_rules():
    manager, a, b, c = _seeded()
    manager.run_agent(b["id"], task="t")
    listed = manager.list_agents()
    assert listed["total"] == 3
    assert [i["id"] for i in listed["items"]] == [
        a["id"], b["id"], c["id"]]
    by_role = manager.list_agents(role="researcher")
    assert [i["id"] for i in by_role["items"]] == [
        a["id"], c["id"]]
    by_status = manager.list_agents(status="running")
    assert [i["id"] for i in by_status["items"]] == [b["id"]]
    # Empty filters disable filtering; total counts
    # before pagination slicing.
    page = manager.list_agents(role="", limit=1, offset=1)
    assert page["total"] == 3
    assert [i["id"] for i in page["items"]] == [b["id"]]
    neg = manager.list_agents(limit=-1, offset=-2)
    assert neg["items"] == []  # slice [1:-3] quirk
    assert neg["total"] == 3


def test_transition_and_delete_rules():
    manager, a, _b, _c = _seeded()
    # Unconditional transitions: stop from idle and
    # run from stopped both succeed (old quirk).
    stopped = manager.stop_agent(a["id"])
    assert stopped["status"] == "stopped"
    ran = manager.run_agent(a["id"], task="job")
    assert ran["status"] == "running"
    assert ran["task"] == "job"
    assert manager.agent_status(a["id"])["total_tasks"] == 1
    manager.run_agent(a["id"])
    assert manager.agent_status(a["id"])["total_tasks"] == 2
    assert manager.delete_agent(a["id"]) == {
        "status": "deleted", "agent_id": a["id"]}
    with pytest.raises(ValueError, match="Agent not found"):
        manager.delete_agent(a["id"])
    with pytest.raises(ValueError, match="Agent not found"):
        manager.run_agent("missing")


def test_metrics_and_logs_unavailable():
    manager, a, _b, _c = _seeded()
    metrics = manager.agent_metrics(a["id"])
    assert metrics["metrics_unavailable"] is True
    assert metrics["avg_response_time_ms"] is None
    assert metrics["success_rate"] is None
    assert metrics["tokens_used"] is None
    logs = manager.agent_logs(a["id"], limit=5, level="error")
    assert logs["logs_unavailable"] is True
    assert logs["entries"] == []
    assert logs["level"] == "error"
    assert logs["limit"] == 5
    with pytest.raises(ValueError, match="Agent not found"):
        manager.agent_metrics("missing")
    with pytest.raises(ValueError, match="Agent not found"):
        manager.agent_logs("missing")
