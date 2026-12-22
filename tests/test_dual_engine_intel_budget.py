"""intel ScanBudget judgement sole authority is the TS core (171A)."""
from __future__ import annotations

import pytest

from src.dual_engine import intel_budget_judgement as contract
from src.intel.models import QuotaExhausted, ScanBudget


def test_budget_gates_judged_by_ts_core():
    budget = ScanBudget(max_repos=2, max_api_calls=1, max_tokens=10)
    assert budget.reserve_repo() is True
    assert budget.reserve_repo() is True
    assert budget.reserve_repo() is False
    assert budget.reserve_api_call() is True
    assert budget.reserve_api_call() is False
    budget.consume_tokens(10)
    assert budget.tokens_used == 10
    with pytest.raises(QuotaExhausted, match="token 配额用尽"):
        budget.consume_tokens(1)
    with pytest.raises(ValueError, match="tokens must be non-negative"):
        budget.consume_tokens(-1)
    assert budget.as_dict() == {
        "max_repos": 2,
        "repos_reserved": 2,
        "max_api_calls": 1,
        "api_calls_used": 1,
        "max_tokens": 10,
        "tokens_used": 10,
    }
    assert list(budget.as_dict()) == [
        "max_repos",
        "repos_reserved",
        "max_api_calls",
        "api_calls_used",
        "max_tokens",
        "tokens_used",
    ]


def test_core_unavailable_fails_closed(monkeypatch):
    def _down():
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", _down)
    budget = ScanBudget()
    with pytest.raises(contract.SidecarUnavailableError):
        budget.reserve_repo()
    with pytest.raises(contract.SidecarUnavailableError):
        budget.reserve_api_call()
    with pytest.raises(contract.SidecarUnavailableError):
        budget.consume_tokens(1)
    with pytest.raises(contract.SidecarUnavailableError):
        budget.as_dict()
    # No local fallback decision mutated the budget.
    assert budget.repos_reserved == 0
    assert budget.api_calls_used == 0
    assert budget.tokens_used == 0
