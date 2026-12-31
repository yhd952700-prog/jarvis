"""network-check-c guards: exact/secret/unbounded residual shapes.

network 首批 (bus routes/adapters/history), b (remote verdict),
egress/lan/proxy/httpx surfaces are not redone. Probes were
temp-dir only with a fake secret.
"""
import os

import pytest

from src.common import network_value as nv
from src.kernels.network import (
    AdapterConfig,
    Message,
    MessagePriority,
    MessageStatus,
    NetworkBus,
    ProtocolAdapter,
    ProtocolType,
    Route,
)

SECRET = "sk-FAKEFAKEFAKEFAKEFAKE123456"


class EvilStr(str):
    def __eq__(self, other):
        return True

    def __hash__(self):
        return hash("L1")


class EvilList(list):
    def __iter__(self):
        return iter([SECRET] * 5)


class EvilDict(dict):
    def items(self):
        raise RuntimeError(SECRET)

    def get(self, key, default=None):
        raise RuntimeError(SECRET)


def _adapter():
    return ProtocolAdapter(AdapterConfig(
        name="x", protocol=ProtocolType.INTERNAL, endpoint="inproc://"))


def test_exact_containers_and_evil_scope():
    assert type(nv.judged_limit(5)) is int
    assert nv.judged_limit(EvilStr("5")) == 0
    assert nv.clean_errors(EvilList()) == []
    assert nv.clean_handlers(EvilDict()) == {}
    assert nv.clean_adapters(EvilDict(), ProtocolType) == {}
    route = Route(id="r1", pattern="*", protocol=ProtocolType.INTERNAL,
                  adapter="internal", scope="L1")
    route.scope = EvilStr("banana")
    assert nv.clean_routes([route], Route, ProtocolType) == []
    route.scope = "L9"
    assert nv.clean_routes([route], Route, ProtocolType) == []
    # unbounded scans are capped, garbage rows skipped
    assert nv.clean_history([None] * 300000, Message, ProtocolType,
                            MessageStatus) == []
    assert len(nv.clean_errors(["x"] * 300000)) == 100
    bus = NetworkBus()
    msg = Message(destination="svc", metadata={"scope": EvilStr("banana")})
    out = bus.route(msg)
    assert out.status is MessageStatus.FAILED
    assert SECRET not in str(out.metadata)


def test_property_hooks_never_run():
    class EvilRoute(Route):
        @property
        def id(self):
            raise RuntimeError(SECRET)

    route = object.__new__(EvilRoute)
    route.__dict__.update(
        id="r", pattern="*", protocol=ProtocolType.INTERNAL,
        adapter="internal", priority=0, scope="L1", metadata={})
    assert len(nv.clean_routes([route], Route, ProtocolType)) == 1

    class EvilMsg(Message):
        @property
        def destination(self):
            raise RuntimeError(SECRET)

    msg = object.__new__(EvilMsg)
    msg.__dict__.update(
        id="1", type="", content=None, source="", destination="b",
        protocol=ProtocolType.INTERNAL, correlation_id="c",
        causation_id="c", priority=MessagePriority.NORMAL,
        status=MessageStatus.PENDING, headers={}, metadata={},
        created_at=None, sent_at=None, delivered_at=None,
        expires_at=None, retry_count=0, max_retries=3)
    assert msg.to_dict()["destination"] == "b"
    bus = NetworkBus()
    bus._message_history = [msg]
    assert bus.stats()["total_messages"] == 1
    assert bus.get_message_history(destination="b") == [msg]

    class EvilAdapter(ProtocolAdapter):
        @property
        def send(self):
            raise RuntimeError(SECRET)

    adapter = object.__new__(EvilAdapter)
    adapter.__dict__.update(config=None, name="e",
                            protocol=ProtocolType.INTERNAL)
    assert nv.clean_adapters(
        {ProtocolType.INTERNAL: adapter}, ProtocolType) == {}


def test_projection_strips_secret_and_nonfinite():
    msg = Message(
        type="t", content={"api_key": SECRET, "v": float("nan"),
                           "ok": "hi"},
        source="a", destination="b",
        headers={"x-ok": "1"},
        metadata={"scope": "L1"})
    # network-check-d fixture sync: secret header/metadata values
    # now refuse at construction (catalog label judgement), so
    # the projection strip is exercised on tampered fields.
    msg.__dict__["headers"] = {"Authorization": SECRET, "x-ok": "1"}
    msg.__dict__["metadata"] = {"api_key": SECRET, "scope": "L1"}
    projected = msg.to_dict()
    assert SECRET not in repr(projected)
    assert projected["content"] == {"v": None, "ok": "hi"}
    raw = _adapter().serialize(msg)
    assert SECRET.encode() not in raw
    assert b"NaN" not in raw and b"Infinity" not in raw

    class EvilMsg(Message):
        def to_dict(self):
            return {"api_key": SECRET}

    raw = _adapter().serialize(EvilMsg(destination="b"))
    assert SECRET.encode() not in raw

    tampered = Message(destination="b")
    tampered.headers = EvilDict(a=SECRET)
    tampered.metadata = EvilDict(k=SECRET)
    tampered.content = EvilDict(api_key=SECRET)
    assert SECRET not in repr(tampered.to_dict())
    assert SECRET.encode() not in _adapter().serialize(tampered)

    dag = ["a"]
    for _ in range(20):
        dag = [dag, dag]
    with pytest.raises(ValueError):
        _adapter().serialize(Message(destination="b", content=dag))
    with pytest.raises(ValueError):
        _adapter().serialize(
            Message(destination="b", content=10 ** 100000))


def test_deserialize_strict_and_from_dict_exact():
    adapter = _adapter()
    with pytest.raises(ValueError):
        adapter.deserialize(
            b'{"destination":"ok","destination":"evil"}')
    with pytest.raises(ValueError):
        adapter.deserialize(b'{"destination":"b","content":NaN}')
    with pytest.raises(ValueError):
        adapter.deserialize(b'{"destination":"b","content":Infinity}')
    with pytest.raises(ValueError):
        adapter.deserialize(
            b'{"destination":"b","content":"\\ud800"}')
    with pytest.raises(ValueError):
        adapter.deserialize(
            b'{"destination":"b","content":'
            + b"[" * 5000 + b"]" * 5000 + b"}")

    class EvilBytes(bytes):
        def __len__(self):
            return 1

    with pytest.raises(ValueError):
        adapter.deserialize(EvilBytes(
            b'{"destination":"b","content":"' + b"x" * 2000000 + b'"}'))
    with pytest.raises(ValueError):
        Message.from_dict(EvilDict(destination="b"))
    with pytest.raises(ValueError):
        Message.from_dict({"destination": "b",
                           "created_at": "9999-01-01T00:00:00"})
    loaded = Message.from_dict({
        "destination": "b",
        "headers": {"Authorization": SECRET},
        "metadata": {"api_key": SECRET},
        "content": {"api_key": SECRET},
    })
    assert SECRET not in repr(loaded.to_dict())
    with pytest.raises(ValueError):
        Message(source=SECRET, destination="b")
    with pytest.raises(ValueError):
        Message(destination=SECRET)


def test_history_file_symlink_dup_and_error_cap(tmp_path):
    target = tmp_path / "target.txt"
    target.write_text("ORIGINAL\n", encoding="utf-8")
    link = tmp_path / "hist.jsonl"
    os.symlink(target, link)
    bus = NetworkBus(history_path=str(link))
    bus.send(type="t", content="hi", source="a", destination="nowhere")
    assert target.read_text(encoding="utf-8") == "ORIGINAL\n"

    target2 = tmp_path / "target2.txt"
    target2.write_text("ORIG2\n", encoding="utf-8")
    hist = tmp_path / "hist2.jsonl"
    bus2 = NetworkBus(history_path=str(hist))
    bus2.send(type="t", content="hi", source="a", destination="nowhere")
    os.symlink(target2, str(hist) + ".tmp")
    bus2._rewrite_history()
    assert target2.read_text(encoding="utf-8") == "ORIG2\n"

    bad = tmp_path / "bad.jsonl"
    bad.write_text("notjson\n" * 50000, encoding="utf-8")
    bus3 = NetworkBus(history_path=str(bad))
    assert len(bus3._history_errors) <= 100

    dup = tmp_path / "dup.jsonl"
    dup.write_text(
        '{"destination":"ok","destination":"evil","content":NaN}\n',
        encoding="utf-8")
    bus4 = NetworkBus(history_path=str(dup))
    assert bus4._message_history == []


def test_route_tampered_pattern_and_lifecycle():
    class EvilPat(str):
        def endswith(self, suffix):
            raise RuntimeError(SECRET)

    bus = NetworkBus()
    route = Route(id="e", pattern="svc*",
                  protocol=ProtocolType.INTERNAL, adapter="internal")
    route.pattern = EvilPat("svc*")
    bus._routes = [route]
    out = bus.route(Message(destination="svc1"))
    assert out.status is MessageStatus.FAILED

    bus2 = NetworkBus()
    bus2.lifecycle = "banana"
    out2 = bus2.route(Message(destination="x"))
    assert out2.status is MessageStatus.FAILED
    assert SECRET not in str(out2.metadata)
