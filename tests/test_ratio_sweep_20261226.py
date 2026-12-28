"""Ratio sweep 2026-12-26: ratios must fail closed, never lie/crash."""
import pytest

NAN = float("nan")
INF = float("inf")
BAD_RATIOS = [NAN, INF, -INF, -0.1, 1.1, 80, True, False, "bad", None, object()]


def test_ratio_authority_units_and_clamp():
    from src.common.ratio_value import (
        bounded_ratio,
        clamped_unit_ratio,
        percent_value,
        ratio_or_default,
        unit_ratio,
    )

    assert unit_ratio(0) == 0.0
    assert unit_ratio("0.25") == 0.25
    assert unit_ratio(1) == 1.0
    for bad in BAD_RATIOS:
        assert unit_ratio(bad) is None
    assert percent_value(80) == 80.0
    assert percent_value(101) is None
    assert bounded_ratio(0.5, low=0.3, high=0.65) == 0.5
    assert bounded_ratio(0.2, low=0.3, high=0.65) is None
    assert ratio_or_default(NAN, 0.6) == 0.6
    assert clamped_unit_ratio(2.0) == 1.0
    assert clamped_unit_ratio(-2.0) == 0.0
    # The old max(0, min(1, nan)) idiom returned 1.0: maximum trust.
    assert clamped_unit_ratio(NAN, default=0.5) == 0.5
    assert clamped_unit_ratio(INF, default=0.5) == 0.5
    assert clamped_unit_ratio(True, default=0.5) == 0.5


def test_voiceprint_stored_threshold_cannot_widen_matching(monkeypatch):
    from src.voice import voiceprint

    for bad in (-1.0, -INF, NAN, INF, 0.0, 0.2, 0.9, True, "bad"):
        monkeypatch.setattr(
            voiceprint, "_get_record",
            lambda principal, bad=bad: {
                "embedding_enc": "x", "threshold": bad,
                "sample_count": 2, "calibrated": True,
            })
        status = voiceprint.voiceprint_status("alice")
        assert status["threshold"] == voiceprint.DEFAULT_THRESHOLD
    monkeypatch.setattr(
        voiceprint, "_get_record",
        lambda principal: {"embedding_enc": "x", "threshold": "0.42"})
    assert voiceprint.voiceprint_status("alice")["threshold"] == 0.42

    threshold, report = voiceprint.calibrate_threshold([NAN, INF, True, "bad"])
    assert threshold == voiceprint.DEFAULT_THRESHOLD
    assert report["calibrated"] is False
    threshold, report = voiceprint.calibrate_threshold([0.8, NAN, 0.7])
    assert threshold == pytest.approx(0.65)
    assert report["intra_min"] == 0.7


def test_clarify_invalid_confidence_or_threshold_asks_first(monkeypatch):
    from src.gateway import a2b

    monkeypatch.setattr(a2b, "load_state", lambda: {"clarify_threshold": NAN})
    assert a2b.get_clarify_threshold() == a2b.CLARIFY_DEFAULT_THRESHOLD
    monkeypatch.setattr(a2b, "load_state", lambda: {"clarify_threshold": 80})
    assert a2b.get_clarify_threshold() == a2b.CLARIFY_DEFAULT_THRESHOLD

    saved = {}
    monkeypatch.setattr(a2b, "load_state", lambda: {})
    monkeypatch.setattr(a2b, "save_state", lambda state: saved.update(state))
    for bad in BAD_RATIOS:
        with pytest.raises((TypeError, ValueError)):
            a2b.set_clarify_threshold(bad)
    assert saved == {}

    for bad in (NAN, INF, -0.1, 1.1, 85, True, "bad"):
        result = a2b.should_clarify("do it", confidence=bad, threshold=0.6)
        assert result["needs_clarify"] is True
    for bad in (NAN, INF, -0.1, 1.1, 60, True, "bad"):
        result = a2b.should_clarify("do it", confidence=0.9, threshold=bad)
        assert result["threshold"] == a2b.CLARIFY_DEFAULT_THRESHOLD
    assert a2b.should_clarify(
        "do it", confidence=0.9, threshold=0.6)["needs_clarify"] is False


def test_preference_confidence_rejected_and_stored_value_normalized(tmp_path):
    from src.ai.personal_context import PersonalContextManager, Preference

    assert Preference(key="k", value="v", confidence=NAN).confidence == 0.5
    assert Preference(key="k", value="v", confidence=INF).confidence == 0.5
    assert Preference(key="k", value="v", confidence=80).confidence == 0.5

    manager = PersonalContextManager(db_path=str(tmp_path / "profile.db"))
    try:
        for bad in BAD_RATIOS:
            with pytest.raises(ValueError):
                manager.set_preference("alice", "language", "zh", confidence=bad)
        pref = manager.set_preference(
            "alice", "language", "zh", confidence="0.8")
        assert pref.confidence == 0.8
        # Legacy/hand-edited rows cannot poison sorting or JSON output.
        manager._conn.execute(
            "UPDATE profile_preferences SET confidence = ? "
            "WHERE principal_id = ? AND key = ?",
            (INF, "alice", "language"))
        manager._conn.commit()
        assert manager.get_preference("alice", "language").confidence == 0.5
        assert manager.get_all_preferences("alice")["language"].confidence == 0.5
    finally:
        manager._conn.close()


def test_ops_balance_stored_alert_ratio_falls_back(tmp_path):
    import json

    from src.ai.ops_console import DEFAULT_ALERT_RATIO, OpsStateStore

    path = tmp_path / "ops.json"
    for bad in (NAN, INF, -0.1, 80, True, "bad"):
        path.write_text(json.dumps(
            {"balance": {"p": {"alert_ratio": bad, "spend_cap": 10}}}))
        store = OpsStateStore(path=str(path))
        assert store.balance_config("p")["alert_ratio"] == DEFAULT_ALERT_RATIO
        # Updating another field must not echo the poisoned stored ratio.
        cfg = store.set_balance_config("p", spend_cap=12.0)
        assert cfg["alert_ratio"] == DEFAULT_ALERT_RATIO
    store = OpsStateStore(path=str(path))
    with pytest.raises(ValueError):
        store.set_balance_config("p", alert_ratio=80)
    with pytest.raises(ValueError):
        store.set_balance_config("p", alert_ratio=True)
    assert store.set_balance_config(
        "p", alert_ratio="0.75")["alert_ratio"] == 0.75


def test_advanced_budget_stored_ratio_and_soft_limit_do_not_crash():
    from src.workbench.advanced_config import budget_status, validate_advanced_config

    for bad in (NAN, INF, -INF, -0.1, 80, True, "bad"):
        status = budget_status(
            {"budget": {"soft_limit_usd": 10, "warn_at_ratio": bad}},
            spent_usd=9)
        assert status["evaluation"]["warn_percent"] == 80
    for bad in (NAN, INF, -INF, True, "bad"):
        status = budget_status(
            {"budget": {"soft_limit_usd": bad, "warn_at_ratio": 0.8}},
            spent_usd=9)
        assert status["level"] == "ok"
        assert status["soft_limit_usd"] is None

    base = {
        "collaboration": {}, "security": {}, "notifications": {},
    }
    for bad in (NAN, INF, True, "bad"):
        with pytest.raises(Exception):
            validate_advanced_config({
                **base,
                "budget": {"soft_limit_usd": bad, "warn_at_ratio": 0.8},
            })
    for bad in (NAN, INF, True, 80):
        with pytest.raises(Exception):
            validate_advanced_config({
                **base,
                "budget": {"soft_limit_usd": 10, "warn_at_ratio": bad},
            })


def test_provider_success_rate_is_a_unit_ratio():
    from src.api.providers_metrics import ProviderMetric, ProviderMetricsRepository

    repo = ProviderMetricsRepository("sqlite:///:memory:")
    try:
        for bad in BAD_RATIOS:
            with pytest.raises(ValueError):
                repo.record(ProviderMetric(
                    provider="p", model="m", timestamp="2026-01-01T00:00:00Z",
                    latency_ms=1.0, success_rate=bad))
        assert repo.count() == 0
        repo.record(ProviderMetric(
            provider="p", model="m", timestamp="2026-01-01T00:00:00Z",
            latency_ms=1.0, success_rate="0.99"))
        assert repo.list_recent()[0]["success_rate"] == 0.99
    finally:
        repo.close()


def test_trust_clamp_nan_never_becomes_maximum():
    from src.kernels.identity import IdentityManager as KernelIdentityManager
    from src.kernels.identity._persistence import _canonical_trust, _coerce_trust_number

    assert _coerce_trust_number(NAN) is None
    assert _coerce_trust_number(INF) is None
    assert _coerce_trust_number(True) is None
    assert _canonical_trust(NAN) != "1.000000"

    kernel = KernelIdentityManager()
    identity = kernel.create_identity("ratio-agent", trust_score=NAN)
    assert identity is not None
    assert identity.trust_score == 0.5
    identity = kernel.create_identity("ratio-agent-2", trust_score=2.0)
    assert identity.trust_score == 1.0


def test_evaluation_criteria_thresholds_and_weights():
    from src.kernels.evaluation import EvaluationCriteria

    for kwargs in (
        {"success_threshold": NAN},
        {"success_threshold": -0.1},
        {"success_threshold": 90},
        {"success_threshold": True},
        {"custom_weights": {"a": NAN}},
        {"custom_weights": {"a": -1.0}},
        {"custom_weights": {"a": True}},
    ):
        with pytest.raises(ValueError):
            EvaluationCriteria(**kwargs)
    criteria = EvaluationCriteria(custom_weights={"a": "2.5"})
    assert criteria.custom_weights == {"a": 2.5}


def test_cost_tracker_alert_thresholds_are_unit_ratios():
    from src.cost.cost_tracker import Budget, CostTracker

    for bad in ([NAN], [INF], [-0.1], [80], [True], ["bad"], [0.0]):
        with pytest.raises(ValueError):
            CostTracker(alert_thresholds=bad)
    tracker = CostTracker(alert_thresholds=["0.5", 0.8, 1.0, 0.8])
    assert tracker.alert_thresholds == [0.5, 0.8, 1.0]

    budget = Budget(name="b", limit=10.0, current_spend=9.0)
    for bad in (NAN, INF, True, "bad"):
        with pytest.raises(ValueError):
            budget.evaluate(warn_percent=bad)
    assert budget.evaluate(warn_percent=80).warn_percent == 80
