"""event-check-b 20261227: residual event shapes fail-closed."""
import pytest


def _bus():
    from src.kernels.event import EventBus
    return EventBus()


def test_subscribe_normalizes_type_and_refuses_garbage_binding():
    from src.kernels.event import Event
    bus = _bus(); got = []
    bus.subscribe(" task.done ", got.append)
    bus.publish(Event(type="task.done", source="s"))
    assert len(got) == 1
    for kwargs in ({"space_id": {"secret": 1}}, {"company_id": ["x"]},
                   {"correlation_id": {"x": 1}}, {"filters": "x"},
                   {"filters": [("k", "v")]}):
        bus.subscribe("task.done", got.append, **kwargs)
    assert len(bus.get_subscriptions()) == 1  # no fake-success rows


def test_tampered_bus_state_never_crashes_or_partials():
    from src.kernels.event import Event
    for name, tamper in [
        ("seq", lambda b: setattr(b, "_seq", "5")),
        ("maxhist", lambda b: setattr(b, "_max_history", "5")),
        ("subs-garbage", lambda b: setattr(
            b, "_subscriptions", {"task.done": ["junk"]})),
        ("subs-nondict", lambda b: setattr(b, "_subscriptions", "junk")),
        ("history-nondict", lambda b: setattr(b, "_event_history", "junk")),
        ("corr-nondict", lambda b: setattr(b, "_correlation_index", "junk")),
        ("dead-nondict", lambda b: setattr(b, "_dead_letters", "junk")),
        ("pinned-nondict", lambda b: setattr(b, "_pinned", "junk")),
        ("lock-garbage", lambda b: setattr(b, "_lock", "junk")),
    ]:
        bus = _bus(); tamper(bus)
        bus.publish(Event(type="task.done", source="s"))
        assert [e.type for e in bus.get_event_history()] == ["task.done"], name
        assert bus.stats()["event_history_size"] == 1, name


def test_tampered_entries_filtered_everywhere():
    from src.kernels.event import Event
    bus = _bus()
    bus.publish(Event(type="task.done", source="s", correlation_id="c1"))
    bus._event_history.append("junk")
    bus._correlation_index["c1"] = ["junk", bus._event_history[0]]
    bus._correlation_index["c2"] = "junkstring"
    bus._pinned = {"k": "junk", "ok": bus._event_history[0]}
    bus._dead_letters = ["junk"]
    assert [e.type for e in bus.get_event_history(event_type="task.done")] == ["task.done"]
    assert [e.type for e in bus.replay_since(None)] == ["task.done"]
    assert [e.type for e in bus.get_correlation_chain("c1")] == ["task.done"]
    assert bus.get_correlation_chain("c2") == []
    assert [e.type for e in bus.pinned_events()] == ["task.done"]
    assert bus.get_dead_letters() == []
    assert bus.retry_dead_letter(0) is False
    stats = bus.stats()
    assert stats["event_history_size"] == 1
    assert stats["dead_letters_total"] == 0
    bus.clear_history()
    assert bus.get_event_history() == []


def test_stats_and_dead_letter_flags_judged():
    from src.kernels.event import Event
    bus = _bus()
    bus.subscribe("task.done", lambda e: 1 / 0)
    bus._max_dead_letters = "5"
    bus.publish(Event(type="task.done", source="s"))
    assert len(bus.get_dead_letters()) == 1
    bus._dead_letters[0].resolved = True
    # garbage flag must not widen to resolved rows
    assert bus.get_dead_letters(unresolved_only="false") == []
    assert len(bus.get_dead_letters(unresolved_only=False)) == 1
    bus._seq = {"secret": 1}; bus.stream_id = {"secret": 2}
    bus._evicted_total = "x"
    stats = bus.stats()
    assert isinstance(stats["last_seq"], int)
    assert isinstance(stats["stream_id"], str) and "secret" not in stats["stream_id"]
    assert stats["evicted_total"] == 0


def test_ingest_signal_attribution_host_only():
    from src.kernels.event.signal_envelope import SignalRejected, ingest_signal
    bus = _bus(); got = []
    bus.subscribe("*", got.append)
    ingest_signal(bus, {"topic": "task.done", "source": "child", "payload": {
        "space_id": "sp1", "agent_id": "victim", "company_id": "co9",
        "task_id": "t9"}}, expected_space_id="sp1")
    assert got[0].space_id == "sp1"
    assert got[0].agent_id is None and got[0].company_id is None
    assert got[0].task_id is None
    # no host space: child-claimed space never lifts
    ingest_signal(bus, {"topic": "task.done", "source": "child",
                        "payload": {"space_id": "spX"}})
    assert got[1].space_id is None
    for bad_bus in (None, "junk", object()):
        with pytest.raises(SignalRejected):
            ingest_signal(bad_bus, {"topic": "task.done", "source": "c",
                                    "payload": {}})
