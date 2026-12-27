"""queue-check b guards 20261227: PushHub queue shapes fail-closed."""
import math

from src.gateway.a2a import PushHub, _push_audience


class _Bus:
    def __init__(self):
        self.pinned = []
        self.published = []
        self.handler = None

    def pin_event(self, key, event):
        self.pinned.append((key, event))

    def publish(self, event):
        self.published.append(event)

    def subscribe(self, _topic, handler):
        self.handler = handler
        return "sub-1"

    def unsubscribe(self, _sub_id):
        pass

    def pinned_events(self):
        return [event for _key, event in self.pinned]


class _Viewer:
    is_root = False
    principal = "alice"


def test_push_hub_maxsize_shapes():
    for bad in ("abc", None, [], {}, math.nan, math.inf, True, 1.5):
        hub = PushHub(maxsize=bad, bus=_Bus())
        assert hub._maxsize == 100
    assert PushHub(maxsize=10**9, bus=_Bus())._maxsize <= 10000
    assert PushHub(maxsize=0, bus=_Bus())._maxsize == 1
    assert PushHub(maxsize=5, bus=_Bus())._maxsize == 5


def test_push_audience_shapes_no_repr_identity():
    # Bare string space_ids must never split into per-char spaces.
    aud = _push_audience({}, space_ids="space-1")
    assert aud is None or aud["space_ids"] == ["space-1"]
    aud = _push_audience({"owner": {"secret": "x"}, "space_id": ["s"],
                          "bot_id": {"b": 1}})
    assert aud is None
    assert _push_audience("junk") is None
    aud = _push_audience({}, space_ids=[{"a": 1}, 123, None, " s1 ", "s1"])
    assert aud == {"owner": "", "space_ids": ["s1"], "bot_id": ""}
    aud = _push_audience({"owner": " alice "}, space_ids=["s1"])
    assert aud["owner"] == "alice"


def test_event_visible_tampered_audience_fail_closed():
    hub = PushHub(maxsize=2, bus=_Bus())
    viewer = _Viewer()
    for aud in ({"owner": {"x": 1}}, {"space_ids": "abc"},
                {"bot_id": ["b"]}, {"owner": "alice", "space_ids": "s1"},
                "junk", []):
        assert hub.event_visible({"_audience": aud}, viewer) is False
    assert hub.event_visible({"_audience": {"owner": "alice"}}, viewer)
    assert hub.event_visible({"_audience": {"owner": "bob"}}, viewer) is False
    assert hub.event_visible("junk", viewer) is False


def test_to_push_event_garbage_metadata():
    class _Event:
        metadata = "junk"
        data = {}

    assert PushHub._to_push_event(_Event()) is None

    class _Event2:
        metadata = {"push_type": {"x": 1}, "push_at": ["t"],
                    "audience": {"owner": {"secret": "s"}}}
        data = "junk"

    assert PushHub._to_push_event(_Event2()) is None

    class _Event3:
        metadata = {"push_type": "notice", "push_at": "2026-01-01",
                    "audience": {"owner": "alice", "space_ids": "s1"}}
        data = {"token": "s", "ok": 1}

    event = PushHub._to_push_event(_Event3())
    assert event["type"] == "notice"
    assert event["_audience"]["space_ids"] == ["s1"]


def test_publish_garbage_shapes():
    bus = _Bus()
    hub = PushHub(maxsize=2, bus=bus)
    out = hub.publish({"x": 1}, {"a": 1})
    assert isinstance(out["type"], str) and out["type"]
    assert "x" not in out["type"]
    out = hub.publish("notice", "junk")
    assert out["data"] == {}
    out = hub.publish("notice", {"a": 1}, audience={"owner": {"s": 1}})
    assert "_audience" not in out
    assert bus.published[-1].metadata["audience"] == {}
    out = hub.publish("notice", {"a": 1}, audience="junk")
    assert out["data"] == {"a": 1}
    for key, _event in bus.pinned:
        assert "{" not in key and "'" not in key


def test_subscribe_replay_bounded_and_unsubscribe_garbage():
    bus = _Bus()
    hub = PushHub(maxsize=1, bus=bus)
    hub.publish("a.snapshot", {"n": 1})
    hub.publish("b.snapshot", {"n": 2})
    queue = hub.subscribe()
    assert queue.qsize() <= 1
    hub.unsubscribe(queue)
    hub.unsubscribe(["junk"])
    hub.unsubscribe(None)
