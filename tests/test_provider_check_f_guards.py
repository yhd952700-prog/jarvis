"""provider-check-f guards: Anthropic/Google/Ollama/Moonshot/DeepSeek
request-shape residual.

Probe-proven (20261227): container/credential/javascript base_url
crashed or rode _anthropic_base_url, container system text repr-rode
cache blocks, kwargs model/max_tokens/prompt/messages containers and
bare-string messages rode verbatim to SDK/HTTP bodies, tampered
instance model/api_key rode (Authorization: Bearer ['sk-...']),
tools="false" sent empty tools + tool_choice, Google container
base_url crashed on .strip() before the guard.
"""
import sys
import types

import pytest

from src.ai import providers as P


class FakeResp:
    content = [{"type": "text", "text": "hi"}]
    usage = None
    text = "hi"
    usage_metadata = None


class FakeMessages:
    def __init__(self):
        self.calls = []

    def create(self, **kw):
        self.calls.append(kw)
        return FakeResp()


class FakeClient:
    def __init__(self):
        self.messages = FakeMessages()


@pytest.fixture
def no_guard(monkeypatch):
    monkeypatch.setattr(P, "assert_safe_runtime_target",
                        lambda *a, **k: None)


def test_anthropic_base_url_and_system_blocks_judged():
    assert P._anthropic_base_url(["sk-secret"]) == ""
    assert P._anthropic_base_url(
        "https://user:pass@evil.example/v1") == ""
    assert P._anthropic_base_url("javascript:alert(1)") == ""
    assert P._anthropic_base_url(
        "https://api.example.com?key=sk-secret") == ""
    assert P._anthropic_base_url(
        "https://api.anthropic.com/v1/") == "https://api.anthropic.com"
    assert P._anthropic_system_blocks(["sk-secret"], ["sk-secret"]) is None
    assert P._anthropic_system_blocks("hello world", ["hello"]) is None
    blocks = P._anthropic_system_blocks("hello world", "hello")
    assert blocks[0]["text"] == "hello"
    assert blocks[1]["text"] == " world"


def test_anthropic_generate_chat_garbage_never_rides(no_guard):
    provider = P.AnthropicProvider("a", "claude-x", "sk-test")
    client = FakeClient()
    provider._client = client
    assert provider.generate(["sk-prompt"], model=["sk-model"],
                             max_tokens="false") == "hi"
    sent = client.messages.calls[-1]
    assert sent["model"] == "claude-x"
    assert sent["max_tokens"] == 1000
    assert sent["messages"] == [{"role": "user", "content": ""}]
    assert provider.chat(
        [{"role": ["system"], "content": ["sk-secret"]},
         {"role": "system", "content": {"k": "sk2"}},
         {"role": "user", "content": {"k": "sk3"}},
         {"role": "user", "content": "real"}],
        model={"k": "sk"}, max_tokens=[999],
        static_system_prefix=["x"]) == "hi"
    sent = client.messages.calls[-1]
    assert sent["model"] == "claude-x"
    assert sent["max_tokens"] == 1000
    assert sent["messages"] == [{"role": "user", "content": "real"}]
    assert "system" not in sent
    # Bare-string messages are not a message list.
    assert provider.chat("abc") == "hi"
    assert client.messages.calls[-1]["messages"] == [
        {"role": "user", "content": ""}]
    # Tampered instance fields are re-judged at request time.
    provider.model = ["sk-tamper"]
    provider.api_key = ["sk-key"]
    assert provider.generate("hi", max_tokens=42) == "hi"
    sent = client.messages.calls[-1]
    assert sent["model"] == "default"
    assert sent["max_tokens"] == 42


def test_google_generate_garbage_never_rides(no_guard, monkeypatch):
    calls = {}

    class Models:
        def generate_content(self, **kw):
            calls["sent"] = kw
            return FakeResp()

    class Client:
        def __init__(self, **kw):
            calls["client"] = kw
            self.models = Models()

    genai = types.ModuleType("google.genai")
    genai.Client = Client
    genai_types = types.ModuleType("google.genai.types")
    genai_types.HttpOptions = lambda **kw: kw
    genai.types = genai_types
    google = types.ModuleType("google")
    google.genai = genai
    monkeypatch.setitem(sys.modules, "google", google)
    monkeypatch.setitem(sys.modules, "google.genai", genai)
    monkeypatch.setitem(sys.modules, "google.genai.types", genai_types)
    provider = P.GoogleProvider("g", "gemini-x", "sk-test")
    assert provider.generate(
        ["sk-prompt"], model=["sk-model"],
        base_url=["https://evil.example"]) == "hi"
    assert calls["sent"]["model"] == "gemini-x"
    assert calls["sent"]["contents"] == ""
    assert "http_options" not in calls["client"]
    provider.model = {"k": "sk"}
    provider.api_key = ["sk-key"]
    assert provider.generate(
        "hi", base_url="https://user:pass@evil.example") == "hi"
    assert calls["sent"]["model"] == "default"
    assert calls["client"]["api_key"] == ""
    assert "http_options" not in calls["client"]


class HttpResp:
    status_code = 200

    def json(self):
        return {"response": "hi", "message": {"content": "hi"},
                "choices": [{"message": {"content": "hi"}}],
                "usage": {}}

    def close(self):
        pass


@pytest.fixture
def http_calls(monkeypatch):
    import src.common.http_client as hc
    calls = []

    def fake(method, url, **kw):
        calls.append((method, url, kw))
        return HttpResp()

    monkeypatch.setattr(hc, "http_request", fake)
    monkeypatch.setattr(hc, "http_stream", fake)
    return calls


def test_ollama_garbage_never_rides(no_guard, http_calls, monkeypatch):
    monkeypatch.delenv("OLLAMA_BASE_URL", raising=False)
    provider = P.OllamaProvider("o", "llama-x", None)
    assert provider.generate(
        ["sk-prompt"], model=["sk-model"],
        base_url=["https://evil.example"]) == "hi"
    _, url, kw = http_calls[-1]
    assert url == "http://localhost:11434/api/generate"
    assert kw["json"]["model"] == "llama-x"
    assert kw["json"]["prompt"] == ""
    assert provider.chat(
        "bare-string", base_url="https://user:pass@evil.example") == "hi"
    _, url, kw = http_calls[-1]
    assert url == "http://localhost:11434/api/chat"
    assert kw["json"]["messages"] == []
    assert provider.chat(
        [{"role": ["user"], "content": "x"},
         {"role": "user", "content": {"k": "sk"}},
         {"role": "user", "content": "real", "api_key": "sk-extra"}],
        base_url="http://127.0.0.1:11434") == "hi"
    _, url, kw = http_calls[-1]
    assert url == "http://127.0.0.1:11434/api/chat"
    assert kw["json"]["messages"] == [{"role": "user", "content": "real"}]


def test_moonshot_deepseek_garbage_never_rides(no_guard, http_calls,
                                               monkeypatch):
    monkeypatch.delenv("MOONSHOT_BASE_URL", raising=False)
    provider = P.MoonshotProvider("m", "moon-x", "sk-test")
    assert provider.chat(
        [{"role": "user", "content": "hi"}], model=["sk-model"],
        base_url="https://user:pass@evil.example/v1",
        tools="false") == "hi"
    _, url, kw = http_calls[-1]
    assert url == "https://api.moonshot.ai/v1/chat/completions"
    assert kw["json"]["model"] == "moon-x"
    assert "tools" not in kw["json"]
    assert "tool_choice" not in kw["json"]
    provider.api_key = ["sk-tamper"]
    provider.model = ["sk-tamper"]
    assert provider.chat([{"role": "user", "content": "hi"}]) == "hi"
    _, _, kw = http_calls[-1]
    assert kw["headers"] == {}
    assert kw["json"]["model"] == "default"
    # Tampered class capabilities shape never crashes construction.
    monkeypatch.setattr(P.DeepSeekProvider, "_CAPABILITIES", ["sk"])
    deepseek = P.DeepSeekProvider("d", "deep-x", "sk-test")
    assert deepseek.get_capabilities()["model"] == "deep-x"


def test_base_chat_and_reasoning_grade_judged():
    class Echo(P.BaseProvider):
        def generate(self, prompt, **kwargs):
            return prompt or "empty"

    echo = Echo("e", "m", "sk-test")
    assert echo.chat("abc") == "empty"
    assert echo.chat(
        [{"role": ["user"], "content": ["sk-secret"]},
         {"role": "user", "content": "real"}]) == "user: real"
    echo.PROVIDER_KEY = ["anthropic"]
    assert echo._reasoning_wire({"route_grade": ["hard"]}) == {}
    assert echo._reasoning_wire({"route_grade": "hard"}) == {}


def test_legit_shapes_still_work(no_guard, http_calls):
    provider = P.AnthropicProvider(
        "a", "claude-x", "sk-test",
        base_url="https://api.anthropic.com/v1")
    client = FakeClient()
    provider._client = client
    assert provider.chat(
        [{"role": "system", "content": "hello world"},
         {"role": "user", "content": "hi"}],
        static_system_prefix="hello", max_tokens=2048) == "hi"
    sent = client.messages.calls[-1]
    assert sent["max_tokens"] == 2048
    assert sent["system"][0]["cache_control"] == {"type": "ephemeral"}
    ollama = P.OllamaProvider("o", "llama-x", None)
    assert ollama.generate("hi", model="llama-y") == "hi"
    assert http_calls[-1][2]["json"]["model"] == "llama-y"


def test_deepseek_env_key_never_crosses_providers(no_guard, http_calls,
                                                  monkeypatch):
    monkeypatch.delenv("DEEPSEEK_BASE_URL", raising=False)
    monkeypatch.setenv("MOONSHOT_API_KEY", "sk-moonshot-only")
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    provider = P.DeepSeekProvider("d", "deep-x", None)
    assert provider.chat([{"role": "user", "content": "hi"}]) == "hi"
    assert http_calls[-1][2]["headers"] == {}
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-deepseek")
    assert provider.chat([{"role": "user", "content": "hi"}]) == "hi"
    assert http_calls[-1][2]["headers"] == {
        "Authorization": "Bearer sk-deepseek"}
