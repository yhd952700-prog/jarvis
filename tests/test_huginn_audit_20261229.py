from src.common.automation_value import (
    judged_event_propagation, event_may_propagate)


def test_same_space_fresh_node_propagates():
    assert judged_event_propagation(
        "space-a", "space-a", 0, [], "watcher") == "propagate"
    assert event_may_propagate(
        "space-a", "space-a", 3, ["watcher"], "notifier") is True


def test_cross_space_refused():
    # Huginn agents propagate along a directed graph; in Jarvis an
    # event must never cross a Space boundary by graph wiring.
    assert judged_event_propagation(
        "space-a", "space-b", 0, [], "watcher") == "refuse_cross_space"
    assert event_may_propagate(
        "space-a", "space-b", 0, [], "watcher") is False


def test_loop_and_hop_limit_refused():
    assert judged_event_propagation(
        "space-a", "space-a", 2, ["watcher", "notifier"],
        "watcher") == "refuse_loop"
    assert judged_event_propagation(
        "space-a", "space-a", 16, [], "watcher") == "refuse_hop_limit"
    assert judged_event_propagation(
        "space-a", "space-a", 15, [], "watcher") == "propagate"


def test_garbage_never_propagates():
    for args in [
            ("", "space-a", 0, [], "watcher"),
            ("space-a", None, 0, [], "watcher"),
            ("space-a", "space-a", True, [], "watcher"),
            ("space-a", "space-a", -1, [], "watcher"),
            ("space-a", "space-a", "0", [], "watcher"),
            ("space-a", "space-a", 0, "watcher", "notifier"),
            ("space-a", "space-a", 0, [1], "notifier"),
            ("space-a", "space-a", 0, [], "Watcher"),
            ("space-a", "space-a", 0, [], "")]:
        assert judged_event_propagation(*args) is None
        assert event_may_propagate(*args) is False
