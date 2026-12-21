"""Paperclip budget-policy port tests (core-fusion B, default on)."""

from datetime import datetime, timezone

import pytest

from src.integrations.paperclip import (
    BudgetIncidentResolutionAction,
    BudgetMetric,
    BudgetPolicy,
    BudgetScopeType,
    BudgetStatus,
    BudgetThresholdType,
    BudgetWindowKind,
    PaperclipBudgetDisabled,
    UnpricedUsagePolicy,
    evaluate_budget,
    validate_incident_resolution,
    window_bounds,
)

NOW = datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc)


def agent_policy(**kwargs):
    kwargs.setdefault("scope_type", BudgetScopeType.AGENT)
    kwargs.setdefault("scope_id", "agent-0001")
    kwargs.setdefault("amount", 10_000)
    return BudgetPolicy(**kwargs)


def test_flag_default_on_evaluation_runs(monkeypatch):
    # Core-fusion B: engine default on; env switch gates only the
    # true action (approval), explicit enabled=False still raises.
    monkeypatch.delenv("JARVIS_PAPERCLIP_BUDGET_ENABLED", raising=False)
    assert evaluate_budget(agent_policy(), 100, now=NOW).status is BudgetStatus.OK
    monkeypatch.setenv("JARVIS_PAPERCLIP_BUDGET_ENABLED", "0")
    assert evaluate_budget(agent_policy(), 100, now=NOW).status is BudgetStatus.OK
    with pytest.raises(PaperclipBudgetDisabled):
        evaluate_budget(agent_policy(), 100, now=NOW, enabled=False)


def test_flag_env_enables_evaluation(monkeypatch):
    monkeypatch.setenv("JARVIS_PAPERCLIP_BUDGET_ENABLED", "1")
    result = evaluate_budget(agent_policy(), 100, now=NOW)
    assert result.status is BudgetStatus.OK


def test_ok_below_warn_threshold():
    result = evaluate_budget(agent_policy(warn_percent=80), 5_000, now=NOW, enabled=True)
    assert result.status is BudgetStatus.OK
    assert result.utilization_percent == 50.0
    assert result.remaining_amount == 5_000
    assert result.incident is None
    assert result.recommended_action == "none"


def test_warning_at_warn_percent_soft_incident():
    result = evaluate_budget(agent_policy(warn_percent=80), 8_000, now=NOW, enabled=True)
    assert result.status is BudgetStatus.WARNING
    assert result.threshold_type is BudgetThresholdType.SOFT
    assert result.incident is not None
    assert result.incident.threshold_type is BudgetThresholdType.SOFT
    assert result.incident.amount_observed == 8_000
    assert result.recommended_action == "notify"


def test_hard_stop_at_limit_when_enabled():
    policy = agent_policy(hard_stop_enabled=True)
    result = evaluate_budget(policy, 10_000, now=NOW, enabled=True)
    assert result.status is BudgetStatus.HARD_STOP
    assert result.threshold_type is BudgetThresholdType.HARD
    assert result.remaining_amount == 0
    assert result.recommended_action == "request_approval_to_pause_or_raise_budget"


def test_over_limit_without_hard_stop_is_warning_only():
    result = evaluate_budget(agent_policy(hard_stop_enabled=False), 12_500, now=NOW, enabled=True)
    assert result.status is BudgetStatus.WARNING
    assert result.threshold_type is BudgetThresholdType.SOFT
    assert result.remaining_amount == -2_500
    assert result.utilization_percent == 125.0


def test_zero_amount_policy():
    policy = BudgetPolicy(scope_type="space", scope_id="sp1", amount=0,
                          hard_stop_enabled=True)
    idle = evaluate_budget(policy, 0, now=NOW, enabled=True)
    assert idle.status is BudgetStatus.OK
    assert idle.utilization_percent is None
    spent = evaluate_budget(policy, 1, now=NOW, enabled=True)
    assert spent.status is BudgetStatus.HARD_STOP
    assert spent.scope_id == "sp1" and spent.space_id == "sp1"


def test_unpriced_usage_block_policy():
    policy = agent_policy(unpriced_usage_policy=UnpricedUsagePolicy.BLOCK)
    result = evaluate_budget(policy, 100, unpriced_event_count=3, now=NOW, enabled=True)
    assert result.unpriced_usage_blocked is True
    assert result.status is BudgetStatus.WARNING
    assert result.recommended_action == "request_approval_unpriced_usage"


def test_unpriced_usage_allow_policy():
    # Jarvis soft mode: allow = never blocked, but surfaced as a
    # soft warning (never silently ok, never counted as 0).
    result = evaluate_budget(agent_policy(), 100, unpriced_event_count=3, now=NOW, enabled=True)
    assert result.unpriced_usage_blocked is False
    assert result.status is BudgetStatus.WARNING
    assert result.recommended_action == "request_approval_unpriced_usage"


def test_inactive_policy_never_warns():
    policy = agent_policy(is_active=False, hard_stop_enabled=True,
                          unpriced_usage_policy="block")
    result = evaluate_budget(policy, 999_999, unpriced_event_count=5, now=NOW, enabled=True)
    assert result.status is BudgetStatus.OK
    assert result.incident is None
    assert result.unpriced_usage_blocked is False
    assert result.recommended_action == "none_inactive"


def test_validator_bounds():
    with pytest.raises(ValueError):
        agent_policy(amount=-1)
    with pytest.raises(ValueError):
        agent_policy(amount=2_147_483_648)
    with pytest.raises(ValueError):
        agent_policy(amount=10.5)
    with pytest.raises(ValueError):
        agent_policy(warn_percent=0)
    with pytest.raises(ValueError):
        agent_policy(warn_percent=100)
    with pytest.raises(ValueError):
        agent_policy(reservation_cents=-5)


def test_scope_id_required_for_agent_and_department():
    with pytest.raises(ValueError):
        BudgetPolicy(scope_type="agent", amount=100)
    with pytest.raises(ValueError):
        BudgetPolicy(scope_type="department", scope_id="global", amount=100)
    dept = BudgetPolicy(scope_type="department", scope_id="dept-7", amount=100)
    assert dept.scope_id == "dept-7"


def test_defaults_match_upstream():
    policy = agent_policy()
    assert policy.metric is BudgetMetric.BILLED_CENTS
    assert policy.window_kind is BudgetWindowKind.CALENDAR_MONTH_UTC
    assert policy.policy_id


def test_window_bounds():
    start, end = window_bounds("calendar_month_utc", NOW)
    assert start == datetime(2026, 12, 1, tzinfo=timezone.utc)
    assert end == datetime(2027, 1, 1, tzinfo=timezone.utc)
    start, end = window_bounds("rolling_24h", NOW)
    assert (end - start).total_seconds() == 24 * 3600
    start, end = window_bounds("rolling_7d", NOW)
    assert (end - start).total_seconds() == 7 * 24 * 3600
    assert window_bounds("lifetime", NOW) == (None, None)


def test_evaluation_carries_window_and_ids():
    result = evaluate_budget(agent_policy(), 100, now=NOW, enabled=True)
    assert result.window_start == datetime(2026, 12, 1, tzinfo=timezone.utc)
    assert result.scope_id == "agent-0001"
    assert result.policy_id


def test_incident_resolution_rules():
    assert validate_incident_resolution("keep_paused") is (
        BudgetIncidentResolutionAction.KEEP_PAUSED
    )
    with pytest.raises(ValueError):
        validate_incident_resolution("raise_budget_and_resume")
    assert validate_incident_resolution("raise_budget_and_resume", 20_000) is (
        BudgetIncidentResolutionAction.RAISE_BUDGET_AND_RESUME
    )
    with pytest.raises(ValueError):
        validate_incident_resolution("raise_budget_and_resume", -1)


def test_negative_observed_rejected():
    with pytest.raises(ValueError):
        evaluate_budget(agent_policy(), -1, now=NOW, enabled=True)
