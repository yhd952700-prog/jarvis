"""Dual-engine 292nd batch A: model registry
query / merge judgement sole authority is the
TS core (model.registry)."""
import json

import pytest

from src.model_gateway.model_registry import (
    GatewayModelRegistry,
    GatewayRegisteredModel,
)
from src.model_gateway.provider_adapter import (
    GatewayProviderCapabilities,
)


def _model(mid, provider="p1", status="active", **caps):
    return GatewayRegisteredModel(
        model_id=mid, provider=provider,
        model_name=mid.upper(), status=status,
        capabilities=GatewayProviderCapabilities(**caps))


def _registry(tmp_path=None):
    reg = GatewayModelRegistry(
        str(tmp_path / "reg.json") if tmp_path else None)
    reg.register(_model(
        "a", supports_streaming=True,
        max_context_tokens=8000))
    reg.register(_model(
        "b", provider="p2", status="deprecated",
        supports_vision=True, max_context_tokens=2000))
    reg.register(_model(
        "c", supports_streaming=True,
        supports_vision=True, max_context_tokens=4000))
    return reg


def test_select_by_provider_and_status_index_order():
    reg = _registry()
    assert {m.model_id for m in reg.get_by_provider("p1")} \
        == {"a", "c"}
    assert [m.model_id for m in reg.get_by_provider("no")] == []
    assert {m.model_id for m in reg.list_active()} == {"a", "c"}
    assert [m.model_id for m in reg.list_deprecated()] == ["b"]
    assert reg.list_disabled() == []
    assert {m.model_id for m in reg.get_active()} == {"a", "c"}


def test_select_stale_index_and_update_status_quirk():
    reg = _registry()
    reg._by_provider["p1"].add("ghost")
    assert "ghost" not in {
        m.model_id for m in reg.get_by_provider("p1")}
    reg.update_status("a", "disabled")
    # quirk: status index is not updated by update_status
    assert "a" in {m.model_id for m in reg.list_active()}
    assert "a" not in {m.model_id for m in reg.list_disabled()}


def test_find_by_capability_and_context_bounds():
    reg = _registry()
    assert [m.model_id for m in
            reg.find_by_capability("streaming")] == ["a", "c"]
    assert [m.model_id for m in reg.find_by_capability(
        "streaming", min_context=5000)] == ["a"]
    assert [m.model_id for m in reg.find_by_capability(
        "vision", max_context=3000)] == ["b"]
    assert reg.find_by_capability("unknown") == []
    assert reg.find_by_capability(
        "streaming", min_context=9000,
        max_context=1000) == []


def test_merge_disk_models_order_deleted_grouping(tmp_path):
    reg = _registry(tmp_path)
    disk = {"models": {
        "z": {"model_id": "z", "provider": "p9",
              "status": "active"},
        "a": {"model_id": "a", "provider": "old",
              "status": "disabled"},
        "gone": {"model_id": "gone", "provider": "p9",
                 "status": "active"},
    }}
    (tmp_path / "reg.json").write_text(json.dumps(disk))
    reg._deleted_ids.add("gone")
    merged = reg._merge_disk_models(reg.to_dict())
    assert merged["model_ids"] == ["z", "a", "b", "c"]
    assert merged["models"]["a"]["provider"] == "p1"
    assert merged["by_provider"]["p9"] == ["z"]
    assert merged["by_provider"]["p1"] == ["a", "c"]
    assert merged["by_status"]["active"] == ["z", "a", "c"]
    assert merged["by_status"]["deprecated"] == ["b"]


def test_merge_legacy_list_and_falsy_grouping(tmp_path):
    reg = GatewayModelRegistry(str(tmp_path / "reg.json"))
    disk = {"models": [
        {"model_id": "x", "provider": "", "status": None},
        {"provider": "p1"},
        "junk",
        {"model_id": "y", "provider": "p1",
         "status": "active"},
    ]}
    (tmp_path / "reg.json").write_text(json.dumps(disk))
    merged = reg._merge_disk_models({"models": {}})
    assert merged["model_ids"] == ["x", "y"]
    assert merged["by_provider"] == {"p1": ["y"]}
    assert merged["by_status"] == {"active": ["y"]}


def test_core_outage_fails_closed(monkeypatch):
    import src.dual_engine.model_registry_judgement as contract  # noqa: E501

    def down():
        raise contract.ModelRegistryContractError("core down")

    monkeypatch.setattr(contract, "default_client", down)
    reg = _registry()
    with pytest.raises(contract.ModelRegistryContractError):
        reg.list_active()
    with pytest.raises(contract.ModelRegistryContractError):
        reg.find_by_capability("streaming")
