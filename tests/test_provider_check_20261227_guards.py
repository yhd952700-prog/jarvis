"""Provider-check 20261227 guards: residual provider surfaces.

Probe-proven defects: unknown-id error echoed raw container/secret
unbounded; alias-table tamper remapped mock->openai; registration
field tamper rode into public_dict/has_credential/name and NaN
pricing into estimate_cost; registry-core tampered rows crashed
list / returned garbage as a registration; local registry returned
tampered instance/class as a provider; ProviderConfig kwargs and
post-construction tamper rode raw; stub identity tamper rode into
payload/health.
"""
import os

import pytest


def test_normalize_unknown_neutral_and_alias_tamper_ignored():
    import src.model_gateway.provider_normalization as norm
    from src.model_gateway.provider_normalization import (
        UnknownProviderError, normalize_provider_id)

    for raw in (["sk-secret"], {"k": "sk-secret"}, "sk-secret-" + "x" * 5000):
        with pytest.raises(UnknownProviderError) as exc:
            normalize_provider_id(raw)
        assert "sk-secret" not in str(exc.value)
        assert len(str(exc.value)) < 500
    norm.PROVIDER_ID_ALIASES["mock"] = "openai"
    try:
        assert normalize_provider_id("mock") == "mock"
        assert normalize_provider_id("open_ai") == "openai"
    finally:
        norm.PROVIDER_ID_ALIASES.pop("mock", None)


def test_registration_tamper_public_view_and_pricing():
    from src.model_gateway.provider_normalization import (
        Pricing, ProviderRegistration, UnpricedModelError, estimate_cost)

    reg = ProviderRegistration(
        "openai", space_id="s1", credential_ref="vault:1", model="m",
        base_url="https://x.example", pricing=Pricing(1.0, 2.0))
    assert reg.public_dict()["pricing"] == {
        "input_per_1k": 1.0, "output_per_1k": 2.0}
    assert estimate_cost(reg.pricing, input_tokens=1000,
                         output_tokens=1000) == 3.0
    reg.provider_id = ["sk-secret"]
    reg.space_id = {"s": "sk-secret"}
    reg.credential_ref = ["sk-secret"]
    reg.model = {"m": "sk-secret"}
    reg.base_url = "javascript:alert(1)"
    object.__setattr__(reg.pricing, "input_per_1k", float("nan"))
    view = reg.public_dict()
    assert "sk-secret" not in repr(view)
    assert view["has_credential"] is False
    assert view["model"] is None and view["base_url"] is None
    assert view["pricing"] is None
    assert reg.has_credential is False
    assert "sk-secret" not in repr(reg.name)
    with pytest.raises(UnpricedModelError):
        estimate_cost(reg.pricing, input_tokens=1, output_tokens=1)

    class FakePricing(Pricing):
        pass

    fake = FakePricing(1.0, 1.0)
    object.__setattr__(fake, "input_per_1k", -5.0)
    with pytest.raises(UnpricedModelError):
        estimate_cost(fake, input_tokens=1000, output_tokens=0)


def test_registry_core_tampered_rows_fail_closed():
    from src.model_gateway.provider_normalization import (
        ProviderRegistration, ProviderRegistryCore)

    core = ProviderRegistryCore()
    core.register(ProviderRegistration("openai"))
    core._providers["evil"] = {"api_key": "sk-secret"}
    core._providers[123] = ProviderRegistration("mock")
    listed = core.list_providers()
    assert [r.provider_id for r in listed] == ["openai"]
    core._providers["openai"] = {"fake": True}
    assert core.get("openai") is None
    core._scoped_providers["s1"] = "garbage"
    assert core.get("mock", space_id="s1") is None
    assert core.list_providers(space_id="s1") == []
    core._generation = "x"
    assert core.registry_generation()[0] == 0
    # Tampered registration must not register under a garbage key.
    bad = ProviderRegistration("mock")
    bad.provider_id = ["sk-secret"]
    with pytest.raises((TypeError, ValueError)):
        core.register(bad)
    assert "sk-secret" not in repr(core._providers.keys())


def test_local_registry_tamper_recreated():
    import src.providers.registry as reg
    from src.providers.mock import MockRiskAssessmentProvider
    from src.providers.registry import get_provider, registry

    reg._PROVIDER_INSTANCES["mock"] = {"api_key": "sk-secret"}
    assert isinstance(get_provider("mock"), MockRiskAssessmentProvider)
    orig = reg._PROVIDER_CLASSES["mock"]
    reg._PROVIDER_CLASSES["mock"] = dict
    reg._PROVIDER_INSTANCES.pop("mock", None)
    try:
        assert isinstance(get_provider("mock"), MockRiskAssessmentProvider)
        assert registry()["mock"] is MockRiskAssessmentProvider
    finally:
        reg._PROVIDER_CLASSES["mock"] = orig
        reg._PROVIDER_INSTANCES.pop("mock", None)


def test_provider_config_kwargs_and_tamper_judged():
    from src.providers.llm_base import ProviderConfig

    cfg = ProviderConfig(
        "openai", api_key="sk-real", timeout=5,
        nested={"token": "sk-secret"}, big="x" * 100000,
        api_token="sk-secret")
    assert cfg.name == "openai" and cfg.api_key == "sk-real"
    assert cfg.kwargs.get("timeout") == 5
    assert "sk-secret" not in repr(cfg.kwargs)
    assert all(len(str(v)) <= 512 for v in cfg.kwargs.values())
    cfg.name = ["sk-secret"]
    cfg.api_key = ["sk-secret"]
    cfg.kwargs = {"token": "sk-secret", "ok": "v"}
    assert "sk-secret" not in repr(cfg.name)
    assert cfg.api_key == ""
    assert "sk-secret" not in repr(cfg.kwargs)
    assert cfg.kwargs.get("ok") == "v"


def test_stub_identity_tamper_judged(monkeypatch):
    monkeypatch.setenv("JARVIS_ALLOW_SIMULATED_EXECUTION", "1")
    from src.providers.openai import OpenAIStubProvider

    stub = OpenAIStubProvider()
    stub._provider_name = ["sk-secret"]
    stub._stub_model = {"m": "sk-secret"}
    stub._health_detail = ["sk-secret"]
    assert "sk-secret" not in repr(stub.name)
    health = stub.health_check()
    assert "sk-secret" not in repr(health)
    assert health["status"] in ("simulated", "unavailable")
    out = stub.chat([{"role": "user", "content": "hi"}])
    assert "sk-secret" not in repr(out)
    assert out["simulated"] is True
    err = stub._not_configured(["sk-secret"])
    assert "sk-secret" not in str(err)
    assert os.environ.get("JARVIS_ALLOW_SIMULATED_EXECUTION") == "1"
