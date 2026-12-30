"""Load testing baseline for Phase 6 SRE."""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src', 'cost'))

from cost.cost_manager import CostManager, UsageRecord, CostBudgetPolicy, Provider



def test_cost_manager_track():
    """Test CostManager track method."""
    manager = CostManager()
    record = UsageRecord(
        provider=Provider.OPENAI,
        model="gpt-4",
        input_tokens=1000,
        output_tokens=500,
    )
    manager.track(record)
    assert manager.total_cost > 0


def test_cost_manager_budget_status():
    """Test CostManager budget_status method."""
    manager = CostManager()
    manager.budget_policies["test"] = CostBudgetPolicy(
        name="test",
        max_cost=100.0,
        provider=Provider.OPENAI,
    )
    status = manager.budget_status("test")
    assert "status" in status


def test_cost_manager_apply_budget_policy():
    """Test CostManager apply_budget_policy method."""
    manager = CostManager()
    manager.budget_policies["test"] = CostBudgetPolicy(
        name="test",
        max_cost=100.0,
        provider=Provider.OPENAI,
    )
    result = manager.apply_budget_policy("test")
    assert isinstance(result, bool)


def test_budget_policy_creation():
    """Test CostBudgetPolicy creation."""
    policy = CostBudgetPolicy(
        name="test",
        max_cost=50.0,
        provider=Provider.OPENAI,
        period="monthly",
    )
    assert policy.name == "test"
    assert policy.max_cost == 50.0