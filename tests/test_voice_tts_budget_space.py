"""云端 TTS 预算 Space 后加层（第四批重启 A）。

口径：判定仍只来自 Paperclip budget_policy 唯一引擎；observed 恒为
账户总额（任一 Space 不能靠自身切片过滤漏拦）；台账新增 per-Space
拆分（旧格式兼容、总额权威不变）；global/空归一为未绑；带 Space 的
status 只露自身切片、不露他 Space 拆分；网关 speak/status 的
space_id 服务端验 membership（非成员中性 404、不发请求）；Bot 工具
只认服务端 contextvar Space，不认调用方自报 space_id。
"""

from __future__ import annotations

import json

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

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


def test_per_space_split_sums_to_account_total(ledger):
    voice_providers.record_tts_spend(0.30, space_id="space-a")
    voice_providers.record_tts_spend(0.20, space_id="space-b")
    voice_providers.record_tts_spend(0.10)  # unbound
    status = voice_providers.tts_cloud_budget_status()
    assert status["spent_today_usd"] == pytest.approx(0.60)
    assert status["spend_by_space_today_usd"] == {
        "space-a": pytest.approx(0.30),
        "space-b": pytest.approx(0.20),
    }
    assert status["unbound_spent_today_usd"] == pytest.approx(0.10)
    split = sum(status["spend_by_space_today_usd"].values())
    assert split + status["unbound_spent_today_usd"] == pytest.approx(
        status["spent_today_usd"]
    )


def test_cross_space_spend_still_blocks_via_account_total(ledger, monkeypatch):
    monkeypatch.setenv("JARVIS_VOICE_TTS_DAILY_CAP_USD", "0.50")
    voice_providers.record_tts_spend(0.49, space_id="space-b")
    # Space A 自身切片为 0，也不能越过账户总额上限（防漏拦）。
    with pytest.raises(TtsBudgetExceededError):
        voice_providers.check_tts_budget(0.02, 100, "tts-1", space_id="space-a")
    status_a = voice_providers.tts_cloud_budget_status(space_id="space-a")
    assert status_a["space_spent_today_usd"] == pytest.approx(0.0)
    assert status_a["spent_today_usd"] == pytest.approx(0.49)
    assert status_a["evaluations"]["daily"]["observed_amount"] == 490000
    assert status_a["evaluations"]["daily"]["scope_type"] == "space"
    assert status_a["evaluations"]["daily"]["scope_id"] == "space-a"


def test_space_status_does_not_expose_other_space_split(ledger):
    voice_providers.record_tts_spend(0.30, space_id="space-a")
    voice_providers.record_tts_spend(0.20, space_id="space-b")
    status_a = voice_providers.tts_cloud_budget_status(space_id="space-a")
    assert status_a["space_spent_today_usd"] == pytest.approx(0.30)
    assert "spend_by_space_today_usd" not in status_a
    assert "space-b" not in json.dumps(status_a)


def test_global_normalizes_to_unbound(ledger):
    voice_providers.record_tts_spend(0.10, space_id="global")
    voice_providers.record_tts_spend(0.05, space_id="  ")
    status = voice_providers.tts_cloud_budget_status(space_id="global")
    assert status["space_id"] == ""
    assert status["spend_by_space_today_usd"] == {}
    assert status["unbound_spent_today_usd"] == pytest.approx(0.15)
    assert status["evaluations"]["daily"]["scope_type"] == "agent"
    assert status["evaluations"]["daily"]["scope_id"] == "voice:cloud-tts"


def test_old_ledger_without_spaces_loads_and_upgrades(ledger):
    day, month = voice_providers._today_month_keys()
    ledger.write_text(
        json.dumps({"days": {day: 0.40}, "months": {month: 0.40}}),
        encoding="utf-8",
    )
    status = voice_providers.tts_cloud_budget_status()
    assert status["spent_today_usd"] == pytest.approx(0.40)
    assert status["unbound_spent_today_usd"] == pytest.approx(0.40)
    voice_providers.record_tts_spend(0.10, space_id="space-a")
    status = voice_providers.tts_cloud_budget_status()
    assert status["spent_today_usd"] == pytest.approx(0.50)
    assert status["spend_by_space_today_usd"]["space-a"] == pytest.approx(0.10)
    assert status["unbound_spent_today_usd"] == pytest.approx(0.40)


def test_corrupt_space_entries_never_reduce_total(ledger, monkeypatch):
    monkeypatch.setenv("JARVIS_VOICE_TTS_DAILY_CAP_USD", "0.50")
    day, month = voice_providers._today_month_keys()
    ledger.write_text(
        json.dumps(
            {
                "days": {day: 0.49},
                "months": {month: 0.49},
                "spaces": {"space-a": "junk", "global": {"days": {day: 9}}},
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(TtsBudgetExceededError):
        voice_providers.check_tts_budget(0.02, 100, "tts-1", space_id="space-a")
    status = voice_providers.tts_cloud_budget_status(space_id="space-a")
    assert status["spent_today_usd"] == pytest.approx(0.49)
    assert status["space_spent_today_usd"] == pytest.approx(0.0)


def _gateway_client(monkeypatch, *, member: bool):
    import src.gateway.voice as gateway_voice
    from src.gateway.account_context import (
        AccountContext,
        require_account_principal,
    )

    def fake_require_space_context(context, space_id, required_roles=None):
        if not member:
            raise HTTPException(
                404,
                detail={
                    "code": "company_or_space_not_found",
                    "message": "找不到该员工/Space",
                },
            )
        return object()

    monkeypatch.setattr(
        gateway_voice, "require_space_context", fake_require_space_context
    )
    app = FastAPI()
    app.include_router(gateway_voice.router)
    from src.kernels.identity import _accounts

    node = _accounts.AccountNode(
        principal="jarvis", parent_id=None, depth=0, root_id="jarvis"
    )
    app.dependency_overrides[require_account_principal] = lambda: AccountContext(
        principal="jarvis", node=node, subtree=("jarvis",)
    )
    return TestClient(app, raise_server_exceptions=False)


def test_gateway_speak_nonmember_space_is_neutral_404(ledger, monkeypatch):
    calls = []

    class FakeProvider:
        def synthesize(self, text, voice="", speed=1.0, space_id=""):
            calls.append(space_id)
            raise AssertionError("非成员 Space 不许走到合成")

    monkeypatch.setattr(
        "src.gateway.voice.get_tts_provider", lambda: FakeProvider()
    )
    client = _gateway_client(monkeypatch, member=False)
    resp = client.post(
        "/v1/voice/speak", json={"text": "hi", "space_id": "space-b"}
    )
    assert resp.status_code == 404
    assert calls == []


def test_gateway_speak_member_space_reaches_provider(ledger, monkeypatch):
    seen = {}

    class FakeResult:
        wav_bytes = b"RIFF-fake"
        voice = "alloy"
        engine = "local"
        estimated_cost_usd = 0.0
        chars = 2

    class FakeProvider:
        def synthesize(self, text, voice="", speed=1.0, space_id=""):
            seen["space_id"] = space_id
            return FakeResult()

    monkeypatch.setattr(
        "src.gateway.voice.get_tts_provider", lambda: FakeProvider()
    )
    client = _gateway_client(monkeypatch, member=True)
    resp = client.post(
        "/v1/voice/speak", json={"text": "hi", "space_id": "space-a"}
    )
    assert resp.status_code == 200
    assert seen["space_id"] == "space-a"
    # global 归一未绑，不触发 membership 校验面（member=False 也放行）。
    client2 = _gateway_client(monkeypatch, member=False)
    resp2 = client2.post(
        "/v1/voice/speak", json={"text": "hi", "space_id": "global"}
    )
    assert resp2.status_code == 200
    assert seen["space_id"] == ""


def test_bot_tool_uses_server_context_space_not_self_reported(
    ledger, monkeypatch, tmp_path
):
    from src.ai.tools.voice_tools import voice_speak
    from src.kernels.memory import memory_space_context

    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    seen = {}

    class FakeResult:
        wav_bytes = b"RIFF-fake"
        voice = "alloy"
        engine = "local"
        sample_rate = 24000
        estimated_cost_usd = 0.0
        chars = 2

    class FakeProvider:
        def synthesize(self, text, voice="", speed=1.0, space_id=""):
            seen["space_id"] = space_id
            return FakeResult()

    monkeypatch.setattr(
        "src.ai.tools.voice_tools.get_tts_provider", lambda: FakeProvider()
    )
    with memory_space_context("space-a"):
        out = voice_speak("hi", space_id="space-b")  # 自报不作数
    assert out["success"] is True, out
    assert seen["space_id"] == "space-a"
    assert out["space_id"] == "space-a"
    out2 = voice_speak("hi", space_id="space-b")  # 无服务端上下文 = 未绑
    assert out2["success"] is True, out2
    assert seen["space_id"] == ""
