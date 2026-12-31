from src.common.chat_value import (
    judged_topic_message_route,
    topic_message_may_route,
)

BASE = dict(space_id="space-1", topic="release",
            sender_is_member=True, mentions=("bot-a",),
            space_members=("bot-a", "bot-b"), external=False,
            approved=False, history_kept=True)


def test_bound_topic_message_may_route():
    assert judged_topic_message_route(**BASE) == "route_to_topic"
    assert topic_message_may_route(**BASE) is True
    kw = {**BASE, "external": True, "approved": True}
    assert judged_topic_message_route(**kw) == "route_to_topic"


def test_no_topic_or_wildcard_refuses():
    # Zulip topic threading: no topic, no scattered broadcast.
    kw = {**BASE, "topic": ""}
    assert judged_topic_message_route(**kw) == "refuse_no_topic"
    kw = {**BASE, "topic": "*"}
    assert judged_topic_message_route(**kw) == \
        "refuse_wildcard_topic"
    assert topic_message_may_route(**kw) is False


def test_cross_space_mention_and_nonmember_refuse():
    kw = {**BASE, "mentions": ("outsider",)}
    assert judged_topic_message_route(**kw) == \
        "refuse_mention_outside_space"
    kw = {**BASE, "sender_is_member": False}
    assert judged_topic_message_route(**kw) == \
        "refuse_sender_not_member"


def test_external_unapproved_and_no_history_refuse():
    kw = {**BASE, "external": True}
    assert judged_topic_message_route(**kw) == \
        "refuse_external_needs_approval"
    kw = {**BASE, "history_kept": False}
    assert judged_topic_message_route(**kw) == \
        "refuse_history_not_kept"


def test_garbage_reads_none_never_routes():
    for bad in (None, 1, True, [], {}):
        kw = {**BASE, "topic": bad}
        assert judged_topic_message_route(**kw) is None
        assert topic_message_may_route(**kw) is False
    kw = {**BASE, "mentions": "bot-a"}
    assert judged_topic_message_route(**kw) is None
    kw = {**BASE, "mentions": ("bot-a", "bot-a")}
    assert judged_topic_message_route(**kw) is None
    kw = {**BASE, "external": 1}
    assert judged_topic_message_route(**kw) is None
