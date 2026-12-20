"""云端 TTS 成本上限（Phase 4 stubs 线，英文 TTS 真接通的条件）。

价目以 OpenAI 官方定价页为准（2026-12-08 实查：tts-1 $15 / 100 万字符、
tts-1-hd $30 / 100 万字符）。断言：

* 估算：tts-1 / tts-1-hd / 未知模型（保守最高价）三档都算得对；
* 上限：日/月上限任一超了即调用前拒绝（TtsBudgetExceededError），
  拒绝时不发任何 HTTP 请求、不花钱、不记账；
* 记账：成功调用的预估成本累进当日/当月台账（UTC），失败调用不记账；
* 上报：状态端点报上限/已花/剩余；网关 speak 成功时响应头带本次预估
  成本、超限时 429 + 全数字段；Bot 工具超限时 success False +
  status ``budget_exceeded``。

云端用本地假 HTTP 服务（127.0.0.1 随机端口），不碰外网、不花真钱；
台账落在 conftest 指的临时数据目录（JARVIS_DATA_DIR），不碰真实台账。
"""

from __future__ import annotations

import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.voice import providers as voice_providers
from src.voice.providers import TtsBudgetExceededError


class _CloudStub:
    """假云端语音服务：只接 /audio/speech，回固定 wav 字节；记调用次数。"""

    def __init__(self, fail: bool = False) -> None:
        self.calls: list[dict] = []
        self.fail = fail
        stub = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):  # 静音
                pass

            def do_POST(self):  # noqa: N802
                length = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(length) if length else b""
                stub.calls.append({"path": self.path, "body": body})
                if stub.fail:
                    self.send_response(500)
                    self.end_headers()
                    self.wfile.write(b'{"error": "boom"}')
                    return
                payload = b"RIFF-fake-wav-bytes"
                self.send_response(200)
                self.send_header("Content-Type", "audio/wav")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base_url = f"http://127.0.0.1:{self.server.server_address[1]}"

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()


@pytest.fixture()
def cloud(monkeypatch):
    stub = _CloudStub()
    monkeypatch.setenv("JARVIS_VOICE_OPENAI_BASE_URL", stub.base_url)
    monkeypatch.setenv("JARVIS_VOICE_OPENAI_KEY", "sk-test-secret-key")
    monkeypatch.setenv("JARVIS_VOICE_TTS_PROVIDER", "openai")
    yield stub
    stub.close()


def _ledger(monkeypatch) -> Path:
    return Path(os.environ["JARVIS_DATA_DIR"]) / "voice" / "cloud_tts_spend.json"


# ----------------------------------------------------------------------
# 估算与上限解析（纯函数，不发请求）
# ----------------------------------------------------------------------
def test_estimate_tts1_rate():
    est = voice_providers.estimate_tts_cost_usd("tts-1", 2000)
    assert est["price_per_million_usd"] == pytest.approx(15.0)
    assert est["estimated_cost_usd"] == pytest.approx(0.03)
    assert est["price_basis"] == "openai-listed"


def test_estimate_tts1_hd_rate():
    est = voice_providers.estimate_tts_cost_usd("tts-1-hd", 2000)
    assert est["price_per_million_usd"] == pytest.approx(30.0)
    assert est["estimated_cost_usd"] == pytest.approx(0.06)


def test_estimate_unknown_model_is_conservative():
    est = voice_providers.estimate_tts_cost_usd("gpt-4o-mini-tts", 2000)
    assert est["price_per_million_usd"] == pytest.approx(30.0)
    assert est["price_basis"] == "fallback-highest-known"
    assert est["estimated_cost_usd"] == pytest.approx(0.06)


def test_caps_default_and_invalid_env(monkeypatch):
    monkeypatch.delenv("JARVIS_VOICE_TTS_DAILY_CAP_USD", raising=False)
    monkeypatch.delenv("JARVIS_VOICE_TTS_MONTHLY_CAP_USD", raising=False)
    assert voice_providers.tts_daily_cap_usd() == pytest.approx(1.0)
    assert voice_providers.tts_monthly_cap_usd() == pytest.approx(5.0)
    monkeypatch.setenv("JARVIS_VOICE_TTS_DAILY_CAP_USD", "banana")
    monkeypatch.setenv("JARVIS_VOICE_TTS_MONTHLY_CAP_USD", "-3")
    assert voice_providers.tts_daily_cap_usd() == pytest.approx(1.0)
    assert voice_providers.tts_monthly_cap_usd() == pytest.approx(5.0)
    monkeypatch.setenv("JARVIS_VOICE_TTS_DAILY_CAP_USD", "2.5")
    assert voice_providers.tts_daily_cap_usd() == pytest.approx(2.5)


# ----------------------------------------------------------------------
# 拒绝：调用前拦住，不发请求、不记账
# ----------------------------------------------------------------------
def test_daily_cap_refuses_before_any_http(monkeypatch, cloud):
    monkeypatch.setenv("JARVIS_VOICE_TTS_DAILY_CAP_USD", "0.0001")
    text = "Hello world, this is a test sentence for budget refusal."  # 约 57 字，预估约 $0.0009
    with pytest.raises(TtsBudgetExceededError) as excinfo:
        voice_providers.get_tts_provider().synthesize(text)
    assert cloud.calls == [], "超限拒绝必须在发请求前拦住"
    assert excinfo.value.daily_cap_usd == pytest.approx(0.0001)
    assert excinfo.value.estimated_cost_usd > 0.0001
    assert "上限" in str(excinfo.value)
    assert not _ledger(monkeypatch).exists(), "拒绝的调用不许记账"


def test_monthly_cap_refuses_even_when_daily_ok(monkeypatch, cloud):
    monkeypatch.setenv("JARVIS_VOICE_TTS_DAILY_CAP_USD", "10")
    monkeypatch.setenv("JARVIS_VOICE_TTS_MONTHLY_CAP_USD", "0.0001")
    with pytest.raises(TtsBudgetExceededError) as excinfo:
        voice_providers.get_tts_provider().synthesize("Hello world, this is a test.")
    assert cloud.calls == []
    assert excinfo.value.monthly_cap_usd == pytest.approx(0.0001)


def test_zero_daily_cap_is_off(monkeypatch, cloud):
    monkeypatch.setenv("JARVIS_VOICE_TTS_DAILY_CAP_USD", "0")
    with pytest.raises(TtsBudgetExceededError):
        voice_providers.get_tts_provider().synthesize("Hello.")
    assert cloud.calls == []


# ----------------------------------------------------------------------
# 记账：成功累进，失败不记；状态上报上限/已花/剩余
# ----------------------------------------------------------------------
def test_success_records_spend_and_status_reports_it(monkeypatch, cloud):
    text = "x" * 1000  # tts-1 预估 $0.015
    result = voice_providers.get_tts_provider().synthesize(text)
    assert result.wav_bytes == b"RIFF-fake-wav-bytes"
    assert result.estimated_cost_usd == pytest.approx(0.015)
    assert result.chars == 1000
    assert len(cloud.calls) == 1
    ledger = json.loads(_ledger(monkeypatch).read_text(encoding="utf-8"))
    assert sum(ledger["days"].values()) == pytest.approx(0.015)
    assert sum(ledger["months"].values()) == pytest.approx(0.015)
    status = voice_providers.tts_cloud_budget_status()
    assert status["spent_today_usd"] == pytest.approx(0.015)
    assert status["spent_this_month_usd"] == pytest.approx(0.015)
    assert status["remaining_today_usd"] == pytest.approx(1.0 - 0.015)
    assert status["remaining_this_month_usd"] == pytest.approx(5.0 - 0.015)
    assert status["daily_cap_usd"] == pytest.approx(1.0)
    # 第二次成功调用继续累进
    voice_providers.get_tts_provider().synthesize(text)
    assert voice_providers.tts_cloud_budget_status()["spent_today_usd"] == pytest.approx(0.03)


def test_failed_call_records_no_spend(monkeypatch):
    stub = _CloudStub(fail=True)
    monkeypatch.setenv("JARVIS_VOICE_OPENAI_BASE_URL", stub.base_url)
    monkeypatch.setenv("JARVIS_VOICE_OPENAI_KEY", "sk-test-secret-key")
    monkeypatch.setenv("JARVIS_VOICE_TTS_PROVIDER", "openai")
    try:
        with pytest.raises(RuntimeError):
            voice_providers.get_tts_provider().synthesize("Hello.")
    finally:
        stub.close()
    assert not _ledger(monkeypatch).exists(), "失败调用不许记账"


def test_pipeline_status_reports_cost_block_when_cloud(monkeypatch, cloud):
    status = voice_providers.voice_pipeline_status()
    assert status["providers"]["tts"] == "openai"
    cost = status["tts"]["cost"]
    assert cost["daily_cap_usd"] == pytest.approx(1.0)
    assert cost["monthly_cap_usd"] == pytest.approx(5.0)
    assert cost["spent_today_usd"] == pytest.approx(0.0)
    assert cost["model"] == "tts-1"


def test_pipeline_status_has_no_cost_block_when_local(monkeypatch):
    monkeypatch.delenv("JARVIS_VOICE_TTS_PROVIDER", raising=False)
    status = voice_providers.voice_pipeline_status()
    assert status["providers"]["tts"] == "local"
    assert "cost" not in status["tts"]


# ----------------------------------------------------------------------
# 网关：成功带成本响应头，超限 429 + 全数字段
# ----------------------------------------------------------------------
def _gateway_client():
    import src.gateway.voice as gateway_voice
    from src.gateway.account_context import (
        AccountContext,
        require_account_principal,
    )
    from src.kernels.identity import _accounts

    app = FastAPI()
    app.include_router(gateway_voice.router)
    # speak/status 现带 AccountContext（Space 后加层服务端验 membership，
    # 生产由 _require_human 同 bearer 挂载）；裸路由测试注入根上下文。
    node = _accounts.AccountNode(
        principal="jarvis", parent_id=None, depth=0, root_id="jarvis"
    )
    app.dependency_overrides[require_account_principal] = lambda: AccountContext(
        principal="jarvis", node=node, subtree=("jarvis",)
    )
    return TestClient(app)


def test_gateway_speak_success_carries_cost_headers(monkeypatch, cloud):
    client = _gateway_client()
    resp = client.post("/v1/voice/speak", json={"text": "Hello world"})
    assert resp.status_code == 200
    assert resp.content == b"RIFF-fake-wav-bytes"
    # 11 字 × $15/100 万 = $0.000165
    assert float(resp.headers["x-estimated-cost-usd"]) == pytest.approx(0.000165)
    assert resp.headers["x-tts-chars"] == "11"
    assert float(resp.headers["x-tts-daily-spent-usd"]) == pytest.approx(0.000165)
    assert float(resp.headers["x-tts-monthly-spent-usd"]) == pytest.approx(0.000165)


def test_gateway_speak_over_cap_is_429(monkeypatch, cloud):
    monkeypatch.setenv("JARVIS_VOICE_TTS_DAILY_CAP_USD", "0.0001")
    client = _gateway_client()
    resp = client.post("/v1/voice/speak", json={"text": "Hello world, this is a test."})
    assert resp.status_code == 429
    detail = resp.json()["detail"]
    assert detail["estimated_cost_usd"] > 0.0001
    assert detail["daily_cap_usd"] == pytest.approx(0.0001)
    assert detail["daily_spent_usd"] == pytest.approx(0.0)
    assert cloud.calls == [], "429 拒绝必须在发请求前拦住"


def test_gateway_status_reports_cost_block(monkeypatch, cloud):
    client = _gateway_client()
    body = client.get("/v1/voice/status").json()
    assert body["tts"]["cost"]["daily_cap_usd"] == pytest.approx(1.0)
    assert body["tts"]["cost"]["spent_today_usd"] == pytest.approx(0.0)


# ----------------------------------------------------------------------
# Bot 工具：超限 budget_exceeded，成功带成本字段
# ----------------------------------------------------------------------
def test_tool_speak_over_cap_is_budget_exceeded(monkeypatch, cloud):
    from src.ai.tools.voice_tools import voice_speak

    monkeypatch.setenv("JARVIS_VOICE_TTS_DAILY_CAP_USD", "0.0001")
    out = voice_speak("Hello world, this is a test.")
    assert out["success"] is False
    assert out["status"] == "budget_exceeded"
    assert "上限" in out["error"]
    assert cloud.calls == []


def test_tool_speak_success_reports_cost(monkeypatch, cloud):
    from src.ai.tools.voice_tools import voice_speak

    out = voice_speak("Hello world")  # 11 字，tts-1 预估 $0.000165
    assert out["success"] is True, out.get("error", "")
    assert out["engine"] == "openai-audio"
    assert out["estimated_cost_usd"] == pytest.approx(0.000165)
    assert out["chars"] == 11
    assert Path(out["path"]).is_file()
    Path(out["path"]).unlink()
