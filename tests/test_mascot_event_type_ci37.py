"""ci37-mascot (CI 52351514520): event types are not identities.

Legitimate dotted event types sharing stems with reserved
principals (session.open / user.cancel / agent.paused /
bot.status) were judged as agent ids and rejected, so
paused/listening/locked states never transitioned.  Identity
judgement must stay strict; event-type judgement keeps every
other bound.
"""
import pytest

from src.avatar_state.engine import AvatarEvent
from src.common.mascot_value import (
    mascot_event_type_or_none, mascot_id_or_none)

LEGIT_TYPES = [
    "session.open", "user.activity", "user.ack", "user.retry",
    "user.cancel", "agent.paused", "agent.resumed", "bot.status",
    "approval.requested", "connection.lost", "msg.sent",
    "tool.start", "task.done",
]


@pytest.mark.parametrize("event_type", LEGIT_TYPES)
def test_legit_event_types_accepted(event_type):
    assert mascot_event_type_or_none(event_type) == event_type
    assert AvatarEvent(agent_id="emp-1", type=event_type).type == event_type


@pytest.mark.parametrize("bad_id", [
    "agent.alice", "session.open", "user.cancel", "bot.status",
    "con.txt", "agent:alice",
])
def test_identity_judgement_stays_strict(bad_id):
    assert mascot_id_or_none(bad_id) is None
    with pytest.raises(ValueError):
        AvatarEvent(agent_id=bad_id, type="task.done")


@pytest.mark.parametrize("bad_type", [
    "", "  ", "a/b", "a\\b", "task.done.", "a\nb", "a\tb",
    None, 123, True, ["task.done"], "x" * 201,
])
def test_event_type_bounds_still_apply(bad_type):
    assert mascot_event_type_or_none(bad_type) is None


def test_clarification_task_id_without_principal_is_well_formed():
    from src.ai.jarvis import JarvisAssistant

    bot = object.__new__(JarvisAssistant)
    bot.turn = 3
    bot._note_clarification("提醒设在几点？")
    task_id = bot._pending_clarification_meta["task_id"]
    assert "::" not in task_id
    assert mascot_id_or_none(task_id) == task_id
