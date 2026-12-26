"""Provider-check guards (20261226): provider shapes judged via
``src.common.provider_value`` sole authority. Garbage never reads as
a real provider, a credential, a healthy circuit, or a negative cost.
"""
import asyncio

import pytest


def test_mode_and_capabilities_honest():
    from src.ai.providers import ProviderCapabilities, provider_mode_for
    from src.model_gateway.provider_adapter import (
        ProviderCapabilities as AdapterCaps,
    )

    assert provider_mode_for(["openai"]) == "mock"
    assert provider_mode_for(None) == "mock"
    assert provider_mode_for("mock") == "mock"
    assert provider_mode_for("openai") == "real"
    caps = ProviderCapabilities(supports_streaming="false",
                                max_context_tokens="abc")
    assert caps.supports_streaming is False
    assert caps.max_context_tokens == 4096
    acaps = AdapterCaps(supports_vision="false", rate_limit_rpm=-5)
    assert acaps.supports_vision is False
    assert acaps.rate_limit_rpm == 60


def test_base_provider_and_config_shapes():
    from src.ai.providers import BaseProvider, provider_from_config

    p = BaseProvider(["n"], ["m"], api_key=["sk-x"], timeout=float("nan"),
                     max_retries=True)
    assert isinstance(p.name, str) and isinstance(p.model, str)
    assert p.api_key == ""
    assert p.timeout == 120.0 and p.timeout_explicit is False
    assert p.max_retries == 3
    assert BaseProvider("n", "m", timeout=-5).timeout > 0
    assert BaseProvider("n", "m", timeout=2).timeout == 2.0
    cfg = provider_from_config({"provider": "mock", "name": ["x"],
                                "timeout": "abc", "base_url": ["u"]})
    assert isinstance(cfg.name, str) and cfg.timeout == 120.0
    assert cfg.base_url is None
    with pytest.raises(ValueError):
        provider_from_config(["x"])


def test_health_registry_and_failover_shapes():
    from src.ai.providers import (BaseProvider, FailoverProvider,
                                  ProviderHealthRegistry,
                                  register_circuit_listener, set_provider)

    h = ProviderHealthRegistry(failure_threshold="abc")
    assert h._threshold >= 1
    assert ProviderHealthRegistry(failure_threshold=-1)._threshold >= 1
    assert h.allow(["k"]) is True
    h.record_failure(["k"], ["r"], hints=["x"])  # no crash, no state
    h.record_failure("k", ["r"], hints={"retryable": "false"})
    snap = h.snapshot()
    assert snap and isinstance(snap[0]["last_reason"], str)
    assert snap[0]["last_hints"]["retryable"] is False
    with pytest.raises(TypeError):
        register_circuit_listener("nope")
    with pytest.raises(TypeError):
        set_provider("nope")
    with pytest.raises(ValueError):
        FailoverProvider("abc")
    with pytest.raises(ValueError):
        FailoverProvider([object()])
    chain = FailoverProvider([BaseProvider("n", "m")], labels="xy")
    assert chain.models == ["m"]


def test_registration_and_estimate_shapes():
    from src.model_gateway.provider_normalization import (
        Pricing, ProviderRegistration, ProviderRegistryCore, estimate_cost)

    reg = ProviderRegistration("openai", model=["m"],
                               base_url="javascript:alert(1)",
                               credential_ref=["x"], pricing="cheap")
    view = reg.public_dict()
    assert view["model"] is None and view["base_url"] is None
    assert view["has_credential"] is False and view["pricing"] is None
    with pytest.raises(ValueError):
        estimate_cost(Pricing(1, 1), input_tokens=-1000, output_tokens=0)
    with pytest.raises(ValueError):
        estimate_cost(Pricing(1, 1), input_tokens="1000", output_tokens=0)
    with pytest.raises(ValueError):
        estimate_cost(Pricing(1, 1), input_tokens=True, output_tokens=0)
    core = ProviderRegistryCore()
    a = ProviderRegistration("openai", space_id="space-a")
    core.register(a)
    b = ProviderRegistration("deepseek", space_id="space-b")
    assert core.restore_registration("openai", a, b, space_id="space-a") is False
    got = core.get("openai", space_id="space-a")
    assert got.provider_id == "openai" and got.space_id == "space-a"


def test_adapter_shapes():
    from src.model_gateway.provider_adapter import MockAdapter

    m = MockAdapter(model_name=["x"])
    assert isinstance(m.model_name, str)
    m.set_health("false")
    assert m.health() is False
    out = asyncio.run(m.completion("hello"))
    assert out["usage"]["prompt_tokens"] == 0
    out = asyncio.run(m.completion([{"role": "user", "content": ["x"]}]))
    assert isinstance(out["content"], str)
    assert m.validate_request({"messages": "hi"})[0] is False
    assert m.validate_request(["x"])[0] is False
    assert m.validate_request(
        {"messages": [{"role": "user", "content": "hi"}]})[0] is True
