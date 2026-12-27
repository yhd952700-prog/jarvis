import math
import pytest
from src.model_gateway.model_registry import GatewayRegisteredModel, GatewayModelRegistry
from src.model_gateway.model_registry_extended import RegisteredModelExtended, ModelRegistryExtended

BASE = dict(model_id="m1", provider="p", model_name="M",
            created_at="2026-01-01T00:00:00", last_seen="2026-01-01T00:00:00")

def test_registry_from_dict_judged():
    m = GatewayRegisteredModel.from_dict(dict(BASE, capabilities=["x"], status={"k": "secret"}, owner=["secret"], version={"k": 1}))
    assert m.status == "active" and m.owner is None and isinstance(m.version, str)
    for bad in ["junk", dict(BASE, model_id={"k": "secret"}), dict(BASE, created_at=["secret"]), dict(BASE, provider=["x"])]:
        with pytest.raises(ValueError):
            GatewayRegisteredModel.from_dict(bad)

def test_registry_lookup_container():
    r = GatewayModelRegistry()
    r.register(GatewayRegisteredModel(model_id="m1", provider="p", model_name="M"))
    assert r.get(["x"]) is None and r.unregister({"k": 1}) is None
    assert r.get_by_provider(["p"]) == [] and r.get_by_status({"k": 1}) == []
    assert (["x"] in r) is False
    assert r.update_status("m1", {"k": "secret"}) is None and r.get("m1").status == "active"
    with pytest.raises(ValueError):
        r.register(GatewayRegisteredModel(model_id=["x"], provider="p", model_name="M"))

def test_registry_bad_row_not_poison():
    reg = GatewayModelRegistry.from_dict({"models": [BASE, "junk", dict(BASE, model_id="m2", created_at="bad")]})
    assert [m.model_id for m in reg.list_all()] == ["m1"]

def test_extended_from_dict_judged():
    m = RegisteredModelExtended.from_dict(dict(model_id="m", model_name="M", provider="p", tier="banana", status="banana", capabilities="vision", cost_per_1k_input=-5, cost_per_1k_output=float("nan"), tags="abc", benchmarks={"x": "secret", "y": 0.5}, owner=["secret"]))
    assert m.cost_per_1k_input >= 0 and math.isfinite(m.cost_per_1k_output)
    assert m.tags == ["abc"] and m.benchmarks == {"y": 0.5} and m.owner == ""
    assert math.isfinite(m.estimate_cost(1000, 1000)) and m.estimate_cost(1000, 1000) >= 0
    for bad in ["junk", dict(model_id={"k": "secret"}, model_name="M", provider="p")]:
        with pytest.raises(ValueError):
            RegisteredModelExtended.from_dict(bad)

def test_extended_lookup_container():
    r = ModelRegistryExtended()
    assert r.get(["x"]) is None
    r.unregister({"k": 1})
