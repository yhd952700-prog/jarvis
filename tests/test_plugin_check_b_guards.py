"""Plugin residual shape guards (plugin-check-b 20261227)."""
import pytest

from src.gateway.external_plugins import _public, _validate_manifest
from src.gateway.plugins import _serialize
from src.plugins.base import PluginMetadata


def test_public_bad_rows_never_crash_or_ride():
    assert _public({"id": "x"})["plugin_id"] == "x"
    out = _public({
        "id": "x", "name": {"secret": 1}, "version": ["1"],
        "status": {"a": 1}, "entrypoint": "m.py",
        "tools": "abc", "permissions": "rw",
        "space_id": {"s": 1}, "vault_ref": {"secret": "v"},
        "description": {"secret": 2},
    })
    assert out["name"] == "" and out["version"] == ""
    assert out["status"] == "" and out["description"] == ""
    assert out["tools"] == [] and out["permissions"] == []
    assert out["space_id"] == "" and out["vault_ref"] is None
    good = _public({
        "id": "x", "name": "n", "version": "1", "status": "installed",
        "entrypoint": "m.py",
        "tools": [{"name": "run", "description": "d"}, {"name": 3},
                  "junk", {"description": "no-name"}],
        "permissions": ["network", "bogus", 3],
        "space_id": "sp1",
        "vault_ref": {"entry_id": "e1", "field": "key",
                      "inject_as": "API_KEY", "secret": "no"},
    })
    assert good["tools"] == [{"name": "run", "description": "d"}]
    assert good["permissions"] == ["network"]
    assert good["vault_ref"] == {"entry_id": "e1", "field": "key",
                                 "inject_as": "API_KEY"}


def test_manifest_containers_rejected_not_str_ified():
    base = {"id": "demo", "name": "Demo", "version": "1.0",
            "entrypoint": "main.py",
            "tools": [{"name": "run", "description": "d"}],
            "permissions": []}
    assert _validate_manifest(base)["name"] == "Demo"
    for key in ("name", "version", "description", "id", "entrypoint"):
        bad = dict(base, **{key: {"secret": 1}})
        with pytest.raises(ValueError):
            _validate_manifest(bad)
    bad = dict(base, tools=[{"name": "run", "description": {"x": 1}}])
    with pytest.raises(ValueError):
        _validate_manifest(bad)


def test_gateway_serialize_shapes():
    class Info:
        pass
    info = Info()
    info.plugin_id = "x"; info.name = {"secret": 1}; info.version = "1"
    info.kernel_type = "k"; info.status = "active"
    info.activatable = "false"; info.is_builtin = "false"
    info.capabilities = "readwrite"; info.scope = "bogus"
    info.error = {"secret": 1}
    out = _serialize(info)
    assert out["name"] == "" and out["activatable"] is False
    assert out["builtin"] is False and out["capabilities"] == []
    assert out["scope"] == "" and out["error"] is None
    info.capabilities = None
    assert _serialize(info)["capabilities"] == []


def test_metadata_direct_construction_cleaned():
    meta = PluginMetadata(
        name={"secret": 1}, version=["1"], scopes="readwrite",
        resource_types="files", auto_start="false",
        requires_internet="false", is_singleton="false")
    assert meta.name == "" and meta.version == ""
    assert meta.scopes == [] and meta.resource_types == []
    assert meta.auto_start is False
    assert meta.requires_internet is False and meta.is_singleton is False
    good = PluginMetadata(name="Demo", version="1.0", scopes=["read"])
    assert good.auto_start is True and good.scopes == ["read"]
