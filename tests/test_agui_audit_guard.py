from src.common.event_value import (
    agui_event_may_emit,
    judged_agui_event,
)

OPEN = dict(run_open=True, terminal_seen=False,
            open_ids=("msg-1",), snapshot_seen=True)


def test_known_events_inside_open_run_emit():
    for event in ("RUN_STARTED", "TEXT_MESSAGE_CONTENT",
                  "TOOL_CALL_START", "STATE_DELTA", "RUN_FINISHED",
                  "RUN_ERROR"):
        assert judged_agui_event(event, **OPEN) == "emit"
        assert agui_event_may_emit(event, **OPEN) is True


def test_nothing_emits_after_terminal_or_outside_run():
    after = {**OPEN, "terminal_seen": True}
    assert judged_agui_event("TEXT_MESSAGE_CONTENT", **after) == \
        "refuse_after_terminal"
    assert judged_agui_event("RUN_FINISHED", **after) == \
        "refuse_after_terminal"
    closed = {**OPEN, "run_open": False}
    assert judged_agui_event("TEXT_MESSAGE_START", **closed) == \
        "refuse_no_open_run"
    assert agui_event_may_emit("TEXT_MESSAGE_START", **closed) is False


def test_content_and_end_must_pair_with_open_id():
    assert judged_agui_event(
        "TEXT_MESSAGE_CONTENT", **OPEN, event_id="msg-1") == "emit"
    assert judged_agui_event(
        "TEXT_MESSAGE_CONTENT", **OPEN, event_id="msg-9") == \
        "refuse_unpaired_id"
    assert judged_agui_event(
        "TOOL_CALL_END", **OPEN, event_id="tool-9") == \
        "refuse_unpaired_id"


def test_delta_needs_snapshot_and_unknown_refused():
    no_snap = {**OPEN, "snapshot_seen": False}
    assert judged_agui_event("STATE_DELTA", **no_snap) == \
        "refuse_delta_without_snapshot"
    assert judged_agui_event("STATE_SNAPSHOT", **no_snap) == "emit"
    assert judged_agui_event("CUSTOM_RAW", **OPEN) == \
        "refuse_unknown_event"
    assert judged_agui_event(None, **OPEN) is None
    assert judged_agui_event("RUN_STARTED", run_open="yes",
                             terminal_seen=False) is None
    assert agui_event_may_emit(None, **OPEN) is False
