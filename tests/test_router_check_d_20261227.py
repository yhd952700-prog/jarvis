"""router-check-d guards: difficulty routing / network bus / device ring."""
import pytest


class _Store:
    def __init__(self, recs):
        self.recs = recs

    def list_models(self):
        return self.recs


def test_difficulty_saved_model_shapes():
    from src.ai.reasoned_reply import _DIFFICULTY_TARGETS, _find_saved_model

    hard = _DIFFICULTY_TARGETS["hard"]
    # enabled="false" must not route to a disabled saved model
    assert _find_saved_model(_Store(
        [{"id": "m1", "model": "muse-wonder", "enabled": "false"}]),
        hard) is None
    # container id/model/name never repr-match into a route
    assert _find_saved_model(_Store(
        [{"id": ["secret"], "model": ["muse-wonder"]}]), hard) is None
    assert _find_saved_model(_Store(
        [{"id": "m2", "name": ["Muse Wonder"]}]), hard) is None
    # huge id never rides into model_id
    assert _find_saved_model(_Store(
        [{"id": "x" * 100000, "model": "muse-wonder"}]), hard) is None
    # garbage record containers read as no saved model, no crash
    assert _find_saved_model(_Store("abc"), hard) is None
    assert _find_saved_model(_Store(
        {"id": "m1", "model": "muse-wonder"}), hard) is None
    # honest record still found
    rec = _find_saved_model(_Store(
        [{"id": "m1", "model": "muse-wonder", "enabled": True}]), hard)
    assert rec is not None and rec["id"] == "m1"


def test_network_message_route_shapes():
    from src.kernels.network import (
        Message, MessageStatus, NetworkBus, ProtocolType, Route)

    with pytest.raises(ValueError):
        Message(destination=["svc"])
    with pytest.raises(ValueError):
        Message(headers="abc")
    with pytest.raises(ValueError):
        Message(retry_count=True)
    with pytest.raises(ValueError):
        Message(max_retries="3")
    # value-string protocol normalizes instead of late .value crash
    assert Message(protocol="http").to_dict()["protocol"] == "http"
    with pytest.raises(ValueError):
        Message.from_dict("abc")
    with pytest.raises(ValueError) as exc:
        Message.from_dict({"protocol": ["secret"]})
    assert "secret" not in str(exc.value)
    with pytest.raises(ValueError):
        Route(id=["r"], pattern="*", protocol=ProtocolType.INTERNAL,
              adapter="internal", priority="high")
    bus = NetworkBus()
    bus.add_route(Route(id="r1", pattern="svc.*",
                        protocol=ProtocolType.INTERNAL,
                        adapter="internal", priority=1))
    # mutated garbage message fails closed, never crashes route()
    msg = Message(destination="svc.x")
    msg.destination = ["svc.x"]
    assert bus.route(msg).status is MessageStatus.FAILED
    msg2 = Message(destination="svc.x")
    msg2.metadata = "abc"
    assert bus.route(msg2).status is MessageStatus.FAILED
    # garbage lookups read empty, no unhashable crash
    assert bus.remove_route(["r1"]) is False
    assert bus.get_adapter(["http"]) is None
    import src.kernels.network as net
    assert net._is_valid_scope(["L1"]) is False


def test_device_ring_shapes(monkeypatch):
    import src.gateway.a2a as a2a
    import src.gateway.a2b as a2b

    state = {"devices": {"acct": {
        "d1": {"device_id": "d1", "active": "false",
               "last_seen": "2026-01-01", "last_active_at": "2026-01-02"},
        "d2": {"device_id": "d2", "active": True,
               "last_seen": "2026-01-01", "last_active_at": "2026-01-01"},
        "bad": "garbage",
        "bad2": {"device_id": ["secret"], "last_seen": "2026-01-03"},
    }}}
    monkeypatch.setattr(a2b, "load_state", lambda: state)
    monkeypatch.setattr(a2b, "save_state", lambda s: None)
    monkeypatch.setattr(a2a, "push_notice", lambda *a, **k: {"id": "n1"})
    out = a2b.route_notification("acct", "t", "b")
    # active="false" never beats the truly active device; garbage
    # device rows never ring and never crash the ring decision
    assert out["ring_device"] == "d2"
    assert "secret" not in str(out)
    with pytest.raises(ValueError):
        a2b.route_notification(["acct"], "t", "b")
    with pytest.raises(ValueError):
        a2b.route_notification("acct", ["t"], "b")
