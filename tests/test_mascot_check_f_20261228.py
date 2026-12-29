"""mascot-check-f: event-type shape, payload filler/unsafe int,
activity shadow keys, garbage-prefix cheap prescreen."""
from src.common.mascot_value import (
    activity_or_none, collaborators_or_empty, detail_or_empty,
    mascot_event_type_or_none, payload_or_none, seen_ids_or_empty)


def test_event_type_entity_injection_edge_refused():
    for bad in ("alice&ampbob", "alice&copybob", "alice;bob",
                "alice|bob", "alice?bob", "alice,bob", ".alice",
                "[alice]", "(alice)", "alice..bob", "-alice"):
        assert mascot_event_type_or_none(bad) is None, bad
    for good in ("session.open", "user.cancel", "agent.paused",
                 "bot.status", "task.done", "tool.start"):
        assert mascot_event_type_or_none(good) == good


def test_payload_filler_and_unsafe_int_refused():
    assert payload_or_none({"note": "alice\u2800bob"}) is None
    assert payload_or_none({"note": "\u2800\u3164"}) is None
    assert payload_or_none({"a": ["x\ufffc"]}) is None
    assert detail_or_empty({"note": "alice\u2800"}) == {}
    assert payload_or_none({"n": 9007199254740993}) is None
    assert payload_or_none({"n": -9007199254740993}) is None
    assert payload_or_none({"n": 9007199254740991}) == {
        "n": 9007199254740991}
    assert payload_or_none({"note": "!!!"}) == {"note": "!!!"}


def test_activity_shadow_keys_read_true_fields():
    judged = activity_or_none({
        "Type": "collaborating", "Collaborators": ["alice"],
        "Task_Id": "t1", "Step": "hi"})
    assert judged == {"type": "collaborating",
                      "collaborators": ["alice"],
                      "task_id": "t1", "step": "hi"}
    judged = activity_or_none({
        "type": "collaborating",
        "ｃollaborators": ["alice"], "ｔask_id": "t2"})
    assert judged["collaborators"] == ["alice"]
    assert judged["task_id"] == "t2"
    # Duplicate folded keys never silently pick one spelling.
    assert activity_or_none({
        "type": "collaborating", "collaborators": ["alice"],
        "Collaborators": ["bob"]}) is None


def test_garbage_prefix_cheap_rows_do_not_hide_real_ids():
    garbage = [f"bad;{i}" for i in range(10001)]
    assert collaborators_or_empty(garbage + ["alice"]) == ["alice"]
    garbage = [f"bad|{i}" for i in range(200001)]
    assert seen_ids_or_empty(garbage + ["alice"]) == ["alice"]
    garbage = [f"alice&amp{i}" for i in range(10001)]
    assert collaborators_or_empty(garbage + ["bob"]) == ["bob"]
