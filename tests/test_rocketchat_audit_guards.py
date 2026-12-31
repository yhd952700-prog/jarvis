from src.common.chat_value import (
    judged_omnichannel_conversation,
    omnichannel_conversation_may_route,
)

GOOD = dict(source="whatsapp", space_id="space-1", department="support",
            agent="bot-1", owner_sees_incoming=True,
            reply_basis_visible=True, auto_reply=False,
            auto_reply_rules=False, auto_reply_pausable=False,
            external_send_approved=True)


def test_good_routes():
    assert judged_omnichannel_conversation(**GOOD) == "route_conversation"
    assert omnichannel_conversation_may_route(**GOOD)


def test_hidden_incoming_or_basis_refused():
    assert judged_omnichannel_conversation(
        **{**GOOD, "owner_sees_incoming": False}) == \
        "refuse_owner_cannot_see_incoming"
    assert judged_omnichannel_conversation(
        **{**GOOD, "reply_basis_visible": False}) == \
        "refuse_reply_basis_hidden"


def test_auto_reply_needs_rules_and_pause():
    assert judged_omnichannel_conversation(
        **{**GOOD, "auto_reply": True}) == \
        "refuse_auto_reply_without_owner_rules"
    assert judged_omnichannel_conversation(
        **{**GOOD, "auto_reply": True, "auto_reply_rules": True}) == \
        "refuse_auto_reply_not_pausable"
    assert judged_omnichannel_conversation(
        **{**GOOD, "auto_reply": True, "auto_reply_rules": True,
           "auto_reply_pausable": True}) == "route_conversation"


def test_external_send_needs_approval_and_named_route():
    assert judged_omnichannel_conversation(
        **{**GOOD, "external_send_approved": False}) == \
        "refuse_external_send_unapproved"
    assert judged_omnichannel_conversation(
        **{**GOOD, "department": ""}) == "refuse_unnamed_department"
    assert judged_omnichannel_conversation(
        **{**GOOD, "agent": " "}) == "refuse_unnamed_agent"


def test_garbage_none_never_routes():
    for bad in ({"source": "carrier_pigeon"}, {"source": None},
                {"space_id": ""}, {"owner_sees_incoming": 1},
                {"auto_reply": "yes"}, {"department": 7}):
        assert judged_omnichannel_conversation(**{**GOOD, **bad}) is None
        assert not omnichannel_conversation_may_route(**{**GOOD, **bad})
