"""Dead concrete adapters removed from src.model_gateway.provider_adapter.

AnthropicAdapter used the removed anthropic completions API (and never
implemented streaming_completion, so it could not even be instantiated);
OpenAIAdapter awaited a synchronous client. Both had zero callers and
were deleted 2026-12-18. The live Anthropic path is
src.ai.providers.AnthropicProvider (messages.create), registered in
ProviderFactory — these tests pin that it stays wired.
"""
from __future__ import annotations

import asyncio

from src.model_gateway import provider_adapter


def test_dead_concrete_adapters_are_gone():
    assert not hasattr(provider_adapter, "AnthropicAdapter")
    assert not hasattr(provider_adapter, "OpenAIAdapter")


def test_mock_adapter_contract_still_works():
    adapter = provider_adapter.MockAdapter()
    result = asyncio.run(
        adapter.completion([{"role": "user", "content": "hello"}])
    )
    from src.common.mock_value import MOCK_NOT_CONFIGURED_CONTENT

    # Mock never echoes the prompt as a fake answer: it returns
    # the labelled not-configured notice (mock_value authority).
    assert result["content"] == MOCK_NOT_CONFIGURED_CONTENT
    assert result["simulated"] is True
    assert result["model"] == "mock-model"
    assert adapter.validate_request(
        {"messages": [{"role": "user", "content": "hello"}]}) == (True, "")
    assert adapter.validate_request({})[0] is False
    assert adapter.capabilities().supports_streaming is True
    assert adapter.health() is True


def test_live_anthropic_path_still_registered():
    from src.ai.providers import AnthropicProvider, ProviderFactory, ProviderType

    assert ProviderFactory._providers[ProviderType.ANTHROPIC] is AnthropicProvider
