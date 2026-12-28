"""gateway-check-d: network gateway registry/adapter residual shapes."""
import pytest

from src.ai.network_gateway import A2AAdapter, AgentRegistry
from src.kernels.network import AdapterConfig, Message, MessageStatus, ProtocolType


class _Identity:
    def __init__(self):
        self.created = []

    def get_identity_by_principal(self, principal):
        return None

    def create_identity(self, principal, permissions, trust_score):
        self.created.append((principal, permissions, trust_score))
        return type("I", (), {"id": "id-1"})()


class _Trust:
    def assign_score(self, *args):
        pass


def _registry():
    ident = _Identity()
    return AgentRegistry(ident, _Trust()), ident


def test_register_garbage_never_creates_identity():
    reg, ident = _registry()
    for args in [({"s": "SECRET"}, ["read"], 0.5),
                 ("alice", ["read"], "false"),
                 ("bob", ["read"], 99),
                 ("carol", None, 0.5),
                 ("dave", [{"s": "SECRET"}], 0.5)]:
        with pytest.raises(ValueError) as exc:
            reg.register(*args)
        assert "SECRET" not in str(exc.value)
    assert ident.created == []


def test_register_bare_string_capability_is_one():
    reg, ident = _registry()
    agent = reg.register("alice", "read", 0.5)
    assert agent.capabilities == ["read"]
    assert ident.created[0][1] == {"read"}
    assert [a.principal for a in reg.discover_by_capability("read")] == ["alice"]
    assert reg.discover_by_capability("r") == []


def test_registry_reads_garbage_and_tampered_rows():
    reg, _ = _registry()
    reg.register("alice", ["read"], 0.5)
    assert reg.get(["alice"]) is None
    assert reg.unregister(["alice"]) is False
    assert reg.discover_by_capability(["read"]) == []
    reg._agents["evil"] = {"s": "SECRET"}
    reg._agents["bad"] = type("A", (), {"capabilities": "read"})()
    assert [a.principal for a in reg.list_all()] == ["alice"]
    assert [a.principal for a in reg.discover_by_capability("read")] == ["alice"]


def test_adapter_garbage_transport_and_handler():
    cfg = AdapterConfig(name="a", protocol=ProtocolType.A2A, endpoint="a2a://inproc",
                        config={"transport": "SECRET"})
    adapter = A2AAdapter(cfg)
    assert adapter._real_transport_configured() is False
    with pytest.raises(ValueError):
        adapter.register_handler(["x"], lambda m: None)
    with pytest.raises(ValueError):
        adapter.register_handler("bob", "not-callable")


def test_adapter_send_garbage_message_fail_closed():
    adapter = A2AAdapter()
    assert adapter.send(None) is False
    assert adapter.send("SECRET") is False
    msg = Message(type="t", content={}, source="a", destination="bob",
                  protocol=ProtocolType.INTERNAL)
    msg.metadata = "SECRET"
    assert adapter.send(msg) is False
    assert msg.status == MessageStatus.FAILED
    assert msg.metadata == {"error": "transport not configured"}
