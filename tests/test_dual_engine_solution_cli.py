"""Solution CLI judgement: TS sole authority (dual153 A)."""
from __future__ import annotations

import pytest

from src.cli.solution_commands import (
    SolutionDeployment,
    SolutionManager,
    SolutionStatus,
    SolutionTemplate,
)
from src.dual_engine import solution_cli as contract


def _manager() -> SolutionManager:
    manager = SolutionManager.__new__(SolutionManager)
    manager._templates = {
        "sol-b": SolutionTemplate(
            "sol-b", "Beta Support", "Help desk", "support", "1.0.0",
            "jarvis", ["chat"], ["executor"], [],
            {"api_key": {"type": "string", "required": True}}),
        "sol-a": SolutionTemplate(
            "sol-a", "alpha Data", "ETL pipelines", "data", "2.0.0",
            "community", ["etl"], ["analyst"], ["plugin-x"], {}),
    }
    manager._deployments = {
        "dep-001": SolutionDeployment(
            "dep-001", "sol-b", "Beta Prod", SolutionStatus.DEPLOYED,
            {"api_key": "********"}, "2020-01-01T00:00:00", None,
            {"tickets_handled": 7, "satisfaction_score": 0.5}),
    }
    return manager


def test_contract_methods_and_envelope():
    assert frozenset({
        "list", "info", "deploy", "status", "configure", "metrics",
    }) == contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"


def test_solution_judgement_through_core():
    manager = _manager()
    listed = manager.list_solutions()
    assert [i["id"] for i in listed["items"]] == ["sol-a", "sol-b"]
    assert listed["total"] == 2
    assert [i["id"] for i in manager.list_solutions(
        category="support")["items"]] == ["sol-b"]
    assert [i["id"] for i in manager.list_solutions(
        search="CHAT")["items"]] == ["sol-b"]
    assert [i["id"] for i in manager.list_solutions(
        limit=1, offset=1)["items"]] == ["sol-b"]
    info = manager.get_solution_info("sol-b")
    assert info["config_schema"]["api_key"]["required"] is True
    with pytest.raises(ValueError, match="Solution not found"):
        manager.get_solution_info("nope")
    deployed = manager.deploy_solution("sol-a", name="Alpha Prod")
    assert deployed["status"] == "deployed"
    assert deployed["config"] == {}
    status = manager.get_deployment_status("dep-001")
    assert status["status"] == "deployed"
    assert status["uptime_seconds"] > 0
    configured = manager.configure_solution(
        "dep-001", {"tier": "premium"})
    assert configured["status"] == "updating"
    assert configured["config"]["tier"] == "premium"
    metrics = manager.get_solution_metrics("dep-001")
    assert metrics["metrics"]["tasks_completed"] == 7
    assert metrics["metrics"]["user_satisfaction"] == 0.5
    with pytest.raises(ValueError, match="Deployment not found"):
        manager.get_solution_metrics("nope")


def test_core_unavailable_fails_closed(monkeypatch):
    def boom(*args, **kwargs):
        raise contract.SolutionCliContractError("down")

    monkeypatch.setattr(contract, "judge", boom)
    manager = _manager()
    with pytest.raises(contract.SolutionCliContractError):
        manager.list_solutions()
    with pytest.raises(contract.SolutionCliContractError):
        manager.get_solution_metrics("dep-001")
