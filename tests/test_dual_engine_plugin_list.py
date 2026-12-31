"""Plugin list visibility judgement: TS sole authority (dual124 A).

The enable-list judgement of src/gateway/plugins.py
(activatable/active/builtin entries visible in registry order,
historical placeholders hidden, total/active/hidden counts)
lives in sidecar/src/plugin-list.ts; Python only extracts typed
facts (per-plugin activatable/active/builtin booleans) and
refills serialized plugin dicts locally by index. Plugin ids,
names, versions, capabilities and errors never cross IPC.
Core unavailable fails closed.
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.dual_engine import plugin_list as contract
from src.gateway import plugins as plugins_module
from src.kernels.plugin import PluginStatus


def _info(plugin_id, *, status, activatable=False, is_builtin=False):
    return SimpleNamespace(
        plugin_id=plugin_id,
        name=plugin_id,
        version="1.0",
        kernel_type="test",
        status=status,
        activatable=activatable,
        is_builtin=is_builtin,
        capabilities=[],
        scope="global",
        error=None,
    )


class _Registry:
    def __init__(self, infos):
        self._infos = infos

    def list_plugins(self):
        return list(self._infos)


def test_contract_methods_and_envelope():
    assert "resolve" in contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp ") == "sp"


def test_list_plugins_through_ts_core(monkeypatch):
    infos = [
        _info("loadable", status=PluginStatus.REGISTERED,
              activatable=True),
        _info("placeholder", status=PluginStatus.REGISTERED),
        _info("running", status=PluginStatus.ACTIVE),
        _info("builtin-one", status=PluginStatus.REGISTERED,
              is_builtin=True),
        _info("old-seed", status="registered"),
    ]
    monkeypatch.setattr(
        plugins_module, "get_plugin_registry",
        lambda: _Registry(infos))
    result = plugins_module.list_plugins(
        space_id=None, principal="owner", context=None)
    assert [p["plugin_id"] for p in result["plugins"]] == [
        "loadable", "running", "builtin-one"]
    assert result["total"] == 3
    assert result["active"] == 1
    assert result["hidden"] == 2
    assert all(p["space_id"] == "" for p in result["plugins"])


def test_core_unavailable_fails_closed(monkeypatch):
    monkeypatch.setattr(
        plugins_module, "get_plugin_registry",
        lambda: _Registry([
            _info("loadable", status=PluginStatus.REGISTERED,
                  activatable=True)]))

    def _down(*args, **kwargs):
        raise contract.SidecarUnavailableError("core down")

    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(contract.SidecarUnavailableError):
        plugins_module.list_plugins(
            space_id=None, principal="owner", context=None)
