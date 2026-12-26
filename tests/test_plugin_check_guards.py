"""Plugin shape judgement guards (plugin-check 20261226)."""
import json

import pytest

from src.common.plugin_value import (
    capabilities_or_empty,
    capabilities_or_none,
    plugin_id_or_none,
    scope_or_none,
)
from src.kernels.plugin import PluginRegistry as KernelRegistry
from src.plugins.base import PluginMetadata
from src.plugins.manager import PluginManager
from src.plugins.registry import PluginRegistry


def test_authority_shapes():
    assert plugin_id_or_none(" memory:p:1.0.0 ") == "memory:p:1.0.0"
    assert plugin_id_or_none(["x"]) is None
    assert plugin_id_or_none("../x") is None
    assert plugin_id_or_none("a b") is None
    assert scope_or_none(" l3 ") == "L3"
    assert scope_or_none(["L3"]) is None
    assert scope_or_none("L9") is None
    # Bare string is never split into single-char capabilities.
    assert capabilities_or_none("readwrite") is None
    assert capabilities_or_empty("readwrite") == []
    assert capabilities_or_none(["read", "read", " write "]) == ["read", "write"]
    assert capabilities_or_none(["read", 3]) is None
    assert capabilities_or_empty(["read", 3, ""]) == ["read"]


def test_kernel_registry_bad_rows_do_not_crash_or_poison(tmp_path):
    root = tmp_path / "plugins"
    root.mkdir()
    (root / "registry_index.json").write_text(json.dumps({"plugins": [
        {"plugin_id": "ok", "name": "ok", "version": "1.0.0",
         "kernel_type": "builtin", "capabilities": "read",
         "scope": "L9", "status": "bogus", "metadata": []},
        {"plugin_id": "good", "name": "good", "version": "1.0.0",
         "kernel_type": "builtin", "capabilities": ["read"],
         "scope": "L3", "status": "registered", "metadata": {}},
        {"plugin_id": "good", "name": "dupe", "version": "2.0.0",
         "kernel_type": "builtin", "capabilities": [],
         "scope": "L3", "status": "registered"},
        "garbage", {"plugin_id": "x"},
    ]}), encoding="utf-8")
    reg = KernelRegistry(registry_path=str(root))
    assert [p.plugin_id for p in reg.list_plugins()] == ["good"]
    assert reg.get_plugin(["good"]) is None
    assert reg.unregister_plugin(["good"]) is False
    assert reg.compatibility_check("good", "read") == (False, ["read"])
    assert reg.compatibility_check(["good"], ["read"])[0] is False
    assert reg.discover_plugins(min_version=["1"]) == []


def test_kernel_register_rejects_garbage_shapes(tmp_path):
    reg = KernelRegistry(registry_path=str(tmp_path / "plugins"))
    with pytest.raises(ValueError):
        reg.register_plugin("n", "1.0.0", "builtin", "readwrite", "L3")
    with pytest.raises(ValueError):
        reg.register_plugin("n", "1.0.0", "builtin", ["c"], ["L3"])
    with pytest.raises(ValueError):
        reg.register_plugin(" ", "1.0.0", "builtin", ["c"], "L3")
    with pytest.raises(ValueError):
        reg.register_plugin("n", "1.0.0", "builtin", ["c"], "L3",
                            metadata=[], plugin_id=["x"])
    info = reg.register_plugin(" n ", "1.0.0", "builtin", ["c", "c"], " l3 ")
    assert info.name == "n" and info.scope == "L3"
    assert info.capabilities == ["c"]


def test_plugins_registry_write_and_import_judged(tmp_path):
    reg = PluginRegistry(registry_path=str(tmp_path / "registry.json"))
    with pytest.raises(ValueError):
        reg.register_plugin(PluginMetadata(name="  ", version="1.0.0"))
    with pytest.raises(ValueError):
        reg.register_plugin(PluginMetadata(
            name="x", version="1.0.0", scopes="read", auto_start="false"))
    pid = reg.register_plugin(PluginMetadata(name="My Plugin", version="1.0.0"))
    assert pid == "my_plugin"
    imp = tmp_path / "imp.json"
    imp.write_text(json.dumps({"plugins": {
        "bad": "nope",
        "also_bad": {"name": ["x"]},
        "ok": {"name": "ok", "version": "1.0.0", "scopes": "read",
               "auto_start": "false"},
    }}), encoding="utf-8")
    assert reg.import_registry(str(imp)) == 1
    listed = {p["name"]: p for p in reg.list_plugins()}
    assert listed["ok"]["scopes"] == []
    assert listed["ok"]["auto_start"] is False
    assert reg.get_plugin_info(["ok"]) is None
    assert reg.check_compatibility(["ok"])[0] is False
    assert reg.unregister_plugin(["ok"]) is False


def test_manager_state_bad_rows_and_names(tmp_path):
    (tmp_path / "plugin_state.json").write_text(json.dumps({"metadata": {
        "bad": "nope",
        "good": {"name": "good", "version": "1.0.0", "scopes": "read",
                 "auto_start": "false"},
        "also": {"name": ["x"], "version": "1.0.0"},
    }}), encoding="utf-8")
    mgr = PluginManager(plugins_dir=str(tmp_path))
    assert set(mgr.get_all_metadata()) == {"good"}
    assert mgr.get_all_metadata()["good"].scopes == []
    assert mgr.get_plugin(["good"]) is None
    assert mgr.load_plugin(["good"]) is False
    assert mgr.load_plugin("../gateway.plugins") is False
