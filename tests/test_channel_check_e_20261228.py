"""channel-check e guards (2026-12-28): residual second-identity shapes."""
from src.common import channel_value as cv


def test_channel_name_second_identity():
    assert cv.channel_key("telegram") == "telegram"
    assert cv.channel_key("whatsapp_business") == "whatsapp_business"
    for bad in ("team nu11", "lead human密alice", "alice•bob",
                "telegram•bot", "alice·bob"):
        assert cv.channel_key(bad) == "", bad
    assert cv.clean_enabled_save(
        {"team nu11": True, "telegram": True}, ["telegram"]) == {
        "telegram": True}


def test_sender_label_second_identity():
    for bad in ("team nu11", "lead human密alice", "【alice】",
                "alice•bob"):
        judged = cv.judge_inbound_fields({
            "channel": "telegram", "text": "hi",
            "sender_label": bad, "persisted_id": bad})
        assert judged["sender_label"] == "", bad
        assert judged["persisted_id"] == "", bad
    ok = cv.judge_inbound_fields({
        "channel": "telegram", "text": "hi",
        "sender_label": "Alice Smith"})
    assert ok["sender_label"] == "Alice Smith"
    ok = cv.judge_inbound_fields({
        "channel": "telegram", "text": "hi",
        "sender_label": "alice@example.com"})
    assert ok["sender_label"] == "alice@example.com"


def test_store_path_segment_second_identity():
    assert cv.store_path_or_none("docs/guide.txt") is not None
    assert cv.store_path_or_none("café.txt") is not None
    assert cv.store_path_or_none(
        "/home/hatch/workspace/channels.json") is not None
    assert cv.store_path_or_none("docs/password-manager") is not None
    for bad in ("docs/【alice】.txt", "docs/alice：bob.txt",
                "docs/team nu11.txt", "docs/lead human密alice.txt",
                "docs/alice•bob.txt"):
        assert cv.store_path_or_none(bad) is None, bad


def test_interaction_option_shadow_names():
    out = cv.clean_interaction_fields({"data": {
        "name": "cmd", "options": [
            {"name": "author", "value": "a"},
            {"name": "4uthor", "value": "b"},
            {"name": "【author】", "value": "c"},
            {"name": "team nu11", "value": 1},
            {"name": "alice•bob", "value": 2},
            {"name": "x", "value": 3}]}})
    assert out["options"] == {"author": "a", "x": 3}
