"""event-check 20261227: event bus/envelope/gateway shapes fail-closed."""


def _bus_with(n=3):
    from src.kernels.event import Event, EventBus
    bus = EventBus()
    for i in range(n):
        bus.publish(Event(type=f"e{i}", source="s"))
    return bus


def test_history_limit_and_max_history_bounded():
    from src.kernels.event import EventBus
    bus = _bus_with()
    assert bus.get_event_history(limit=0) == []
    assert bus.get_event_history(limit=-1) == []
    for bad in ("2", True, None, float("nan"), {"x": 1}, [2]):
        assert bus.get_event_history(limit=bad) == [], bad
    assert [e.type for e in bus.get_event_history(limit=2)] == ["e1", "e2"]
    assert len(bus.get_event_history(limit=10 ** 9)) == 3
    for bad in ("abc", float("inf"), None, True, {"x": 1}):
        assert EventBus(max_history=bad)._max_history == 10000, bad
    assert EventBus(max_history=10 ** 12)._max_history <= 100000
    assert EventBus(max_history=3)._max_history == 3
    # garbage filters never crash / widen
    assert bus.get_event_history(correlation_id={"x": 1}) == []
    assert bus.get_event_history(event_type=["e1"]) == []
    assert bus.get_event_history(since="yesterday") == []
    assert bus.get_correlation_chain({"x": 1}) == []
    assert bus.get_subscriptions(["x"]) == []


def test_event_shape_judged_no_repr_riding():
    from src.kernels.event import Event, EventScope
    e = Event(type="x", source="s",
              data={"space_id": {"secret": "LEAK"}, "company_id": ["c"]})
    assert e.space_id is None and e.company_id is None
    e2 = Event(type=["approval.x"], source={"secret": "LEAK"},
               space_id=["sp"], metadata="k", tags="abc",
               correlation_id={"secret": "LEAK"}, scope="L9",
               priority=["critical"], timestamp="now")
    assert e2.type == "" and e2.source == "" and e2.space_id is None
    assert e2.metadata == {} and e2.tags == set()
    assert isinstance(e2.correlation_id, str) and "LEAK" not in e2.correlation_id
    assert e2.scope is EventScope.L7  # garbage scope fail-closed
    assert e2.is_approval is False
    assert e2.with_correlation("c1").correlation_id == "c1"
    ok = Event(type="task.done", source="s", tags=["a", "b", 3],
               metadata={"k": 1}, data={"space_id": "sp1"})
    assert ok.space_id == "sp1" and ok.tags == {"a", "b"}


def test_subscription_flags_only_true_scope_fail_closed():
    from src.kernels.event import Event, EventBus
    bus = EventBus()
    got = []
    bus.subscribe("*", got.append, space_id="sp1",
                  approval_authority="false")
    bus.publish(Event(type="approval.granted", source="s",
                      data={"space_id": "sp1"}))
    assert got == []  # "false" never grants approval authority
    bus2 = EventBus()
    got2 = []
    bus2.subscribe("*", got2.append)
    bus2._subscriptions["*"][0].active = "false"
    bus2.publish(Event(type="x", source="s"))
    assert got2 == []
    # garbage scope / filters / binding: no crash, no widening
    bus3 = EventBus()
    got3 = []
    bus3.subscribe("*", got3.append, scope="L9")
    bus3.subscribe("*", got3.append, filters="k")
    bus3.subscribe("*", got3.append, space_id={"secret": "LEAK"})
    from src.kernels.event import EventScope
    bus3.publish(Event(type="x", source="s", metadata={"k": 1},
                       scope=EventScope.L1))
    assert got3 == []  # garbage scope reads L0, blocks L1 event
    import pytest
    with pytest.raises(ValueError):
        bus3.subscribe("*", "not-callable")
    with pytest.raises(ValueError):
        bus3.subscribe(["x"], got3.append)


def test_publish_garbage_neutral_no_partial_state():
    import pytest
    from src.kernels.event import Event
    bus = _bus_with(1)
    seq_before = bus.stats()["last_seq"]
    for bad in ({"type": "x"}, None, "x", Event(type="", source="s"),
                Event(type=["x"], source="s")):
        with pytest.raises(ValueError):
            bus.publish(bad)
    assert bus.stats()["last_seq"] == seq_before
    assert [e.type for e in bus.get_event_history(limit=10)] == ["e0"]
    # tampered after construction is re-judged at publish
    e = Event(type="x", source="s")
    e.space_id = {"secret": "LEAK"}
    e.scope = "L9"
    bus.publish(e)
    assert e.space_id is None
    assert "LEAK" not in repr(bus.get_event_history(limit=10)[-1].space_id)


def test_cursor_pin_retry_judged():
    from src.kernels.event import Event, EventBus, stream_cursor_seq
    assert stream_cursor_seq("abc", "abc:42") == 42
    for raw in ("abc:+5", "abc:٥", "abc: 5", "abc:5 ", "abc:５"):
        assert stream_cursor_seq("abc", raw) is None, raw
    bus = EventBus()
    assert bus.pin_event({"secret": "LEAK"}, Event(type="x", source="s")) is False
    assert bus.pin_event("k", {"not": "event"}) is False
    assert bus.pin_event("k" * 100000, Event(type="x", source="s")) is False
    for i in range(1100):
        assert bus.pin_event(f"k{i}", Event(type="x", source="s")) is True
    assert len(bus.pinned_events()) <= 1024
    bus2 = EventBus()
    bus2.subscribe("*", lambda e: (_ for _ in ()).throw(RuntimeError("x")))
    bus2.publish(Event(type="x", source="s"))
    for bad in (0.5, True, "0", None, {"x": 1}):
        assert bus2.retry_dead_letter(bad) is False, bad
    assert bus2.get_dead_letters(unresolved_only="false") != []


def test_signal_envelope_garbage_rejected():
    import pytest
    from src.kernels.event.signal_envelope import (
        SignalRejected, validate_envelope)
    base = {"topic": "a.b", "source": "s"}
    for patch in ({"priority": []}, {"priority": "urgent"},
                  {"correlation_id": {"secret": "LEAK"}},
                  {"payload": {"v": float("nan")}},
                  {"payload": {"v": float("inf")}},
                  {"payload": {1: "x"}},
                  {"source": "s" * 100000},
                  {"topic": "a." + "b" * 100000}):
        with pytest.raises(SignalRejected):
            validate_envelope({**base, **patch})
    ok = validate_envelope({**base, "correlation_id": "c1",
                            "payload": {"space_id": "sp1"}})
    assert ok["correlation_id"] == "c1"


def test_gateway_belongs_caller_summarize_no_repr():
    from src.gateway.events import _belongs_to, _caller, _summarize
    from src.kernels.event import Event
    assert _belongs_to(Event(type="x", source="other", data={}), "") is False
    assert _belongs_to(Event(type="x", source="", data=None), "") is False
    assert _belongs_to(
        Event(type="x", source="other",
              data={"principal": {"secret": "LEAK"}}), "x") is False
    assert _belongs_to(
        Event(type="x", source="other", data={"principal": "me"}),
        "me") is True

    class P:
        sub = {"secret": "LEAK"}
        metadata = {"scope": ["L0"]}
    subject, sovereign = _caller(P())
    assert subject == "" and sovereign is False
    e = Event(type="x", source="s")
    e.scope = {"secret": "LEAK"}
    e.priority = ["p"]
    e.correlation_id = {"secret": "LEAK"}
    e.timestamp = "now"
    summary = _summarize(e)
    assert "LEAK" not in repr(summary)
    assert summary["id"] == "" and summary["timestamp"] == ""
