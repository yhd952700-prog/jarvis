"""`LLMProvider` base interface for `chat()`, `generate()`, and `embeddings()`.

All concrete provider implementations must adhere to this interface
to ensure compatibility with the provider registry and switching logic.
"""


from __future__ import annotations

import os
from abc import ABC, abstractmethod
from typing import Any, Optional, Sequence

from error_types import ProviderError


#: Repo-wide opt-in for simulated execution. Read live (never cached) so a
#: test or demo can flip it for a single call. Deliberately NOT imported
#: from the kernel: a provider adapter must not depend on an upper layer.
SIMULATION_OPT_IN_ENV = "JARVIS_ALLOW_SIMULATED_EXECUTION"


def simulation_opted_in() -> bool:
    """Whether the operator explicitly opted into simulated results."""
    from src.common.env_parse import truthy_in
    from src.common.policy_value import TRUTHY_WORDS

    return truthy_in(os.environ.get(SIMULATION_OPT_IN_ENV) or "",
                     TRUTHY_WORDS)


class ProviderNotConfiguredError(ProviderError):
    """Raised by a provider adapter that has no real backend configured.

    Why this exists
    ---------------
    Several adapters under ``src/providers/`` are deterministic contract stubs
    (``openai``, ``self_host``): they have no client, yet they used to return
    fabricated payloads carrying real model names and to report
    ``health_check() == {"status": "healthy"}`` unconditionally. A caller could
    not tell "the model answered" from "a hard-coded echo", and a monitor wired
    to the health probe stayed green forever.

    A component that cannot perform an operation must fail closed, not fake
    success. Adapters raise this instead of fabricating, and reserve fabrication
    for the explicit repo-wide simulation opt-in
    (``JARVIS_ALLOW_SIMULATED_EXECUTION``), where payloads are labelled
    ``simulated=True``.
    """

    def __init__(
        self,
        message: str,
        provider: str = "unknown",
        error_code: str = "NOT_CONFIGURED",
        severity: str = "high",
    ) -> None:
        # Provider-check C: container message/provider used to ride
        # as repr ("[['p']] ['msg']") into logs/user errors.
        from src.common import provider_value as _pv

        if not isinstance(message, str) or not message.strip():
            message = "provider not configured"
        super().__init__(
            message,
            _pv.name_or_default(provider, "unknown"),
            _pv.reason_or_unknown(error_code)
            if _pv.reason_or_unknown(error_code) != "unknown"
            else "NOT_CONFIGURED",
            _pv.reason_or_unknown(severity)
            if _pv.reason_or_unknown(severity) != "unknown" else "high",
        )


class ProviderConfig:
    """Minimal config wrapper used by the provider registry.

    Judged on construction *and* on every read/write (provider-check
    20261227): post-construction tamper cannot put a container repr
    back into name/api_key, and kwargs keep only bounded plain
    scalars with secret-keyed entries dropped.
    """

    def __init__(self, name: str, api_key: str = "", **kwargs: Any) -> None:
        self._name = name
        self._api_key = api_key
        self._kwargs = kwargs

    @property
    def name(self) -> str:
        from src.common import provider_value as _pv

        return _pv.name_or_default(self._name)

    @name.setter
    def name(self, value: Any) -> None:
        self._name = value

    @property
    def api_key(self) -> str:
        from src.common import provider_value as _pv

        return _pv.api_key_or_empty(self._api_key)

    @api_key.setter
    def api_key(self, value: Any) -> None:
        self._api_key = value

    @property
    def kwargs(self) -> dict:
        from src.common import provider_value as _pv

        return _pv.judged_kwargs(self._kwargs)

    @kwargs.setter
    def kwargs(self, value: Any) -> None:
        self._kwargs = value


class LLMProvider(ABC):
    """Base interface for all LLM providers."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Return the provider name identifier."""

    @property
    @abstractmethod
    def type(self) -> str:
        """Return the provider type string."""

    @abstractmethod
    def chat(
        self,
        messages: Sequence[dict[str, str]],
        temperature: float = 1.0,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Generate a chat completion."""

    @abstractmethod
    def generate(self, prompt: str, **kwargs: Any) -> dict[str, Any]:
        """Generate a completion for a single prompt."""

    @abstractmethod
    def embeddings(
        self,
        texts: Sequence[str],
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Generate embeddings for a sequence of texts."""

    @abstractmethod
    def supports(self, capability: str) -> bool:
        """Check if the provider supports a given capability."""

    @abstractmethod
    def health_check(self) -> dict[str, Any]:
        """Return a health check status dictionary."""


class SimulatedStubProvider(LLMProvider):
    """无真实后端的契约 stub 唯一权威（backend-five15）。

    openai / self_host 两适配器此前逐字复制同一判定：未 opt-in
    模拟时 payload 方法 fail-closed、opt-in 时回带 simulated=True
    标签的回声/零向量、health 永不报 healthy。子类只声明身份与
    文案（provider 名、stub 模型名、detail/action、未配置文案）。
    """

    _provider_name = ""
    _stub_model = ""
    _not_configured_detail = ""
    _health_detail = ""
    _health_action = ""

    @property
    def name(self) -> str:
        from src.common import provider_value as _pv

        return _pv.name_or_default(self._provider_name, "unknown")

    @property
    def type(self) -> str:
        return self.name

    @property
    def _model(self) -> str:
        from src.common import provider_value as _pv

        return _pv.model_or_default(self._stub_model, "stub")

    def _not_configured(self, operation: str) -> ProviderNotConfiguredError:
        """Build the fail-closed error, with an actionable next step."""
        from src.common import provider_value as _pv

        return ProviderNotConfiguredError(
            f"cannot perform {_pv.reason_or_unknown(operation)}: "
            f"{_pv.text_or_default(self._not_configured_detail)}"
            f"{SIMULATION_OPT_IN_ENV}=1 to opt into labelled simulation.",
            provider=self.name,
        )

    def chat(
        self,
        messages: Sequence[dict[str, str]],
        temperature: float = 1.0,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Chat completion -- labelled simulated echo, or fail closed."""
        if not simulation_opted_in():
            raise self._not_configured("chat")
        from src.common.simulation_value import (
            last_content_or_none, max_tokens_ok, temperature_ok)
        content = last_content_or_none(messages)
        if content is None or not temperature_ok(temperature) \
                or not max_tokens_ok(max_tokens):
            raise ValueError("simulated chat request shape invalid")
        return {
            "choices": [{"message": {"role": "assistant", "content": content}}],
            "model": self._model,
            "provider": self.name,
            "simulated": True,
            "usage": {
                "prompt_tokens": 0,
                "completion_tokens": len(content.split()),
                "total_tokens": len(content.split()),
            },
        }

    def generate(self, prompt: str, **kwargs: Any) -> dict[str, Any]:
        """Single-prompt generation -- labelled simulated echo, or fail closed."""
        if not simulation_opted_in():
            raise self._not_configured("generate")
        from src.common.simulation_value import prompt_or_none
        if prompt_or_none(prompt) is None:
            raise ValueError("simulated generate prompt shape invalid")
        return {
            "choices": [{"message": {"role": "assistant", "content": prompt}}],
            "model": self._model,
            "provider": self.name,
            "simulated": True,
            "usage": {
                "prompt_tokens": len(prompt.split()),
                "completion_tokens": 0,
                "total_tokens": len(prompt.split()),
            },
        }

    def embeddings(
        self, texts: Sequence[str], **kwargs: Any
    ) -> dict[str, Any]:
        """Embeddings -- labelled simulated zero vectors, or fail closed."""
        if not simulation_opted_in():
            raise self._not_configured("embeddings")
        from src.common.simulation_value import (
            dimension_or_none, embeddings_bounded,
            texts_or_none)
        clean_texts = texts_or_none(texts)
        dim = dimension_or_none(kwargs.get("dimension", 1536))
        if clean_texts is None or dim is None \
                or not embeddings_bounded(len(clean_texts), dim):
            raise ValueError("simulated embeddings request shape invalid")
        return {
            "data": [{"embedding": [0.0] * dim, "index": i,
                      "object": "embedding"}
                     for i in range(len(clean_texts))],
            "model": self._model,
            "provider": self.name,
            "simulated": True,
            "usage": {"prompt_tokens": 0, "total_tokens": 0},
        }

    def supports(self, capability: str) -> bool:
        """Check capability support."""
        from src.common.simulation_value import capability_ok
        return capability_ok(capability)

    def health_check(self) -> dict[str, Any]:
        """Report that this adapter cannot serve real requests."""
        simulated = simulation_opted_in()
        from src.common import provider_value as _pv

        return {
            "status": "simulated" if simulated else "unavailable",
            "provider": self.name,
            "reason": "not_configured",
            "simulated": simulated,
            "detail": _pv.text_or_default(self._health_detail),
            "action": _pv.text_or_default(self._health_action),
        }
