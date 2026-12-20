"""SelfHostProvider - Self-hosted provider adapter contract.

#345 (follow-up) -- honest failure instead of fake success
---------------------------------------------------------
This adapter is the *twin* of :mod:`src.providers.openai`: it has **no real
self-hosted backend** and never opens a socket. It used to

* return fabricated ``chat`` / ``generate`` / ``embeddings`` payloads carrying
  real-looking model names (``self-hosted-model`` / ``self-hosted-embedding``),
  so a caller could not tell "the backend answered" from "a hard-coded echo";
* for ``chat`` it echoed the caller's own prompt back as the assistant's
  content -- an echo dressed up as an answer;
* report ``health_check() == {"status": "healthy", "provider": "self_host"}``
  unconditionally -- a probe that structurally cannot report a fault.

``c3643614`` fixed the ``openai`` twin (and ``src/providers/llm_base`` documents
``openai`` *and* ``self_host`` as the two contract stubs), but left this one
unfixed. Reachable via :func:`src.providers.registry.get_provider` and the
knowledge embedding pipeline, it silently poisoned downstream retrieval with
all-zero vectors while ``src/knowledge/embedding.py`` claimed it failed closed.

Now (identical contract to the ``openai`` adapter):

* the payload methods **fail closed** -- they raise
  :class:`~src.providers.llm_base.ProviderNotConfiguredError` unless the operator
  explicitly opts into simulation with the repo-wide
  ``JARVIS_ALLOW_SIMULATED_EXECUTION`` contract (the same switch read by
  ``src/kernels/execution``, ``src/ai/providers.py``, ``src/gateway/dashboard.py``
  and the ``openai`` stub -- no second mechanism is invented here);
* when opted in, the returned payload is labelled ``simulated=True`` and no
  longer impersonates a real model name;
* ``health_check()`` never reports ``healthy`` while this adapter has no real
  backend, and returns a machine-readable ``reason`` plus an actionable
  ``action``.

For real self-hosted calls, point ``AI_PROVIDER_TYPE`` at a concrete provider
(e.g. ``ollama``) -- see :class:`src.ai.providers.OllamaProvider`.
"""

from __future__ import annotations


from src.providers.llm_base import (
    SIMULATION_OPT_IN_ENV as _SIMULATION_OPT_IN_ENV,
    SimulatedStubProvider,
    simulation_opted_in as _simulation_opted_in,  # noqa: F401 - five13 身份契约再导出
)


class SelfHostProvider(SimulatedStubProvider):
    """Self-hosted provider adapter contract (no real backend)."""

    _provider_name = "self_host"
    _stub_model = "self-host-stub"
    _not_configured_detail = (
        "this adapter has no real self-hosted backend and is not simulating. Configure a concrete self-hosted provider (e.g. AI_PROVIDER_TYPE=ollama), or set "
    )
    _health_detail = (
        "SelfHostProvider is a contract stub with no real self-hosted "
        "backend; it cannot serve chat/generate/embeddings."
    )
    _health_action = (
        "Configure a concrete self-hosted provider "
        "(e.g. AI_PROVIDER_TYPE=ollama); set "
                f"{_SIMULATION_OPT_IN_ENV}=1 only for demo/tests, where payloads "
        "are labelled simulated=True."
    )
