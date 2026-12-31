"""provider-check-e guards: factory/integrator/status/resolve residual.

Probe-proven (20261227): unknown-type errors echoed container/secret
raw, tampered factory registry read fake "real" and created garbage,
integrators accepted garbage provider/framework (unhashable crash,
secret echo), status echoed secret config type and crashed on mixed
registry keys, resolve boundary passed 'false'/bare-string/container
through, _registry_config import failure masked by UnboundLocalError,
OpenAI subclass crashed on container model and rode credential
base_url (kwarg + env) past the judged BaseProvider value.
"""
import sys

import pytest

from src.ai import providers as P


@pytest.fixture
def registry():
    snapshot = dict(P.ProviderFactory._providers)
    integrators = dict(P.ProviderFactory._integrators)
    try:
        yield P.ProviderFactory
    finally:
        P.ProviderFactory._providers.clear()
        P.ProviderFactory._providers.update(snapshot)
        P.ProviderFactory._integrators.clear()
        P.ProviderFactory._integrators.update(integrators)


class EvilStr(str):
    def __eq__(self, other):
        raise RuntimeError("sk-secret-evil")
    __hash__ = str.__hash__


def test_factory_unknown_garbage_never_echoes_and_tamper_not_real(registry):
    for bad in ({"api_key": "sk-secret"}, ["openai"], "x" * 5000,
                "bad\nname", EvilStr("openai")):
        with pytest.raises(ValueError) as info:
            registry.create_provider(bad, name="t", model="m")
        assert "sk-secret" not in str(info.value)
    # Tampered registry: non-provider class is not real, not creatable.
    registry._providers["eviltype"] = dict
    registry._providers[123] = P.MockProvider
    assert P.provider_mode_for("eviltype") == "mock"
    assert P.provider_mode_for(EvilStr("openai")) == "mock"
    with pytest.raises(ValueError):
        registry.create_provider("eviltype", name="t", model="m")
    assert 123 not in registry.get_supported_providers()
    assert "eviltype" not in registry.get_supported_providers()
    # Unknown option: neutral, kwarg name never echoed.
    with pytest.raises((TypeError, ValueError)) as info:
        registry.create_provider("mock", name="t", model="m",
                                 **{"sk-secret-kw": 1})
    assert "sk-secret" not in str(info.value)


def test_register_provider_name_judged(registry):
    for bad in ("x" * 5000, "bad\nname", "has space", EvilStr("evilx"),
                {"k": 1}, ""):
        with pytest.raises((TypeError, ValueError)) as info:
            registry.register_provider(bad, P.MockProvider)
        assert "sk-secret" not in str(info.value)
    with pytest.raises(TypeError) as info:
        registry.register_provider("ok-name", {"api_key": "sk-secret"})
    assert "sk-secret" not in str(info.value)
    registry.register_provider("ok-name", P.MockProvider)
    assert "ok-name" in registry.get_supported_providers()


def test_integrator_garbage_rejected_neutral(registry):
    good = P.MockProvider("a", "m")
    for bad_framework in (["autogen"], {"k": "sk-secret"}, "sk-secret-xyz",
                          EvilStr("autogen")):
        with pytest.raises(ValueError) as info:
            registry.create_integrator(bad_framework, good)
        assert "sk-secret" not in str(info.value)
    for bad_provider in ({"api_key": "sk-secret"}, None, "openai"):
        with pytest.raises(TypeError):
            registry.create_integrator("autogen", bad_provider)
        with pytest.raises(TypeError):
            P.AutoGenIntegrator(bad_provider)
        with pytest.raises(TypeError):
            P.AG2Integrator(bad_provider)
    registry._integrators["evilfw"] = dict
    with pytest.raises(ValueError):
        registry.create_integrator("evilfw", good)
    assert "evilfw" not in registry.get_supported_frameworks()
    assert registry.create_integrator("autogen", good).create_agent(
        "n", "s")["provider"] == "a"


def test_status_secret_type_and_mixed_keys(registry, monkeypatch):
    monkeypatch.setattr(
        P, "_registry_config",
        lambda *a, **k: {"provider": "sk-secret-" + "x" * 5000})
    status = P.ai_provider_status()
    assert status["mode"] == "invalid"
    assert "sk-secret" not in repr(status)
    registry._providers[123] = P.MockProvider
    monkeypatch.setattr(P, "_registry_config",
                        lambda *a, **k: {"provider": "mock"})
    assert P.ai_provider_status()["mode"] == "mock"


def test_resolve_boundary_judged(monkeypatch):
    captured = {}

    def fake_config(model_id=None, **kw):
        captured.update(model_id=model_id, **kw)
        return {"provider": "mock", "name": "a", "model": "m"}

    monkeypatch.setattr(P, "_registry_config", fake_config)
    provider = P.resolve_provider(visible_to="alice",
                                  allow_unowned="false",
                                  allow_owners="bob")
    assert isinstance(provider, P.MockProvider)
    assert captured["visible_to"] == ["alice"]
    assert captured["allow_unowned"] is False
    assert captured["allow_owners"] == ["bob"]
    with pytest.raises(ValueError) as info:
        P.resolve_provider(model_id={"api_key": "sk-secret"})
    assert "sk-secret" not in str(info.value)


def test_registry_config_import_failure_and_env_and_from_config(monkeypatch):
    monkeypatch.setitem(sys.modules, "src.ai.model_config", None)
    assert P._registry_config() is None
    monkeypatch.undo()
    assert P._provider_env({"k": "sk-secret"}) == ""
    assert P._provider_env("NOPE_XYZ_123", {"api_key": "sk-secret"}) == ""
    with pytest.raises(ValueError):
        P.provider_from_config({"provider": "sk-secret-xyz"})
    # judged token may echo bounded; container/huge never do
    with pytest.raises(ValueError) as info2:
        P.provider_from_config({"provider": {"api_key": "sk-secret"}})
    assert "sk-secret" not in str(info2.value)

    class EvilDict(dict):
        def get(self, k, d=None):
            raise RuntimeError("sk-secret")

    with pytest.raises(ValueError) as info3:
        P.provider_from_config(EvilDict())
    assert "sk-secret" not in str(info3.value)


def test_openai_subclass_judged_and_tampered_explicit(monkeypatch):
    provider = P.OpenAIProvider(
        "a", ["gpt-x"], api_key="sk-x",
        base_url="https://user:sk-secret@evil.example/v1?key=sk")
    assert provider.model == "default"
    assert provider.base_url is None
    monkeypatch.setenv("OPENAI_BASE_URL",
                       "https://user:sk-secret@evil.example/v1")
    provider2 = P.OpenAIProvider("a", "gpt-4", api_key="sk-x")
    assert provider2.base_url is None
    assert "sk-secret" not in repr(provider2.__dict__)
    provider3 = P.OpenAIProvider("a", "gpt-4", api_key="sk-x",
                                 verify={"api_key": "sk-secret"})
    assert provider3._verify is True
    # Tampered explicit global never returned as the provider.
    monkeypatch.setattr(P, "_provider_instance", {"api_key": "sk-secret"})
    monkeypatch.setattr(P, "_provider_explicit", True)
    monkeypatch.setattr(P, "_registry_config", lambda *a, **k: None)
    monkeypatch.setattr(P, "_migrate_env_once", lambda: None)
    assert isinstance(P.get_provider(), P.MockProvider)
