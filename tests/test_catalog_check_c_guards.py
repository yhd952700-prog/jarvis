"""catalog-check-c guards: Model Hub catalogue residual shapes."""
import pytest

from src.common.catalog_value import (
    capability_map_or_none, context_length_or_none, pricing_or_none,
    task_rules_or_none,
)
from src.model_hub.service import ModelHubService, ValidationError, normalize_capabilities
from src.model_hub.store import ModelHubStore
from src.security.secret_store import InMemorySecretStore


def _svc():
    return ModelHubService(store=ModelHubStore(":memory:"),
                           secret_store=InMemorySecretStore(),
                           agent_exists=lambda a: True)


def test_authority_shapes():
    assert capability_map_or_none({"vision": "false"}) is None
    assert capability_map_or_none({"vision": True}) == {"vision": True}
    assert capability_map_or_none(["vision"]) is None
    assert context_length_or_none(True) is None
    assert context_length_or_none("abc") is None
    assert context_length_or_none(-1) is None
    assert context_length_or_none(128000) == 128000
    assert pricing_or_none({"input_per_1m": -1}) is None
    assert pricing_or_none("free") is None
    assert pricing_or_none({"input_per_1m": 1.0, "currency": "USD"}) == {
        "input_per_1m": 1.0, "currency": "USD"}
    assert task_rules_or_none("read") is None
    assert task_rules_or_none([{"task_type": ["x"], "model_pk": "m"}]) is None
    assert task_rules_or_none([{"task_type": "code", "model_pk": "m"}]) == [
        {"task_type": "code", "model_pk": "m"}]
    caps = normalize_capabilities({"text_chat": "false"})
    assert caps["text_chat"] is False


def test_stored_false_flags_and_garbage_read_closed():
    s = ModelHubStore(":memory:")
    s.insert_provider(dict(provider_id="p1", display_name="P", adapter_type="openai",
                           protocol="openai_chat", base_url="https://x.example/v1",
                           auth_kind="api_key", status="connected",
                           created_at="t", updated_at="t"))
    s._execute("INSERT INTO provider_accounts VALUES "
               "('a1','p1','L','ref','false',NULL,NULL,NULL,'t','t')")
    assert s.get_account("a1")["credential_present"] is False
    s._execute("INSERT INTO models VALUES ('m1','p1',NULL,'x','X',"
               "'[\"vision\"]','unknown','abc','\"free\"','false',"
               "'manual','t','t')")
    m = s.get_model("m1")
    assert m["enabled"] is False and m["capabilities"] == {}
    assert m["context_length"] is None and m["pricing"] is None


def test_store_write_garbage_rejected_not_crash():
    s = ModelHubStore(":memory:")
    with pytest.raises(ValueError):
        s.insert_provider(dict(provider_id="p1", display_name=["x"],
                               adapter_type="openai", protocol="openai_chat",
                               base_url="javascript:alert(1)", auth_kind="api_key",
                               status="banana", created_at="t", updated_at="t"))
    s.insert_provider(dict(provider_id="p1", display_name="P", adapter_type="openai",
                           protocol="openai_chat", base_url="https://x.example/v1",
                           auth_kind="api_key", created_at="t", updated_at="t"))
    with pytest.raises(ValueError):
        s.insert_model(dict(model_pk="m1", provider_id="p1", upstream_model_id="x",
                            display_name="X", context_length=True,
                            pricing={"input": -5}, created_at="t", updated_at="t"))
    with pytest.raises(ValueError):
        s.upsert_binding(dict(agent_id="ag", mode="banana", task_rules="read",
                              created_at="t", updated_at="t"))
    with pytest.raises(ValueError):
        s.set_global_default_pk(["m1"])


def test_service_fake_verified_and_false_enabled():
    svc = _svc()
    p = svc.create_provider("P", "openai", base_url="https://x.example/v1")
    with pytest.raises(ValidationError):
        svc.set_provider_status(p["provider_id"], "connected", verified="false")
    with pytest.raises(ValidationError):
        svc.create_provider(["x"], "openai")
    with pytest.raises(ValidationError):
        svc.create_provider("Q", "openai", base_url="javascript:alert(1)")
    m = svc.create_model(p["provider_id"], "gpt-x", enabled="false",
                         capabilities={"text_chat": "false"})
    assert m["enabled"] is False and m["capabilities"]["text_chat"] is False
    with pytest.raises(ValidationError):
        svc.create_model(p["provider_id"], "gpt-y", context_length=True)
    with pytest.raises(ValidationError):
        svc.update_model(m["model_pk"], {"pricing": {"input": -1}})
    with pytest.raises(ValidationError):
        svc.update_model(m["model_pk"], {"display_name": ["x"]})
    assert svc.list_models(capability=["text_chat"], q=["x"]) is not None
