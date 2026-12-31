"""registry-check-g guards: gateway model registry residual shapes."""
import json
import math

import pytest

from src.dual_engine import model_registry_judgement as mrj
from src.model_gateway import model_registry as gmr
from src.model_gateway.model_registry import (
    GatewayModelRegistry, GatewayRegisteredModel)
from src.model_gateway.model_registry_extended import (
    Capability, GatewayModelStatus, GatewayModelTier,
    ModelRegistryExtended, RegisteredModelExtended, TaskType)

SECRET = "SECRET-XYZ"


def test_gateway_direct_and_duplicate_index():
    with pytest.raises(ValueError):
        GatewayRegisteredModel(model_id={"api_key": SECRET},
                               provider="p", model_name="M")
    m = GatewayRegisteredModel(
        model_id="m1", provider="p1", model_name="M",
        version={"v": 1}, status="false", owner={"api_key": SECRET},
        capabilities="junk")
    assert m.status == "active" and m.owner is None
    assert SECRET not in repr(m) and SECRET not in json.dumps(m.to_dict())
    r = GatewayModelRegistry()
    r.register(m)
    r.register(GatewayRegisteredModel(
        model_id="m1", provider="p2", model_name="M2",
        status="disabled"))
    assert r._by_provider == {"p2": {"m1"}}
    assert r._by_status == {"disabled": {"m1"}}
    r.get("m1").provider = "tampered"
    assert r.unregister("m1") is not None
    assert len(r) == 0


def test_gateway_tampered_rows_and_persist_load(tmp_path):
    r = GatewayModelRegistry()
    r.register(GatewayRegisteredModel(
        model_id="m1", provider="p", model_name="M"))
    r.get("m1").capabilities = {"api_key": SECRET}
    r._models["bad"] = "junk-row"
    payload = r.to_dict()
    assert SECRET not in json.dumps(payload)
    assert [m.model_id for m in r.list_all()] == ["m1"]
    assert len(r) == 1 and r.get("bad") is None
    bad_path = GatewayModelRegistry(storage_path={"api_key": SECRET})
    bad_path.register(GatewayRegisteredModel(
        model_id="m2", provider="p", model_name="M"))
    with pytest.raises(ValueError) as exc:
        bad_path.persist()
    assert SECRET not in str(exc.value)
    dup = tmp_path / "reg.json"
    dup.write_text(
        '{"models":{"m1":{"model_id":"m1","provider":"p",'
        '"model_name":"M","status":"disabled","status":"active",'
        '"created_at":"2026-01-01T00:00:00+00:00",'
        '"last_seen":"2026-01-01T00:00:00+00:00"}}}')
    with pytest.raises(ValueError):
        GatewayModelRegistry.load(str(dup))


def test_dual_adapter_envelope_and_verdict_refill(monkeypatch):
    with pytest.raises(mrj.ModelRegistryContractError):
        mrj.build_request([], "global_legacy", {})
    with pytest.raises(mrj.ModelRegistryContractError):
        mrj.build_request("merge", {"api_key": SECRET}, {})
    with pytest.raises(mrj.ModelRegistryContractError):
        mrj.build_request(
            "merge", "global_legacy", {"api_key": SECRET, "x": 1})
    req = mrj.build_request("merge", "global_legacy", {
        "disk_mode": "none", "disk": [], "deleted": [],
        "memory": [], "items": []})
    assert req["params"]["disk_mode"] == "none"
    with pytest.raises(mrj.ModelRegistryContractError) as exc:
        mrj.unwrap_response({"ok": False, "error": {
            "name": {"api_key": SECRET},
            "message": {"api_key": SECRET}}})
    assert SECRET not in str(exc.value)
    client = mrj.ModelRegistryClient(
        lambda request: (_ for _ in ()).throw(RuntimeError(SECRET)))
    with pytest.raises(Exception) as exc:
        client.call("merge", "global_legacy", {})
    assert SECRET not in str(exc.value)
    assert mrj.envelope_space_id({"api_key": SECRET}) == "global_legacy"

    r = GatewayModelRegistry()
    for i in range(3):
        r.register(GatewayRegisteredModel(
            model_id=f"m{i}", provider="p", model_name=f"M{i}"))
    for verdict in ({"selected": [-1]}, {"selected": [999]},
                    {"selected": "abc"}, "junk",
                    {"selected": [0, 0]}, {"selected": [0], "x": SECRET}):
        monkeypatch.setattr(gmr, "_judge",
                            lambda method, params, v=verdict: v)
        with pytest.raises(Exception) as exc:
            r.get_by_provider("p")
        assert SECRET not in str(exc.value)


def test_extended_direct_and_register():
    with pytest.raises(ValueError):
        RegisteredModelExtended(model_id={"api_key": SECRET},
                                model_name="M", provider="p")
    m = RegisteredModelExtended(
        model_id="a", model_name="A", provider="p1", tier="premium",
        status="false", capabilities="vision", context_window=-5,
        cost_per_1k_input=float("nan"),
        benchmarks={"x": float("inf"), "y": 0.5}, tags="abc",
        owner={"api_key": SECRET})
    assert m.tier is GatewayModelTier.PREMIUM
    assert m.status is GatewayModelStatus.ACTIVE
    assert m.capabilities == {Capability.VISION}
    assert math.isfinite(m.cost_per_1k_input)
    assert SECRET not in json.dumps(m.to_dict())
    assert m.has_capability(Capability.VISION)
    assert not m.has_capability({"api_key": SECRET})
    r = ModelRegistryExtended()
    r.register(m)
    with pytest.raises(ValueError) as exc:
        r.register(RegisteredModelExtended(
            model_id="a", model_name="A2", provider="p2"))
    assert "a" not in str(exc.value) or "already" in str(exc.value)
    assert ([] in r) is False
    assert r.filter_by_capability([]) == []
    assert r.filter_by_provider({"api_key": SECRET}) == []


def test_extended_query_compare_stats_tampered():
    r = ModelRegistryExtended()
    m = RegisteredModelExtended(
        model_id="a", model_name="A", provider="p1",
        capabilities={Capability.VISION},
        benchmarks={"text_generation": 0.9})
    r.register(m)
    assert r.query(capabilities="vision") == []
    assert r.query(tier="premium") == []
    assert r.query(min_context_window="999") == []
    assert r.query(max_cost_per_1k_input=float("nan")) == []
    assert r.compare("a") == {}
    assert r.compare([[]]) == {}
    m.tier = "premium"
    m.capabilities = "vision"
    m.benchmarks = {"text_generation": "high"}
    r._models["bad"] = "junk"
    assert [x.model_id for x in r.list_all()] == ["a"]
    assert r.compare(["a"])["a"]["tier"] == "premium"
    assert r.get_stats()["total_models"] == 1
    assert r.get_best_for_task(TaskType.TEXT_GENERATION).model_id == "a"
    assert r.get_best_for_task({"api_key": SECRET}) is None
    with pytest.raises(ValueError):
        r.update("junk")
