"""Provider Adapter for Model Gateway

Wraps various AI model providers with standardized interface.

Spec items 181-182: Provider Adapter supports:
- Provider type enumeration
- Capability metadata
- Standardized request/response
- Streaming support
- Structured output
- Tool calling

Note: the former OpenAIAdapter/AnthropicAdapter concrete classes were
removed (2026-12-18) — zero callers, and both were broken against the
pinned SDKs (AnthropicAdapter used the removed completions API and did
not implement streaming_completion; OpenAIAdapter awaited a synchronous
client). The live provider implementations are in src/ai/providers.py
(e.g. AnthropicProvider via messages.create, registered in
ProviderFactory); this module keeps the abstract contract, capability
metadata, and MockAdapter.
"""

from __future__ import annotations

import abc
import time

from src.common import provider_value as _pv

from .provider_normalization import normalize_provider_id
from typing import (
    Any,
    Optional,
    Dict,
    List,
    Tuple,
)


class ProviderType:
    """Canonical provider ids (single authority: provider_normalization)."""

    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    OLLAMA = "ollama"
    MOONSHOT = "moonshot"
    DEEPSEEK = "deepseek"
    MOCK = "mock"
    SELF_HOST = "self_host"
    OPENROUTER = "openrouter"
    OPENAI_COMPATIBLE = "openai_compatible"
    CUSTOM_ENDPOINT = "custom_endpoint"


class ProviderCapabilities:
    """Standardized capability metadata for providers."""

    def __init__(
        self,
        *,
        supports_streaming: bool = False,
        supports_structured_output: bool = False,
        supports_function_calling: bool = False,
        supports_vision: bool = False,
        supports_embeddings: bool = False,
        max_context_tokens: int = 4096,
        max_output_tokens: int = 1024,
        rate_limit_rpm: int = 60,
        rate_limit_tpm: int = 10000,
        **kwargs: Any,
    ):
        self.supports_streaming = _pv.capability_flag(supports_streaming)
        self.supports_structured_output = _pv.capability_flag(supports_structured_output)
        self.supports_function_calling = _pv.capability_flag(supports_function_calling)
        self.supports_vision = _pv.capability_flag(supports_vision)
        self.supports_embeddings = _pv.capability_flag(supports_embeddings)
        self.max_context_tokens = _pv.capability_count(max_context_tokens, 4096, 1, 100_000_000)
        self.max_output_tokens = _pv.capability_count(max_output_tokens, 1024, 1, 10_000_000)
        self.rate_limit_rpm = _pv.capability_count(rate_limit_rpm, 60, 1, 1_000_000)
        self.rate_limit_tpm = _pv.capability_count(rate_limit_tpm, 10000, 1, 100_000_000)


class ProviderAdapter(abc.ABC):
    """Abstract base class for all model provider adapters.

    Every concrete provider adapter must implement:
    - completion(): Generate a completion
    - streaming_completion(): Generate a streaming completion
    - capabilities(): Return provider capabilities
    - validate_request(): Validate a request before sending
    """

    def __init__(
        self,
        provider_type: ProviderType,
        model_name: str,
        capabilities: Optional[ProviderCapabilities] = None,
        **kwargs: Any,
    ):
        # Canonicalize through the normalization core; unknown ids fail
        # closed instead of flowing downstream as free-form strings.
        self.provider_type = normalize_provider_id(provider_type)
        self.model_name = _pv.model_or_default(model_name, "unknown-model")
        # Not ``self.capabilities``: that would shadow the abstract
        # capabilities() method on every concrete adapter.
        self._capabilities = (
            capabilities if isinstance(capabilities, ProviderCapabilities)
            else ProviderCapabilities())
        self._health: bool = True
        self._last_request_time: Optional[float] = None
        self._daily_request_count: int = 0
        self._monthly_request_count: int = 0

    @abc.abstractmethod
    async def completion(
        self,
        messages: List[Dict[str, Any]],
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """Generate a completion.

        Returns dict with at least:
        - content: str
        - model: str
        - usage: Dict[str, int] (prompt_tokens, completion_tokens, total_tokens)
        - finished_reason: Optional[str]
        """
        ...

    @abc.abstractmethod
    async def streaming_completion(
        self,
        messages: List[Dict[str, Any]],
        **kwargs: Any,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Generate a streaming completion.

        Yields dict with at least:
        - content: str (accumulated or per-chunk)
        - model: str
        - done: bool
        """
        ...

    @abc.abstractmethod
    def capabilities(self) -> ProviderCapabilities:
        """Return provider capabilities."""
        ...

    @abc.abstractmethod
    def validate_request(self, request: Dict[str, Any]) -> Tuple[bool, str]:
        """Validate a request before sending.

        Returns (is_valid, error_message).
        """
        ...

    def health(self) -> bool:
        """Return provider health status."""
        return self._health

    def set_health(self, healthy: bool) -> None:
        """Set provider health status."""
        self._health = healthy is True

    def record_request(self) -> None:
        """Record a request for rate limiting."""
        self._last_request_time = time.time()
        self._daily_request_count += 1
        self._monthly_request_count += 1


class MockAdapter(ProviderAdapter):
    """Mock provider adapter for development and testing."""

    def __init__(
        self,
        model_name: str = "mock-model",
        **kwargs: Any,
    ):
        super().__init__(ProviderType.MOCK, model_name, **kwargs)

    async def completion(
        self,
        messages: List[Dict[str, Any]],
        **kwargs: Any,
    ) -> Dict[str, Any]:
        # Return a deterministic mock response. Bare-string messages
        # are not a message list (never split per character); only
        # dict rows with string content count.
        rows = [m for m in messages if isinstance(m, dict)] \
            if isinstance(messages, (list, tuple)) else []
        last_user_msg = ""
        for msg in reversed(rows):
            if msg.get("role") == "user" and isinstance(msg.get("content"), str):
                last_user_msg = msg["content"]
                break

        mock_content = f"Mock response to: {last_user_msg[:50]}{'...' if len(last_user_msg) > 50 else ''}"
        prompt_tokens = sum(
            len(m["content"].split()) for m in rows
            if isinstance(m.get("content"), str))

        return {
            "content": mock_content,
            "model": self.model_name,
            "usage": {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": len(mock_content.split()),
                "total_tokens": prompt_tokens + len(mock_content.split()),
            },
            "finished_reason": "stop",
        }

    async def streaming_completion(
        self,
        messages: List[Dict[str, Any]],
        **kwargs: Any,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        yield {
            "content": "Mock response start",
            "model": self.model_name,
            "done": False,
        }
        yield {
            "content": "Mock response content",
            "model": self.model_name,
            "done": False,
        }
        yield {
            "content": "",
            "model": self.model_name,
            "done": True,
        }

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            supports_streaming=True,
            supports_structured_output=False,
            supports_function_calling=False,
        )

    def validate_request(self, request: Dict[str, Any]) -> Tuple[bool, str]:
        if not isinstance(request, dict):
            return False, "messages is required"
        messages = request.get("messages")
        if not isinstance(messages, (list, tuple)) or not messages:
            return False, "messages is required"
        return True, ""


# Async generator typing for Python < 3.9
if hasattr(__builtins__, "AsyncGenerator"):
    AsyncGenerator = __builtins__["AsyncGenerator"]
else:
    from typing import AsyncGenerator  # type: ignore
