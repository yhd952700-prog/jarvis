"""OpenAIStubProvider - OpenAI-compatible provider adapter contract.

#345 -- honest failure instead of fake success
----------------------------------------------
This adapter has **no real OpenAI client**: it never opens a socket. It used to
(a) return fabricated ``chat`` / ``generate`` / ``embeddings`` payloads carrying
real model names (``gpt-4o-mini`` / ``text-embedding-3-small``) and (b) report
``health_check() == {"status": "healthy", "provider": "openai"}``
unconditionally. A caller could not tell "the model answered" from "a hard-coded
echo", and a monitor wired to the health probe could never see a fault.

Now:

* the payload methods **fail closed** -- they raise
  :class:`~src.providers.llm_base.ProviderNotConfiguredError` unless the operator
  explicitly opts into simulation with the repo-wide
  ``JARVIS_ALLOW_SIMULATED_EXECUTION`` contract (the same switch read by
  ``src/kernels/execution/__init__.py``, ``src/ai/providers.py`` and
  ``src/gateway/dashboard.py`` -- no second mechanism is invented here);
* when opted in, the returned payload is labelled ``simulated=True`` and no
  longer impersonates a real model name;
* ``health_check()`` never reports ``healthy`` while this adapter has no real
  backend, and returns a machine-readable ``reason`` plus an actionable
  ``action``.

For real OpenAI calls use :class:`src.ai.providers.OpenAIProvider`
(``AI_PROVIDER_TYPE=openai``).
"""

from __future__ import annotations


from src.providers.llm_base import (
    SIMULATION_OPT_IN_ENV as _SIMULATION_OPT_IN_ENV,
    SimulatedStubProvider,
    simulation_opted_in,
)

_simulation_opted_in = simulation_opted_in  # five13 身份契约再导出


class OpenAIStubProvider(SimulatedStubProvider):
    """OpenAI-compatible provider adapter contract (no real client)."""

    _provider_name = "openai"
    _stub_model = "openai-stub"
    _not_configured_detail = (
        "this adapter has no real OpenAI client and is not simulating. Use src.ai.providers.OpenAIProvider for real calls (AI_PROVIDER_TYPE=openai), or set "
    )
    _health_detail = "OpenAIStubProvider is a contract stub with no real OpenAI client; it cannot serve chat/generate/embeddings."
    _health_action = (
        "For real calls use src.ai.providers.OpenAIProvider "
        "(AI_PROVIDER_TYPE=openai); set "
        f"{_SIMULATION_OPT_IN_ENV}=1 only for demo/tests, where payloads "
        "are labelled simulated=True."
    )
