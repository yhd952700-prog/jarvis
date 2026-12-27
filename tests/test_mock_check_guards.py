"""Mock-check guards: mock surfaces never echo/leak/fabricate unlabelled."""
import asyncio

import pytest

from src.ai.providers import MODEL_NOT_CONFIGURED_MESSAGE, MockProvider
from src.model_gateway.provider_adapter import MockAdapter


def test_notice_garbage_never_returned():
    for notice in ({"token": "secret"}, ["x"], 123, "   ", b"x"):
        out = MockProvider("m", "mock-model", notice=notice).generate("hi")
        assert out == MODEL_NOT_CONFIGURED_MESSAGE
    assert MockProvider("m", "x", notice="custom guide").generate("hi") == "custom guide"


def test_adapter_no_echo_labelled_simulated():
    a = MockAdapter()
    out = asyncio.run(a.completion(
        [{"role": "user", "content": "hello secret prompt"}]))
    assert "secret" not in out["content"]
    assert out["simulated"] is True
    assert out["usage"]["total_tokens"] == (
        out["usage"]["prompt_tokens"] + out["usage"]["completion_tokens"])


def test_adapter_garbage_messages_refused():
    a = MockAdapter()
    for bad in ("bare", [], [123], [{"role": "user", "content": 123}],
                [{"content": "x"}], None):
        ok, _ = a.validate_request({"messages": bad})
        assert ok is False
        with pytest.raises(ValueError):
            asyncio.run(a.completion(bad))
    ok, _ = a.validate_request(
        {"messages": [{"role": "user", "content": "hi"}]})
    assert ok is True


def test_adapter_streaming_garbage_refused_labelled():
    a = MockAdapter()

    async def collect(msgs):
        return [x async for x in a.streaming_completion(msgs)]

    with pytest.raises(ValueError):
        asyncio.run(collect("garbage"))
    chunks = asyncio.run(collect([{"role": "user", "content": "hi"}]))
    assert chunks and all(c["simulated"] is True for c in chunks)
    assert "hi" not in "".join(c["content"] for c in chunks)


def test_is_mock_false_string_not_mock(tmp_path):
    from src.model_hub.service import ModelHubService
    from src.model_hub.store import ModelHubStore

    store = ModelHubStore(str(tmp_path / "hub.db"))
    svc = ModelHubService(store)
    p = svc.create_provider("Real", "openai", is_mock="false")
    assert p["is_mock"] is False
    # legacy garbage text in INTEGER column reads not-mock
    store._execute("UPDATE providers SET is_mock='false'")
    assert store.get_provider(p["provider_id"])["is_mock"] is False
    store._execute("UPDATE providers SET is_mock=1")
    assert store.get_provider(p["provider_id"])["is_mock"] is True
