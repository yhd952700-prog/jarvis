"""MockRiskAssessmentProvider - backward-compatible risk-assessment provider.

Simulation-check 20261226: payloads are labelled ``simulated=True``
and health never reads ``healthy`` (fabricated echo is not a real
model answering); request shapes judged by
``src.common.simulation_value`` fail-closed.
"""

from __future__ import annotations

from typing import Any

from src.common.simulation_value import (
    capability_ok, dimension_or_none, embeddings_bounded,
    last_content_or_none,
    max_tokens_ok, prompt_or_none, temperature_ok, texts_or_none)
from src.providers.llm_base import LLMProvider


class MockRiskAssessmentProvider(LLMProvider):
    """Backward-compatible risk-assessment provider that also implements the LLMProvider interface."""

    @property
    def name(self) -> str:
        return "mock"

    @property
    def type(self) -> str:
        return "mock"

    def chat(
        self,
        messages: list[dict[str, str]],
        temperature: float = 1.0,
        max_tokens: int | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Mock chat completion returning the last message content."""
        content = last_content_or_none(messages)
        if content is None or not temperature_ok(temperature) \
                or not max_tokens_ok(max_tokens):
            raise ValueError("simulated chat request shape invalid")
        return {
            "choices": [{"message": {"role": "assistant", "content": content}}],
            "model": "mock-model",
            "provider": "mock",
            "simulated": True,
            "usage": {"prompt_tokens": 0, "completion_tokens": len(content.split()), "total_tokens": len(content.split())},
        }

    def generate(self, prompt: str, **kwargs: Any) -> dict[str, Any]:
        """Mock generation returning the prompt itself."""
        if prompt_or_none(prompt) is None:
            raise ValueError("simulated generate prompt shape invalid")
        return {
            "choices": [{"message": {"role": "assistant", "content": prompt}}],
            "model": "mock-model",
            "provider": "mock",
            "simulated": True,
            "usage": {"prompt_tokens": len(prompt.split()), "completion_tokens": 0, "total_tokens": len(prompt.split())},
        }

    def embeddings(self, texts: list[str], **kwargs: Any) -> dict[str, Any]:
        """Mock embeddings returning zero vectors, one per text."""
        clean = texts_or_none(texts)
        dim = dimension_or_none(kwargs.get("dimension", 1536))
        if clean is None or dim is None \
                or not embeddings_bounded(len(clean), dim):
            raise ValueError("simulated embeddings request shape invalid")
        return {
            "data": [{"embedding": [0.0] * dim, "index": i,
                      "object": "embedding"} for i in range(len(clean))],
            "model": "mock-model",
            "provider": "mock",
            "simulated": True,
            "usage": {"prompt_tokens": 0, "total_tokens": 0},
        }

    def supports(self, capability: str) -> bool:
        """Only the simulated operations this mock actually performs."""
        return capability_ok(capability)

    def health_check(self) -> dict[str, Any]:
        return {"status": "simulated", "provider": "mock",
                "simulated": True, "reason": "not_configured"}
