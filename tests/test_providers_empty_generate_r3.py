"""R3 FI F5 回归：四家 generate() 对 200 空内容抛 ProviderEmptyResponseError。

旧口径：OpenAI/Anthropic/Google/Ollama 的 generate() 对空内容返回
空串/None，直调方会把空回复记成成功；Moonshot/DeepSeek 早已在本层
抛错。现四家与之对齐。
"""
from __future__ import annotations

import sys
import types as _types

import httpx
import pytest

from error_types import ProviderEmptyResponseError
from src.common import http_client
from src.ai import providers as providers_mod
from src.ai.providers import (
    AnthropicProvider,
    GoogleProvider,
    OllamaProvider,
    OpenAIProvider,
)

BASE = "https://api.example.com/v1"


def _no_guard(monkeypatch):
    monkeypatch.setattr(
        providers_mod, "assert_safe_runtime_target", lambda *a, **k: None
    )


def test_openai_generate_empty_raises(monkeypatch):
    import openai

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "choices": [
                    {"message": {"role": "assistant", "content": ""},
                     "finish_reason": "stop"}
                ]
            },
            request=request,
        )

    client = openai.OpenAI(
        api_key="test-key",
        base_url=BASE,
        http_client=httpx.Client(
            transport=httpx.MockTransport(handler), follow_redirects=False
        ),
        max_retries=0,
    )
    monkeypatch.setattr(OpenAIProvider, "_get_client", lambda self: client)
    _no_guard(monkeypatch)
    provider = OpenAIProvider(
        name="fake", model="fake-model", api_key="test-key",
        base_url=BASE, timeout=10,
    )
    with pytest.raises(ProviderEmptyResponseError):
        provider.generate("ping")


def test_anthropic_generate_empty_raises(monkeypatch):
    # 本环境 anthropic SDK 走 httpx2 传输，与 httpx.MockTransport 不兼容，
    # 故用假 client 直接喂 SDK 响应形状（content 为空列表）。
    import types as _t

    class _Messages:
        def create(self, **kwargs):
            return _t.SimpleNamespace(content=[], usage=None)

    client = _t.SimpleNamespace(messages=_Messages())
    monkeypatch.setattr(AnthropicProvider, "_get_client", lambda self: client)
    _no_guard(monkeypatch)
    provider = AnthropicProvider(
        name="fake", model="fake-model", api_key="test-key",
        base_url="https://api.example.com", timeout=10,
    )
    with pytest.raises(ProviderEmptyResponseError):
        provider.generate("ping")


def test_google_generate_empty_raises(monkeypatch):
    class _Response:
        text = ""
        usage_metadata = None

    class _Models:
        def generate_content(self, model, contents, config=None):
            return _Response()

    class _Client:
        def __init__(self, api_key=None, **kwargs):
            self.models = _Models()

    module = _types.ModuleType("google.genai")
    module.Client = _Client
    types_module = _types.ModuleType("google.genai.types")
    module.types = types_module
    package = _types.ModuleType("google")
    package.__path__ = []
    package.genai = module
    monkeypatch.setitem(sys.modules, "google", package)
    monkeypatch.setitem(sys.modules, "google.genai", module)
    monkeypatch.setitem(sys.modules, "google.genai.types", types_module)

    provider = GoogleProvider("google", "gemini-x", api_key="test-key")
    with pytest.raises(ProviderEmptyResponseError):
        provider.generate("ping")


def test_ollama_generate_empty_raises(monkeypatch):
    class _Resp:
        status_code = 200

        def json(self):
            return {"response": "", "done": True}

    monkeypatch.setattr(http_client, "http_request", lambda *a, **k: _Resp())
    _no_guard(monkeypatch)
    provider = OllamaProvider(
        name="fake", model="fake-model", base_url="http://127.0.0.1:11434"
    )
    with pytest.raises(ProviderEmptyResponseError):
        provider.generate("ping")


def test_ollama_generate_nonempty_still_returns(monkeypatch):
    class _Resp:
        status_code = 200

        def json(self):
            return {"response": "你好", "done": True}

    monkeypatch.setattr(http_client, "http_request", lambda *a, **k: _Resp())
    _no_guard(monkeypatch)
    provider = OllamaProvider(
        name="fake", model="fake-model", base_url="http://127.0.0.1:11434"
    )
    assert provider.generate("ping") == "你好"
