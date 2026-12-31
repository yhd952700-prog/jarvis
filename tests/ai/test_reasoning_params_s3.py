"""第三季 S3-3 推理深度参数 plumbing 测试。

覆盖：
- 纯映射表：hard 档 × 支持模型带参数；非 hard / 不支持模型 / 未知厂商空；
- stub provider 捕获请求体：六家支持厂商在 hard 档时参数真透传；
- 非 hard 档不误带；不支持的模型请求体逐字无变化（零行为变化回归）；
- 记账面：usage_meter 快照能分辨带深度参数的调用；账本 reasoning 列
  落盘、老库迁移、usage_events / usage_summary by_reasoning 可读。
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.ai import reasoning_params as rp
from src.common import http_client
from src.ai.providers import (
    AnthropicProvider,
    DeepSeekProvider,
    GoogleProvider,
    MoonshotProvider,
    OllamaProvider,
    OpenAIProvider,
)
from src.ai.usage_meter import meter_scope, snapshot
from src.gateway import account_usage

MSGS = [{"role": "user", "content": "hello"}]


# ---------------------------------------------------------------- 映射表


@pytest.mark.parametrize(
    "provider,model,expected",
    [
        ("openai", "gpt-5", {"reasoning_effort": "high"}),
        ("openai", "o3-mini", {"reasoning_effort": "high"}),
        ("anthropic", "claude-sonnet-4-5", {"thinking": {"type": "enabled", "budget_tokens": 8192}}),
        ("google", "gemini-2.5-pro", {"thinking_config": {"thinking_budget": 8192}}),
        ("google", "gemini-3-pro", {"thinking_config": {"thinking_level": "HIGH"}}),
        ("deepseek", "deepseek-chat", {"thinking": {"type": "enabled"}, "reasoning_effort": "high"}),
        ("moonshot", "kimi-k2.5", {"thinking": {"type": "enabled"}}),
        ("moonshot", "kimi-k3", {"reasoning_effort": "high"}),
        ("ollama", "qwen3:32b", {"think": True}),
        ("ollama", "gpt-oss:20b", {"think": "high"}),
    ],
)
def test_mapping_hard_supported(provider, model, expected):
    assert rp.reasoning_params(provider, model, "hard") == expected
    assert rp.reasoning_label(provider, model, "hard").startswith(provider + ":")


@pytest.mark.parametrize(
    "provider,model",
    [
        ("openai", "gpt-4"),                 # 非推理模型：官方不支持
        ("openai", "gpt-3.5-turbo"),
        ("anthropic", "claude-3-5-sonnet"),  # 无手动扩展思考
        ("anthropic", "claude-opus-4-6"),    # 4.6 起手动模式被弃用
        ("google", "gemini-2.0-flash"),      # 无 thinkingConfig
        ("google", "gemini-1.5-pro"),
        ("moonshot", "moonshot-v1-8k"),      # v1 系无思考参数
        ("ollama", "llama3.1:8b"),           # 非思考模型
        ("mock", "gpt-5"),
        ("unknown-vendor", "gpt-5"),
    ],
)
def test_mapping_hard_unsupported_model_is_empty(provider, model):
    assert rp.reasoning_params(provider, model, "hard") == {}
    assert rp.reasoning_label(provider, model, "hard") == ""


@pytest.mark.parametrize("grade", ["light", "pinned", "", None])
def test_mapping_non_hard_never_carries(grade):
    for provider, model in [
        ("openai", "gpt-5"),
        ("anthropic", "claude-sonnet-4-5"),
        ("google", "gemini-2.5-pro"),
        ("deepseek", "deepseek-chat"),
        ("moonshot", "kimi-k2.5"),
        ("ollama", "qwen3:32b"),
    ]:
        assert rp.reasoning_params(provider, model, grade) == {}


# ---------------------------------------------------------------- 请求体捕获


class _FakeHTTPResponse:
    def __init__(self, payload):
        self.status_code = 200
        self._payload = payload

    def json(self):
        return self._payload

    def close(self):
        pass


def _capture_post(monkeypatch, payload):
    captured = {}

    def fake_post(method, url, json=None, **kwargs):
        captured["url"] = url
        captured["json"] = json
        return _FakeHTTPResponse(payload)

    monkeypatch.setattr(http_client, "http_request", fake_post)
    monkeypatch.setattr(http_client, "http_stream", fake_post)
    return captured


_OPENAI_PAYLOAD = {
    "choices": [{"message": {"content": "ok"}}],
    "usage": {"prompt_tokens": 3, "completion_tokens": 4, "total_tokens": 7},
}


def test_deepseek_hard_carries_thinking_and_effort(monkeypatch):
    captured = _capture_post(monkeypatch, _OPENAI_PAYLOAD)
    provider = DeepSeekProvider("deepseek", "deepseek-chat", api_key="sk-test")
    assert provider.chat(MSGS, route_grade="hard") == "ok"
    assert captured["json"]["thinking"] == {"type": "enabled"}
    assert captured["json"]["reasoning_effort"] == "high"
    assert provider.last_reasoning_label.startswith("deepseek:")


def test_deepseek_light_carries_nothing(monkeypatch):
    captured = _capture_post(monkeypatch, _OPENAI_PAYLOAD)
    provider = DeepSeekProvider("deepseek", "deepseek-chat", api_key="sk-test")
    provider.chat(MSGS, route_grade="light")
    assert captured["json"] == {"model": "deepseek-chat", "messages": MSGS, "stream": False}
    assert provider.last_reasoning_label == ""


def test_moonshot_hard_k2_carries_thinking_switch(monkeypatch):
    captured = _capture_post(monkeypatch, _OPENAI_PAYLOAD)
    provider = MoonshotProvider("moonshot", "kimi-k2.5", api_key="sk-test")
    provider.chat(MSGS, route_grade="hard")
    assert captured["json"]["thinking"] == {"type": "enabled"}
    assert "reasoning_effort" not in captured["json"]


def test_moonshot_unsupported_model_body_unchanged(monkeypatch):
    captured = _capture_post(monkeypatch, _OPENAI_PAYLOAD)
    provider = MoonshotProvider("moonshot", "moonshot-v1-8k", api_key="sk-test")
    provider.chat(MSGS, route_grade="hard")
    assert captured["json"] == {"model": "moonshot-v1-8k", "messages": MSGS, "stream": False}


def test_ollama_hard_carries_think(monkeypatch):
    captured = _capture_post(
        monkeypatch,
        {"message": {"content": "ok"}, "prompt_eval_count": 3, "eval_count": 4},
    )
    provider = OllamaProvider("ollama", "qwen3:32b")
    assert provider.chat(MSGS, route_grade="hard") == "ok"
    assert captured["json"]["think"] is True


def test_ollama_unsupported_model_body_unchanged(monkeypatch):
    captured = _capture_post(
        monkeypatch,
        {"message": {"content": "ok"}, "prompt_eval_count": 3, "eval_count": 4},
    )
    provider = OllamaProvider("ollama", "llama3.1:8b")
    provider.chat(MSGS, route_grade="hard")
    assert captured["json"] == {"model": "llama3.1:8b", "messages": MSGS, "stream": False}


def _fake_openai_client(captured):
    def create(**kwargs):
        captured.update(kwargs)
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="ok"))],
            usage=SimpleNamespace(prompt_tokens=3, completion_tokens=4, total_tokens=7),
            model="gpt-5",
        )

    return SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=create))
    )


def test_openai_hard_carries_reasoning_effort(monkeypatch):
    captured = {}
    provider = OpenAIProvider("openai", "gpt-5", api_key="sk-test")
    monkeypatch.setattr(provider, "_get_client", lambda: _fake_openai_client(captured))
    assert provider.chat(MSGS, route_grade="hard") == "ok"
    assert captured["reasoning_effort"] == "high"


def test_openai_non_reasoning_model_unchanged(monkeypatch):
    captured = {}
    provider = OpenAIProvider("openai", "gpt-4", api_key="sk-test")
    monkeypatch.setattr(provider, "_get_client", lambda: _fake_openai_client(captured))
    provider.chat(MSGS, route_grade="hard")
    assert "reasoning_effort" not in captured


def test_openai_light_carries_nothing(monkeypatch):
    captured = {}
    provider = OpenAIProvider("openai", "gpt-5", api_key="sk-test")
    monkeypatch.setattr(provider, "_get_client", lambda: _fake_openai_client(captured))
    provider.generate("hi", route_grade="light")
    assert "reasoning_effort" not in captured


def _fake_anthropic_client(captured):
    def create(**kwargs):
        captured.update(kwargs)
        return SimpleNamespace(
            content=[SimpleNamespace(type="text", text="ok")],
            usage=SimpleNamespace(input_tokens=3, output_tokens=4),
        )

    return SimpleNamespace(messages=SimpleNamespace(create=create))


def test_anthropic_hard_carries_thinking_and_bumps_max_tokens(monkeypatch):
    captured = {}
    provider = AnthropicProvider("anthropic", "claude-sonnet-4-5", api_key="sk-test")
    monkeypatch.setattr(provider, "_get_client", lambda: _fake_anthropic_client(captured))
    assert provider.generate("hi", route_grade="hard") == "ok"
    assert captured["thinking"] == {"type": "enabled", "budget_tokens": 8192}
    # 官方约束 budget_tokens < max_tokens：默认 1000 必须被抬到下限之上。
    assert captured["max_tokens"] >= 8192 + 1


def test_anthropic_light_unchanged(monkeypatch):
    captured = {}
    provider = AnthropicProvider("anthropic", "claude-sonnet-4-5", api_key="sk-test")
    monkeypatch.setattr(provider, "_get_client", lambda: _fake_anthropic_client(captured))
    provider.generate("hi", route_grade="light")
    assert "thinking" not in captured
    assert captured["max_tokens"] == 1000


def _install_fake_google_sdk(monkeypatch):
    """venv 未装 google-genai 时注入最小桩（只含本线用到的类型）。

    GenerateContentConfig / ThinkingConfig 只需把构造参数原样存住，
    供测试断言 thinking_budget 真的进了 config。
    """
    import sys

    class _Bag:
        def __init__(self, **kwargs):
            self.__dict__.update(kwargs)

    types_mod = SimpleNamespace(
        GenerateContentConfig=_Bag, ThinkingConfig=_Bag, HttpOptions=_Bag
    )
    genai_mod = SimpleNamespace(types=types_mod, Client=object)
    google_mod = SimpleNamespace(genai=genai_mod)
    monkeypatch.setitem(sys.modules, "google", google_mod)
    monkeypatch.setitem(sys.modules, "google.genai", genai_mod)
    monkeypatch.setitem(sys.modules, "google.genai.types", types_mod)


def _fake_google_client(captured):
    def generate_content(**kwargs):
        captured.update(kwargs)
        return SimpleNamespace(text="ok", usage_metadata=None)

    return SimpleNamespace(models=SimpleNamespace(generate_content=generate_content))


def test_google_hard_carries_thinking_budget(monkeypatch):
    _install_fake_google_sdk(monkeypatch)
    captured = {}
    provider = GoogleProvider("google", "gemini-2.5-pro", api_key="sk-test")
    monkeypatch.setattr(provider, "_get_client", lambda base_url: _fake_google_client(captured))
    assert provider.generate("hi", route_grade="hard") == "ok"
    config = captured["config"]
    assert config.thinking_config.thinking_budget == 8192


def test_google_unsupported_model_no_config(monkeypatch):
    _install_fake_google_sdk(monkeypatch)
    captured = {}
    provider = GoogleProvider("google", "gemini-2.0-flash", api_key="sk-test")
    monkeypatch.setattr(provider, "_get_client", lambda base_url: _fake_google_client(captured))
    provider.generate("hi", route_grade="hard")
    assert "config" not in captured


# ---------------------------------------------------------------- 记账面


def test_meter_snapshot_distinguishes_reasoning_calls(monkeypatch):
    captured = _capture_post(monkeypatch, _OPENAI_PAYLOAD)
    provider = DeepSeekProvider("deepseek", "deepseek-chat", api_key="sk-test")
    with meter_scope() as meter:
        provider.chat(MSGS, route_grade="hard")
        provider.chat(MSGS, route_grade="light")
    snap = snapshot(meter)
    assert snap["reasoning_calls"] == 1
    assert snap["reasoning"].startswith("deepseek:")
    assert captured  # 请求确实发出了


@pytest.fixture
def usage_db(tmp_path, monkeypatch):
    db = tmp_path / "usage.sqlite3"
    monkeypatch.setenv("JARVIS_ACCOUNT_USAGE_DB", str(db))
    account_usage._initialised.clear()
    return db


def test_ledger_records_reasoning_and_summary(usage_db):
    assert account_usage.record_usage(
        actor="alice", key_owner="alice", model="gpt-5",
        tokens_in=10, tokens_out=5, correlation_id="r1",
        route_grade="hard", reasoning="openai:reasoning_effort=high",
    )
    assert account_usage.record_usage(
        actor="alice", key_owner="alice", model="gpt-5",
        tokens_in=8, tokens_out=4, correlation_id="r2", route_grade="light",
    )
    events = account_usage.usage_events("alice", include_callers=True)
    by_corr = {e["correlation_id"]: e for e in events["events"]}
    assert by_corr["r1"]["reasoning"] == "openai:reasoning_effort=high"
    assert by_corr["r2"]["reasoning"] == ""
    summary = account_usage.usage_summary("alice", include_callers=True)
    by_reasoning = {b["reasoning"]: b for b in summary["by_reasoning"]}
    assert by_reasoning["openai:reasoning_effort=high"]["calls"] == 1
    assert by_reasoning[""]["calls"] == 1


def test_ledger_reasoning_column_migrates_old_db(usage_db):
    import sqlite3

    conn = sqlite3.connect(str(usage_db))
    conn.execute(
        "CREATE TABLE account_usage_events ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL,"
        " actor TEXT NOT NULL, key_owner TEXT NOT NULL,"
        " model TEXT NOT NULL DEFAULT '', tokens_in INTEGER NOT NULL DEFAULT 0,"
        " tokens_out INTEGER NOT NULL DEFAULT 0, estimated INTEGER NOT NULL DEFAULT 1,"
        " session_id TEXT NOT NULL DEFAULT '', correlation_id TEXT NOT NULL DEFAULT '')"
    )
    conn.commit()
    conn.close()
    account_usage._initialised.clear()
    assert account_usage.record_usage(
        actor="bob", key_owner="bob", model="gpt-5", tokens_in=1, tokens_out=1,
        correlation_id="m1", reasoning="deepseek:reasoning_effort=high",
    )
    events = account_usage.usage_events("bob", include_callers=True)
    assert events["events"][0]["reasoning"] == "deepseek:reasoning_effort=high"
