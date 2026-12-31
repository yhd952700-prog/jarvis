"""migration-check guards: plugin migration residual shapes fail closed."""
import pytest

from src.dual_engine import plugin_migration as contract
from src.gateway import plugin_migration as gateway


def _analysis(**over):
    base = {
        "meta": {}, "network_calls": [], "credential_gated": False,
        "third_party_imports": [], "optional_imports": [],
        "subprocess": False, "fixed_write_calls": [], "write_calls": [],
        "open_write": False, "stateful_detail": {},
    }
    base.update(over)
    return base


class _Client:
    def __init__(self, verdict):
        self.verdict = verdict

    def call(self, *args):
        return self.verdict


def test_envelope_and_build_request_garbage():
    assert contract.envelope_space_id({"secret": "x"}) == "global_legacy"
    assert contract.envelope_space_id(" space-a ") == "space-a"
    with pytest.raises(contract.PluginMigrationContractError):
        contract.build_request({"m": 1}, "s")
    with pytest.raises(contract.PluginMigrationContractError):
        contract.build_request("classify", "s", "ab")
    with pytest.raises(contract.PluginMigrationContractError):
        contract.build_request("classify", {"secret": 1})


def test_unwrap_garbage_never_rides():
    with pytest.raises(contract.PluginMigrationContractError) as exc:
        contract.unwrap_response("x")
    with pytest.raises(contract.PluginMigrationContractError) as exc:
        contract.unwrap_response(
            {"ok": False, "error": {"name": {"secret": 1},
                                    "message": {"k": 2}}})
    assert "secret" not in str(exc.value)
    with pytest.raises(contract.PluginMigrationContractError):
        contract.unwrap_response({"ok": "true", "result": 1})


def test_facts_false_string_and_garbage_analysis():
    facts = gateway._classify_facts(_analysis(
        meta={"requires_internet": "false"}, network_calls="false"))
    assert facts["requires_internet"] is False
    assert facts["has_network_calls"] is False
    facts = gateway._classify_facts({"meta": []})
    assert not any(facts.values())
    facts = gateway._classify_facts(_analysis(
        meta={"requires_internet": True}, network_calls=["requests.get"]))
    assert facts["requires_internet"] is True
    assert facts["has_network_calls"] is True


def test_classify_verdict_garbage_fail_closed():
    good = {"status": "migratable", "needs_network": False,
            "reason_kind": "migratable", "notes": []}
    assert gateway.classify(_analysis(), client=_Client(good))["status"] \
        == "migratable"
    for bad in (
        {"status": "whatever", "needs_network": False,
         "reason_kind": "migratable", "notes": []},
        {"status": "migratable", "needs_network": "false",
         "reason_kind": "migratable", "notes": []},
        {"status": "migratable", "needs_network": False,
         "reason_kind": "migratable", "notes": "network"},
        "garbage",
    ):
        with pytest.raises(ValueError):
            gateway.classify(_analysis(), client=_Client(bad))


def test_inventory_meta_garbage_cleaned(tmp_path, monkeypatch):
    plugin = tmp_path / "demo"
    plugin.mkdir()
    (plugin / "demo_plugin.py").write_text(
        "from ..plugin_base import BasePlugin, PluginMetadata\n"
        "class Demo(BasePlugin):\n"
        "    def get_metadata(self):\n"
        "        return PluginMetadata(name='demo',"
        " version='1.0\\nnetwork: true', description={'secret': 1},"
        " author=['x'], categories='utility', keywords=[{'k': 1}, 'ok'],"
        " requires_internet='false', dependencies='requests')\n"
        "    def get_capabilities(self):\n"
        "        return [{'secret': 1}, 'run']\n",
        encoding="utf-8")
    monkeypatch.setattr(
        gateway, "classify",
        lambda analysis: {"status": "migratable", "needs_network": False,
                          "reason": "ok"})
    rows = gateway.inventory(str(tmp_path))
    assert len(rows) == 1
    row = rows[0]
    assert "\n" not in row["version"]
    assert "secret" not in repr(row)
    assert row["categories"] == []
    assert row["keywords"] == ["ok"]
    assert row["dependencies"] == []
    assert row["capabilities"] == ["run"]
    assert row["requires_internet"] is False
    with pytest.raises(ValueError):
        gateway.inventory({"x": 1})


def test_sidecar_transport_outcome_garbage():
    class Sidecar:
        def call(self, *args, **kwargs):
            return "garbage"

    transport = contract.sidecar_transport(Sidecar())
    with pytest.raises(contract.SidecarUnavailableError):
        transport({"method": "classify", "space_id": "s", "params": {}})
    with pytest.raises(contract.SidecarUnavailableError):
        transport({"method": "classify", "space_id": {"secret": 1},
                   "params": {}})
