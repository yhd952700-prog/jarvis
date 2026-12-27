import pytest
from src.kernels.network import (
    HTTPAdapter, AdapterConfig, InternalAdapter, Message, MessageStatus,
    NetworkBus, WebSocketAdapter,
)

def bus():
    b = NetworkBus(); b.initialize(); return b

def test_tampered_bus_internals_fail_closed():
    b = bus(); b._routes = "evil"
    assert b.route(Message(destination="x")).status is MessageStatus.FAILED
    b = bus(); b._routes = [object()]
    assert b.route(Message(destination="x")).status is MessageStatus.FAILED
    b = bus(); b._adapters = "evil"
    assert b.route(Message(destination="x")).status is MessageStatus.FAILED
    b = bus(); b._message_history = [object(), Message()]
    assert b.stats()["total_messages"] == 1
    b._message_history = "evilsecret"
    assert b.get_message_history() == []
    b._history_errors = "evilsecret"
    assert b.stats()["history_persist_errors"] == []

def test_history_limit_judged():
    b = bus(); b._message_history = [Message() for _ in range(5)]
    assert b.get_message_history(limit=0) == []
    assert len(b.get_message_history(limit=-1)) == 0
    assert len(b.get_message_history(limit=True)) == 0
    assert len(b.get_message_history(limit="2")) == 0
    assert len(b.get_message_history(limit=2)) == 2
    assert b.get_correlation_chain({"k": "secret"}) == []

def test_handler_registration_and_send_judged():
    ia = InternalAdapter()
    with pytest.raises(ValueError):
        ia.register_handler({"k": "secret"}, lambda m: None)
    with pytest.raises(ValueError):
        ia.register_handler("x", 123)
    ia._handlers = "evil"
    assert ia.send(Message(destination="x")) is False
    b = bus(); b._adapters = "evil"
    b.register_internal_handler("x", lambda m: None)  # no crash

def test_serialize_deserialize_bounded():
    ia = InternalAdapter()
    with pytest.raises(ValueError):
        ia.serialize(object())
    with pytest.raises(ValueError):
        ia.deserialize(b"[1,2]")
    with pytest.raises(ValueError):
        ia.deserialize("notbytes")
    with pytest.raises(ValueError):
        ia.deserialize(b"x" * 2_000_000)
    raw = ia.serialize(Message(destination="x"))
    assert ia.deserialize(raw).destination == "x"

def test_adapter_send_tamper_and_error_neutral():
    ws = WebSocketAdapter(AdapterConfig(name="w", protocol="websocket", endpoint="ws://x"))
    m = Message(); m.metadata = "evil"
    assert ws.send(m) is False and isinstance(m.metadata, dict)
    ha = HTTPAdapter(AdapterConfig(name="h", protocol="http", endpoint="http://127.0.0.1:9/secretpath"))
    m = Message(destination="x", content={"api_key": "SECRET123"})
    assert ha.send(m) is False
    assert "SECRET123" not in str(m.metadata) and "secretpath" not in str(m.metadata)

def test_route_adapter_exception_and_fake_success():
    b = bus()
    class Boom:
        protocol = b._adapters[list(b._adapters)[0]].protocol
        def send(self, message): raise RuntimeError("SECRET123")
    from src.kernels.network import ProtocolType
    b._adapters[ProtocolType.INTERNAL] = Boom()
    m = b.route(Message(destination="x"))
    assert m.status is MessageStatus.FAILED and "SECRET123" not in str(m.metadata)
    class Fake:
        def send(self, message): return "false"
    b = bus(); b._adapters[ProtocolType.INTERNAL] = Fake()
    assert b.route(Message(destination="x")).status is MessageStatus.FAILED

def test_history_path_and_max_history_judged():
    b = NetworkBus(history_path={"k": "secret"})
    assert b._history_path is None
    b = bus(); b._max_history = "evil"
    b.register_internal_handler("x", lambda m: None)
    assert b.route(Message(destination="x")).status is MessageStatus.DELIVERED

def test_to_dict_tampered_no_crash():
    m = Message(destination="x"); m.protocol = "evil"; m.status = {"k": "secret"}
    m.created_at = "evil"; m.headers = "evil"; m.metadata = "evil"
    d = m.to_dict()
    assert d["headers"] == {} and d["metadata"] == {} and "secret" not in str(d)
