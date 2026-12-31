"""云端 TTS 预算判定收敛 Paperclip budget_policy 唯一引擎（第四批 A）。

负测先行：恰达上限放行/差一 micro 拒绝/sub-cent 不被分币引擎吞掉/
未定价模型软警告不按 0 不单独硬拦/blocks_work 恒 False/Space scope
绑定且 observed 恒为账户总额（跨 Space 不漏拦）。旧 providers 自研
阈值比较（spent + estimate > cap）删除后，判定只来自引擎 evaluation；
台账/价目/上限 env/拒绝异常形状不变，用户自设上限的硬执行仍归调用方。
"""

from __future__ import annotations

import pytest

from src.voice import providers as voice_providers
from src.voice.providers import TtsBudgetExceededError


@pytest.fixture()
def ledger(monkeypatch, tmp_path):
    path = tmp_path / "cloud_tts_spend.json"
    monkeypatch.setenv("JARVIS_VOICE_TTS_SPEND_FILE", str(path))
    monkeypatch.delenv("JARVIS_VOICE_TTS_MODEL", raising=False)
    monkeypatch.setenv("JARVIS_VOICE_TTS_DAILY_CAP_USD", "1")
    monkeypatch.setenv("JARVIS_VOICE_TTS_MONTHLY_CAP_USD", "5")
    return path


def test_status_evaluations_come_from_single_engine(ledger):
    voice_providers.record_tts_spend(0.015)
    status = voice_providers.tts_cloud_budget_status()
    assert status["blocks_work"] is False
    assert status["unpriced"] is False
    assert status["cost_complete"] is True
    assert status["price_basis"] == "openai-listed"
    for window in ("daily", "monthly"):
        evaluation = status["evaluations"][window]
        assert evaluation["source"] == "paperclip_budget_policy"
        assert evaluation["metric"] == "billed_micro_usd"
        assert evaluation["observed_amount"] == 15000
        assert evaluation["unpriced_event_count"] == 0
        assert evaluation["status"] == "ok"
    assert status["evaluations"]["monthly"]["window_kind"] == "calendar_month_utc"
    assert status["remaining_today_usd"] == pytest.approx(1.0 - 0.015)


def test_exactly_at_cap_allowed_one_micro_over_refused(ledger, monkeypatch):
    monkeypatch.setenv("JARVIS_VOICE_TTS_DAILY_CAP_USD", "0.03")
    voice_providers.record_tts_spend(0.015)
    # spent + estimate == cap: legacy semantics allow (refuse only over).
    voice_providers.check_tts_budget(0.015, 1000, "tts-1")
    with pytest.raises(TtsBudgetExceededError) as excinfo:
        voice_providers.check_tts_budget(0.015001, 1000, "tts-1")
    assert excinfo.value.evaluations["daily"]["remaining_amount"] == -1
    assert excinfo.value.evaluations["daily"]["source"] == "paperclip_budget_policy"


def test_sub_cent_cap_not_rounded_away(ledger, monkeypatch):
    monkeypatch.setenv("JARVIS_VOICE_TTS_DAILY_CAP_USD", "0.0005")
    voice_providers.check_tts_budget(0.0005, 33, "tts-1")
    with pytest.raises(TtsBudgetExceededError):
        voice_providers.check_tts_budget(0.000501, 34, "tts-1")


def test_zero_cap_refuses_positive_estimate_allows_zero(ledger, monkeypatch):
    monkeypatch.setenv("JARVIS_VOICE_TTS_DAILY_CAP_USD", "0")
    voice_providers.check_tts_budget(0.0, 0, "tts-1")
    with pytest.raises(TtsBudgetExceededError):
        voice_providers.check_tts_budget(0.000001, 1, "tts-1")


def test_warn_threshold_from_engine(ledger):
    voice_providers.record_tts_spend(0.85)
    status = voice_providers.tts_cloud_budget_status()
    assert status["evaluations"]["daily"]["status"] == "warning"
    assert status["evaluations"]["daily"]["utilization_percent"] == pytest.approx(85.0)
    assert status["blocks_work"] is False


def test_unpriced_model_soft_warning_never_zero_never_solo_block(ledger, monkeypatch):
    monkeypatch.setenv("JARVIS_VOICE_TTS_MODEL", "gpt-4o-mini-tts")
    status = voice_providers.tts_cloud_budget_status()
    assert status["unpriced"] is True
    assert status["cost_complete"] is False
    assert status["price_basis"] == "fallback-highest-known"
    # Fallback estimate is the highest known char price, never 0.
    assert status["price_per_million_usd"] == pytest.approx(30.0)
    daily = status["evaluations"]["daily"]
    assert daily["unpriced_event_count"] == 1
    assert daily["status"] == "warning"  # never silently ok
    assert status["blocks_work"] is False
    # Unpriced alone does not hard-block under the cap...
    voice_providers.check_tts_budget(0.06, 2000, "gpt-4o-mini-tts")
    # ...but the conservative fallback estimate still guards the cap.
    monkeypatch.setenv("JARVIS_VOICE_TTS_DAILY_CAP_USD", "0.05")
    with pytest.raises(TtsBudgetExceededError):
        voice_providers.check_tts_budget(0.06, 2000, "gpt-4o-mini-tts")


def test_space_scope_binds_evaluation_and_total_never_leaks(ledger, monkeypatch):
    monkeypatch.setenv("JARVIS_VOICE_TTS_DAILY_CAP_USD", "0.03")
    voice_providers.record_tts_spend(0.02)
    status = voice_providers.tts_cloud_budget_status(space_id="space-b")
    daily = status["evaluations"]["daily"]
    assert daily["scope_type"] == "space"
    assert daily["scope_id"] == "space-b"
    assert daily["space_id"] == "space-b"
    assert status["space_id"] == "space-b"
    # The cap protects the owner's cloud account: observed is the
    # account total in every Space, so another Space cannot spend
    # past the cap by filtering its own (empty) slice.
    assert daily["observed_amount"] == 20000
    with pytest.raises(TtsBudgetExceededError):
        voice_providers.check_tts_budget(0.015, 1000, "tts-1", space_id="space-b")


def test_global_is_not_a_space_id(ledger):
    status = voice_providers.tts_cloud_budget_status(space_id="global")
    daily = status["evaluations"]["daily"]
    assert status["space_id"] == ""
    assert daily["scope_type"] == "agent"
    assert daily["scope_id"] == "voice:cloud-tts"
    assert daily["space_id"] == ""


def test_sidecar_unavailable_fails_closed_no_local_judgement(ledger, monkeypatch):
    """TS 唯一判定不可用时 fail-closed：绝不回落 Python 本地判定、
    绝不伪造 ok（双引擎口径，与其他预算适配面一致）。"""
    import src.dual_engine.budget as dual_budget
    from src.dual_engine.computer import SidecarUnavailableError

    class DownClient:
        def call(self, method, space_id, params=None):
            raise SidecarUnavailableError("budget policy sidecar unavailable: down")

    monkeypatch.setattr(dual_budget, "_default_client", DownClient())
    with pytest.raises(SidecarUnavailableError):
        voice_providers.tts_cloud_budget_status()
    with pytest.raises(SidecarUnavailableError):
        voice_providers.check_tts_budget(0.01, 10, "tts-1")
