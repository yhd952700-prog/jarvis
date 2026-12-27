"""money-sweep 2026-12-26: NaN/Inf/negative money must fail closed."""
import math
import pytest

NAN = float("nan")
INF = float("inf")


def test_economy_budget_nonfinite_total_and_amount():
    from src.ai.economy import BudgetEngine
    with pytest.raises(ValueError):
        BudgetEngine(total=NAN)
    with pytest.raises(ValueError):
        BudgetEngine(total=INF)
    b = BudgetEngine(total=10.0)
    assert b.reserve(NAN) is None
    assert b.reserve(INF) is None
    assert b.reserve(-1.0) is None
    rid = b.reserve(4.0)
    assert rid is not None and b.consume(rid)
    assert b.remaining() == pytest.approx(6.0)


def test_economy_invalid_price_is_unknown_never_negative_or_nan():
    from src.ai.economy import BillingEngine
    # Invalid prices are refused at construction (usage-check
    # 2026-12-27); production price-table builders filter them
    # out, so the model reads unknown -- never negative/NaN.
    for bad in (-1.0, NAN, INF):
        with pytest.raises(ValueError):
            BillingEngine({"m": bad})
    with pytest.raises(ValueError):
        BillingEngine({"m": {"input": -1.0, "output": 1.0}})
    billing = BillingEngine({})
    assert billing.estimate_cost("m", 1000, 1000) is None
    rec = billing.record_usage("m", 1000, 1000)
    assert rec["cost"] is None and rec["unknown_model"] is True
    report = billing.usage_report()
    assert report["total_cost"] == 0
    assert report["total_cost_complete"] is False


def test_economy_negative_tokens_never_credit():
    from src.ai.economy import BillingEngine
    billing = BillingEngine({"m": 1.0})
    cost = billing.estimate_cost("m", 1000, -100000)
    assert cost is not None and cost >= 0
    rec = billing.record_usage("m", -5000, -5000)
    assert rec["cost"] >= 0
    report = billing.usage_report()
    assert report["total_tokens"] >= 0
    assert report["total_cost"] >= 0


def test_cap_setters_reject_nonfinite(tmp_path, monkeypatch):
    from src.gateway import a2a, a3s
    monkeypatch.setattr(a2a, "load_state", lambda: {"caps": {}})
    monkeypatch.setattr(a2a, "save_state", lambda s: None)
    for bad in (NAN, INF, -1.0, True):
        with pytest.raises(ValueError):
            a2a.set_monthly_cap("bot1", bad)
    monkeypatch.setattr(a3s, "load_state", lambda: {})
    monkeypatch.setattr(a3s, "save_state", lambda s: None)
    for bad in (NAN, INF, -1.0, True):
        with pytest.raises(ValueError):
            a3s.set_owner_monthly_cap(bad, owner="root", is_root=True)


def test_register_model_price_rejects_nonfinite(tmp_path, monkeypatch):
    from src.gateway import models
    monkeypatch.setattr(models, "_pricing_path", lambda: tmp_path / "p.json")
    for bad in (NAN, INF, -1.0, True):
        with pytest.raises(Exception):
            models.register_model_price("m", bad)
    assert not (tmp_path / "p.json").exists()


def test_pricing_file_nonfinite_price_is_unpriced(tmp_path, monkeypatch):
    from src.gateway import models
    p = tmp_path / "p.json"
    p.write_text('{"m": NaN, "n": Infinity, "ok": 0.5}')
    monkeypatch.setattr(models, "_pricing_path", lambda: p)
    assert models.pricing_status("m")["priced"] is False
    assert models.pricing_status("n")["priced"] is False
    assert models.pricing_status("ok")["price_per_1k_tokens"] == 0.5


def test_registry_invalid_stored_price_is_unknown():
    from src.models.registry import ModelMetadata, registry_price_per_1k
    import src.models.registry as reg
    meta = ModelMetadata(model_id="m", version="1", model_type="llm",
                         name="m", estimated_cost_per_1k=NAN)

    class Fake:
        def get_model(self, name):
            return meta
    orig = reg.get_model_registry
    reg.get_model_registry = lambda: Fake()
    try:
        assert registry_price_per_1k("m") is None
        meta.estimated_cost_per_1k = -2.0
        assert registry_price_per_1k("m") is None
        meta.estimated_cost_per_1k = 0.25
        assert registry_price_per_1k("m") == 0.25
    finally:
        reg.get_model_registry = orig


def test_finance_and_life_money_reject_nonfinite(tmp_path):
    from src.ai.finance_ledger import FinanceError, _money
    from src.life._common import LifeError, money
    for bad in ("NaN", "Infinity", "-Infinity", True):
        with pytest.raises(FinanceError):
            _money(bad)
        with pytest.raises(LifeError):
            money(bad)


def test_voice_env_cap_and_spend_nonfinite(monkeypatch, tmp_path):
    from src.voice import providers
    monkeypatch.setenv("JARVIS_VOICE_TTS_DAILY_CAP_USD", "nan")
    assert providers.tts_daily_cap_usd() == providers.DEFAULT_TTS_DAILY_CAP_USD
    monkeypatch.setenv("JARVIS_VOICE_TTS_DAILY_CAP_USD", "inf")
    assert providers.tts_daily_cap_usd() == providers.DEFAULT_TTS_DAILY_CAP_USD
    spend = tmp_path / "spend.json"
    monkeypatch.setenv("JARVIS_VOICE_TTS_SPEND_FILE", str(spend))
    providers.record_tts_spend(NAN)
    providers.record_tts_spend(INF)
    providers.record_tts_spend(0.5)
    status = providers.tts_cloud_budget_status()
    assert status["spent_today_usd"] == pytest.approx(0.5)


def test_resource_kernel_money_nonfinite(monkeypatch):
    from src.kernels.resource import (
        ResourceQuotaManager, ResourceScope, ResourceType,
        default_system_cost_quota)
    monkeypatch.setenv("JARVIS_DEFAULT_COST_QUOTA", "nan")
    assert default_system_cost_quota() == 100.0
    monkeypatch.setenv("JARVIS_DEFAULT_COST_QUOTA", "inf")
    assert default_system_cost_quota() == 100.0
    mgr = ResourceQuotaManager()
    mgr.create_quota(ResourceScope.L3, "owner1", ResourceType.COST, 10.0)
    assert mgr.account_spend(ResourceType.COST, NAN, "owner1") == 0
    assert mgr.account_spend(ResourceType.COST, INF, "owner1") == 0
    assert mgr.account_spend(ResourceType.COST, 3.0, "owner1") == 1
    assert mgr.release(ResourceType.COST, NAN, ResourceScope.L3, "owner1") is False
    quota = mgr.get_quota(ResourceScope.L3, "owner1", ResourceType.COST)
    assert quota.used == pytest.approx(3.0)
    with pytest.raises(ValueError):
        mgr.create_quota(ResourceScope.L3, "owner2", ResourceType.COST, NAN)
    with pytest.raises(ValueError):
        mgr.create_quota(ResourceScope.L3, "owner2", ResourceType.COST, INF)


def test_cost_tracker_and_manager_nonfinite():
    from src.cost.cost_manager import CostBudgetPolicy, CostManager, Provider, UsageRecord
    from src.cost.cost_tracker import Budget, CostCategory, CostRecord
    for bad in (NAN, INF, -1.0, True):
        with pytest.raises(ValueError):
            CostRecord(category=CostCategory.API_CALLS, amount=bad, provider="x")
    with pytest.raises(ValueError):
        Budget(name="b", limit=NAN)
    with pytest.raises(ValueError):
        CostBudgetPolicy(name="b", max_cost=INF)
    mgr = CostManager()
    # 负 token 不再钳制入账：cost_value 权威 fail-closed 拒绝，
    # 免得负用量冲减真实成本（比旧 total>=0 钳制更严）。
    with pytest.raises(ValueError):
        mgr.track(UsageRecord(provider=Provider.OPENAI, model="m",
                              input_tokens=-100000, output_tokens=0))
    assert mgr.total_cost >= 0


def test_budget_stored_usage_and_releases_nonfinite():
    from src.ai.budget import _evaluate, _normalise_usage
    usage = _normalise_usage({"calls": INF, "tokens": NAN, "cost": NAN,
                              "cost_complete": True, "cost_unknown_calls": INF})
    assert math.isfinite(usage["cost"]) and usage["cost"] > 0
    assert usage["cost_complete"] is False
    policy = {"enabled": True, "calls_limit": None, "tokens_limit": None,
              "cost_limit": 5.0, "period": "day", "warn_ratio": 0.8}
    releases = [{"extra_cost": NAN, "extra_calls": 0, "extra_tokens": 0,
                 "expires_at": "2999-01-01T00:00:00"},
                {"extra_cost": INF, "extra_calls": 0, "extra_tokens": 0,
                 "expires_at": "2999-01-01T00:00:00"}]
    view = _evaluate("emp", policy, {"calls": 0, "tokens": 0, "cost": 6.0,
                                     "cost_complete": True,
                                     "cost_unknown_calls": 0},
                     releases=releases)
    assert view["exceeded"] is True


def test_ops_console_balance_and_add_budget_nonfinite(tmp_path):
    from src.ai.ops_console import OpsStateStore, control_bot
    store = OpsStateStore(path=str(tmp_path / "ops.json"))
    for bad in (NAN, INF, -1.0, True):
        with pytest.raises(ValueError):
            store.set_balance_config("p", spend_cap=bad)
    with pytest.raises(ValueError):
        store.set_balance_config("p", alert_ratio=NAN)
    cfg = store.set_balance_config("p", spend_cap=5.0, alert_ratio=0.5)
    assert cfg["spend_cap"] == 5.0
    with pytest.raises(ValueError):
        control_bot("bot1", "add_budget", amount=NAN, store=store)
