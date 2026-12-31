"""Paperclip core fusion B: budget true-effect + account_handle default-on.

Red-first precheck suite (see JOURNAL-corefusion-paperclip-20261219):
soft reminder only (Hughes: no hard budget cap), real metering +
real soft alert + real approval trigger, Space isolation, legacy
state compatibility, duplicate-send and approval-bypass negatives.
"""
from __future__ import annotations

import threading

import pytest

from src.workbench.store import _reset_workbench_store

OWNER = "boss"


def _cfg(budget=None, notifications=None):
    return {
        "model_memory": {"provider_id": "", "memory": {
            "private": True, "department_shared": False,
            "space_knowledge": False, "company_knowledge": False}},
        "collaboration": {
            "mode": "same_space", "peer_agent_ids": [],
            "notifications": notifications or {
                "completed": True, "blocked": True,
                "approval": True, "budget": True}},
        "budget": budget or {"soft_limit_usd": None, "warn_at_ratio": 0.8},
    }


@pytest.fixture
def env(tmp_path, monkeypatch):
    values = {
        "JARVIS_WORKBENCH_DB": str(tmp_path / "workbench.db"),
        "JARVIS_A2A_STATE_FILE": str(tmp_path / "a2a_state.json"),
        "JARVIS_DATA_DIR": str(tmp_path / "data"),
        "JARVIS_WORKFLOW_DB": str(tmp_path / "workflows.db"),
    }
    for k, v in values.items():
        monkeypatch.setenv(k, v)
    monkeypatch.delenv("JARVIS_PAPERCLIP_BUDGET_ENABLED", raising=False)
    monkeypatch.delenv("JARVIS_PAPERCLIP_ACCOUNT_HANDLE_ENABLED", raising=False)
    _reset_workbench_store()
    yield values
    _reset_workbench_store()


@pytest.fixture
def store(env):
    from src.workbench.store import get_workbench_store
    return get_workbench_store()


def _bot(store, name="花钱员工", **fields):
    fields.setdefault("advanced_config", _cfg(
        budget={"soft_limit_usd": 10, "warn_at_ratio": 0.8}))
    return store.create_bot(OWNER, {"name": name, **fields})


def _approvals():
    from src.workflow.store import get_workflow_store
    return get_workflow_store().list_approvals(status="pending")


# -- flags default on, explicit off is rollback ---------------------------

def test_flags_default_on_and_explicit_off(monkeypatch):
    from src.integrations.paperclip.account_handle import account_handle_enabled
    from src.integrations.paperclip.budget_policy import budget_enabled
    monkeypatch.delenv("JARVIS_PAPERCLIP_BUDGET_ENABLED", raising=False)
    monkeypatch.delenv("JARVIS_PAPERCLIP_ACCOUNT_HANDLE_ENABLED", raising=False)
    assert budget_enabled() is True
    assert account_handle_enabled() is True
    for off in ("0", "false", "off", "no"):
        monkeypatch.setenv("JARVIS_PAPERCLIP_BUDGET_ENABLED", off)
        monkeypatch.setenv("JARVIS_PAPERCLIP_ACCOUNT_HANDLE_ENABLED", off)
        assert budget_enabled() is False
        assert account_handle_enabled() is False


def test_evaluate_default_on_no_flag_needed(monkeypatch):
    from src.integrations.paperclip import BudgetPolicy, evaluate_budget
    monkeypatch.delenv("JARVIS_PAPERCLIP_BUDGET_ENABLED", raising=False)
    policy = BudgetPolicy(scope_type="agent", scope_id="bot-1",
                          space_id="sp1", amount=1000)
    result = evaluate_budget(policy, 900)
    assert result.status.value == "warning"
    assert result.space_id == "sp1"
    assert result.incident.space_id == "sp1"


# -- Space scope restored (upstream company dimension) --------------------

def test_space_scope_policy_and_mismatch_rejected():
    from src.integrations.paperclip import BudgetPolicy, evaluate_budget
    policy = BudgetPolicy(scope_type="space", scope_id="sp1",
                          space_id="sp1", amount=1000)
    assert evaluate_budget(policy, 100, enabled=True).scope_type.value == "space"
    with pytest.raises(ValueError):
        BudgetPolicy(scope_type="space", scope_id="sp1",
                     space_id="sp2", amount=1000)
    with pytest.raises(ValueError):
        BudgetPolicy(scope_type="space", scope_id="", amount=1000)


# -- budget_status single-engine adapter ----------------------------------

def test_budget_status_over_soft_via_paperclip_engine():
    from src.workbench.advanced_config import budget_status
    st = budget_status(_cfg(budget={"soft_limit_usd": 10, "warn_at_ratio": 0.8}),
                       spent_usd=11.0, agent_id="bot-1", space_id="sp1")
    assert st["level"] == "over_soft_limit"
    assert st["blocks_work"] is False
    assert st["soft_only"] is True
    ev = st["evaluation"]
    assert ev["source"] == "paperclip_budget_policy"
    assert ev["status"] == "warning"  # never hard_stop in Jarvis soft mode
    assert ev["hard_stop_enabled"] is False
    assert ev["scope_type"] == "agent" and ev["scope_id"] == "bot-1"
    assert ev["space_id"] == "sp1"
    assert ev["amount_cents"] == 1000 and ev["observed_cents"] == 1100
    assert ev["recommended_action"] == "request_approval_soft_limit"


def test_budget_status_unpriced_not_silent_ok():
    from src.workbench.advanced_config import budget_status
    st = budget_status(_cfg(budget={"soft_limit_usd": 10, "warn_at_ratio": 0.8}),
                       spent_usd=None, unpriced_event_count=2,
                       agent_id="bot-1", space_id="sp1")
    assert st["level"] == "unpriced_usage"
    assert st["blocks_work"] is False
    assert st["evaluation"]["unpriced_event_count"] == 2


def test_budget_status_zero_soft_limit_and_rounding():
    from src.workbench.advanced_config import budget_status
    st = budget_status(_cfg(budget={"soft_limit_usd": 0, "warn_at_ratio": 0.8}),
                       spent_usd=0.01, agent_id="bot-1", space_id="sp1")
    assert st["level"] == "over_soft_limit"
    st = budget_status(
        _cfg(budget={"soft_limit_usd": 10.005, "warn_at_ratio": 1.0}),
        spent_usd=10.005, agent_id="bot-1", space_id="sp1")
    assert st["level"] == "over_soft_limit"
    assert st["evaluation"]["amount_cents"] == 1001  # HALF_UP, not banker's


def test_budget_status_legacy_config_shapes():
    from src.workbench.advanced_config import budget_status
    assert budget_status(None, spent_usd=5)["level"] == "ok"
    assert budget_status({}, spent_usd=5)["level"] == "ok"
    assert budget_status({"budget": {}}, spent_usd=5)["level"] == "ok"
    st = budget_status({"budget": {"monthly_token_limit": 100}},
                       spent_usd=None, tokens_used=100)
    assert st["level"] == "over_soft_limit" and st["blocks_work"] is False


# -- check_budget_alert true approval trigger -----------------------------

def test_over_soft_creates_one_approval_near_none(store):
    from src.gateway.a2a import list_notices
    from src.gateway.config_consumption import check_budget_alert
    bot = _bot(store, space_id="sp1", company_id="co1")
    near = check_budget_alert(OWNER, bot, month="2026-12",
                              usage={"cost": 9.0, "total_tokens": 1})
    assert near["level"] == "near_soft_limit"
    assert near["approval_id"] is None and _approvals() == []
    over = check_budget_alert(OWNER, bot, month="2026-12",
                              usage={"cost": 11.0, "total_tokens": 1})
    assert over["level"] == "over_soft_limit"
    assert over["blocks_work"] is False
    assert over["approval_id"]
    approvals = _approvals()
    assert len(approvals) == 1
    ap = approvals[0]
    assert ap["approval_id"] == over["approval_id"]
    assert ap["operation"] == "budget.soft_limit_exceeded"
    assert ap["space_id"] == "sp1" and ap["agent_id"] == bot["id"]
    assert ap["approvers"] == [OWNER]  # bot never self-approves
    assert "不授权" in ap["reason"]
    # dedup: no second notice, no second approval
    again = check_budget_alert(OWNER, bot, month="2026-12",
                               usage={"cost": 12.0, "total_tokens": 1})
    assert again["alert_deduplicated"] is True
    assert again["approval_id"] == over["approval_id"]
    assert len(_approvals()) == 1
    assert len([n for n in list_notices(OWNER) if n["kind"] == "budget"]) == 2


def test_foreign_owner_and_stale_dict_cannot_trigger(store):
    from src.gateway.a2a import list_notices
    from src.gateway.config_consumption import check_budget_alert
    bot = _bot(store, space_id="sp1")
    foreign = check_budget_alert("mallory", bot, month="2026-12",
                                 usage={"cost": 99.0, "total_tokens": 1})
    assert foreign["alert_pushed"] is False
    assert foreign["approval_id"] is None
    assert _approvals() == [] and list_notices("mallory") == []
    # stale dict says soft=10, fresh config raised to 1000: no alert
    store.update_bot([OWNER], bot["id"], {"advanced_config": _cfg(
        budget={"soft_limit_usd": 1000, "warn_at_ratio": 0.8})})
    stale = check_budget_alert(OWNER, bot, month="2026-12",
                               usage={"cost": 99.0, "total_tokens": 1})
    assert stale["level"] == "ok" and stale["alert_pushed"] is False
    assert _approvals() == []


def test_space_move_realerts_in_new_space(store):
    from src.gateway.config_consumption import check_budget_alert
    bot = _bot(store, space_id="sp1", company_id="co1")
    first = check_budget_alert(OWNER, bot, month="2026-12",
                               usage={"cost": 11.0, "total_tokens": 1})
    assert first["approval_id"]
    store.update_bot([OWNER], bot["id"], {"space_id": "sp2"})
    moved = store.get_bot([OWNER], bot["id"])
    second = check_budget_alert(OWNER, moved, month="2026-12",
                                usage={"cost": 11.0, "total_tokens": 1})
    assert second["alert_pushed"] is True
    assert second["approval_id"] and second["approval_id"] != first["approval_id"]
    assert {a["space_id"] for a in _approvals()} == {"sp1", "sp2"}


def test_legacy_dedup_key_no_renotify_but_approval_backfilled(store):
    from src.gateway.a2a import list_notices, load_state, save_state
    from src.gateway.config_consumption import check_budget_alert
    bot = _bot(store, space_id="sp1")
    state = load_state()
    state["budget_alerts"] = {
        f"{bot['id']}:2026-12:over_soft_limit:10": {
            "pushed_at": "2026-12-01T00:00:00+00:00",
            "level": "over_soft_limit", "notice_suppressed": False}}
    save_state(state)
    result = check_budget_alert(OWNER, bot, month="2026-12",
                                usage={"cost": 11.0, "total_tokens": 1})
    assert result["alert_pushed"] is False  # legacy notice not resent
    assert list_notices(OWNER) == []
    assert result["approval_id"] and len(_approvals()) == 1
    again = check_budget_alert(OWNER, bot, month="2026-12",
                               usage={"cost": 11.0, "total_tokens": 1})
    assert again["alert_deduplicated"] is True
    assert len(_approvals()) == 1


def test_budget_preference_off_no_notice_no_approval(store):
    from src.gateway.a2a import list_notices
    from src.gateway.config_consumption import check_budget_alert
    bot = _bot(store, space_id="sp1", advanced_config=_cfg(
        notifications={"completed": True, "blocked": True,
                       "approval": True, "budget": False},
        budget={"soft_limit_usd": 10, "warn_at_ratio": 0.8}))
    result = check_budget_alert(OWNER, bot, month="2026-12",
                                usage={"cost": 99.0, "total_tokens": 1})
    assert result["notice_suppressed"] is True
    assert result["approval_id"] is None
    assert list_notices(OWNER) == [] and _approvals() == []
    assert result["blocks_work"] is False


def test_approval_failure_retries_without_duplicate_notice(store, monkeypatch):
    from src.gateway import decision_approval
    from src.gateway.a2a import list_notices
    from src.gateway.config_consumption import check_budget_alert
    bot = _bot(store, space_id="sp1")
    real = decision_approval.create_decision_approval
    calls = {"n": 0}

    def flaky(**kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("workflow db busy")
        return real(**kwargs)

    monkeypatch.setattr(decision_approval, "create_decision_approval", flaky)
    first = check_budget_alert(OWNER, bot, month="2026-12",
                               usage={"cost": 11.0, "total_tokens": 1})
    assert first["alert_pushed"] is True
    assert first["approval_id"] is None and first["approval_error"]
    assert len(list_notices(OWNER)) == 1
    second = check_budget_alert(OWNER, bot, month="2026-12",
                                usage={"cost": 11.0, "total_tokens": 1})
    assert second["approval_id"] and len(_approvals()) == 1
    assert len(list_notices(OWNER)) == 1  # notice not resent on retry


def test_concurrent_over_single_notice_single_approval(store):
    from src.gateway.a2a import list_notices
    from src.gateway.config_consumption import check_budget_alert
    bot = _bot(store, space_id="sp1")
    results = []

    def run():
        results.append(check_budget_alert(
            OWNER, bot, month="2026-12",
            usage={"cost": 11.0, "total_tokens": 1}))

    threads = [threading.Thread(target=run) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(_approvals()) == 1
    assert len([n for n in list_notices(OWNER) if n["kind"] == "budget"]) == 1
    assert len({r["approval_id"] for r in results}) == 1


def test_flag_off_rollback_soft_notice_no_approval(store, monkeypatch):
    from src.gateway.a2a import list_notices
    from src.gateway.config_consumption import check_budget_alert
    monkeypatch.setenv("JARVIS_PAPERCLIP_BUDGET_ENABLED", "0")
    bot = _bot(store, space_id="sp1")
    result = check_budget_alert(OWNER, bot, month="2026-12",
                                usage={"cost": 11.0, "total_tokens": 1})
    assert result["level"] == "over_soft_limit"
    assert result["alert_pushed"] is True
    assert result["approval_id"] is None and _approvals() == []
    assert len(list_notices(OWNER)) == 1


def test_archived_bot_no_new_approval(store):
    from src.gateway.config_consumption import check_budget_alert
    bot = _bot(store, space_id="sp1")
    store.set_bot_archived([OWNER], bot["id"], True)
    archived = store.get_bot([OWNER], bot["id"])
    result = check_budget_alert(OWNER, archived, month="2026-12",
                                usage={"cost": 99.0, "total_tokens": 1})
    assert result["alert_pushed"] is False
    assert result["approval_id"] is None and _approvals() == []


# -- a2a read-only duplicate view deleted ---------------------------------

def test_bot_cap_status_no_readonly_budget_view(monkeypatch):
    from src.gateway import a2a
    monkeypatch.setattr(a2a, "load_state",
                        lambda: {"caps": {"bot-1": {"cap_usd": 10.0}}})
    monkeypatch.setattr(a2a, "bot_usage_summary", lambda *a, **k: {
        "bot_id": "bot-1", "month": "2026-12", "calls": 1,
        "tokens_in": 1, "tokens_out": 1, "total_tokens": 2,
        "cost": 9.0, "cost_complete": True, "unknown_models": [],
        "message": "", "by_model": {}, "note": ""})
    status = a2a.bot_cap_status("bot-1")
    assert "budget_policy" not in status
    assert status["warning"] is True and status["capped"] is False
    assert not hasattr(a2a, "_paperclip_budget_view")
