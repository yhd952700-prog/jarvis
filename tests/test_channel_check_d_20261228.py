"""channel-check d guards (2026-12-28): residual edge/garbage shapes."""
from src.common import channel_value as cv

SECRET = "sk-" + "B" * 40


def test_channel_edge_encoded_injection_identity():
    assert cv.channel_key("whatsapp_business") == "whatsapp_business"
    assert cv.channel_key(" Telegram ") == "telegram"
    for bad in (".telegram", "(telegram)", "[telegram]", "telegram,",
                "telegram!", "-telegram", "telegram-", "a..b",
                "&#116;elegram", "%74elegram", "(null)", "conin$",
                "telegram;rm", "telegram|bot", "telegram?x=1",
                "\u00a0telegram", "telegram\u3000"):
        assert cv.channel_key(bad) == "", bad


def test_garbage_prefix_never_hides_true_rows():
    enabled = {f"junk{i}": True for i in range(1000)}
    enabled["telegram"] = True
    assert cv.clean_enabled_save(enabled, ["telegram"]) == {
        "telegram": True}
    deny = {f"junk{i}": True for i in range(1000)}
    deny.update({"telegram": True, "Telegram": False})
    assert cv.clean_enabled_save(deny, ["telegram"]) == {
        "telegram": False}
    white = {f"junk{i}": ["1"] for i in range(1000)}
    white["telegram"] = ["111"]
    assert cv.clean_whitelist_map(white, ["telegram"]) == {
        "telegram": ["111"]}
    assert cv.clean_enabled_save(
        {"telegram": True},
        [None] * 1000 + ["telegram"]) == {"telegram": True}
    assert cv.clean_whitelist_map(
        {"telegram": [None] * 10000 + ["111"]},
        ["telegram"]) == {"telegram": ["111"]}
    embed = cv.clean_embed_dict({"fields": (
        [{"name": "", "value": ""}] * 25
        + [{"name": "a", "value": "b"}])})
    assert embed["fields"] == [
        {"name": "a", "value": "b", "inline": False}]
    out = cv.clean_interaction_fields({"data": {"name": "cmd", "options": (
        [{"name": "", "value": 1}] * 25
        + [{"name": "x", "value": 2}])}})
    assert out["options"] == {"x": 2}
    assert cv.fetch_params_or_none(5, 10, None, ["message"] * 101) == {
        "timeout": 5, "limit": 10, "allowed_updates": ["message"]}


def test_split_encoded_secret_never_rides():
    for bad in ("s,k-" + "B" * 40, "s(k-" + "B" * 40,
                "&#115;k-" + "B" * 40, "%73k-" + "B" * 40):
        card = cv.approval_card_fields(
            {"approval_id": "a1", "title": bad})
        assert "B" * 40 not in card["title"]
        assert "title" not in cv.clean_embed_dict({"title": bad})
        out = cv.clean_interaction_fields({"data": {
            "name": "cmd", "options": [{"name": "x", "value": bad}]}})
        assert out["options"] == {}
    assert cv.approval_card_fields(
        {"approval_id": "a1", "title": "100% coverage"})["title"] == (
        "100% coverage")


def test_inbound_edge_encoded_identity():
    for bad in (".alice", "(alice)", "&#97;lice", "%61lice",
                "alice:ads.txt", "alice,", "a..b", "conin$",
                "(null)", "alice;bob"):
        judged = cv.judge_inbound_fields({
            "channel": "telegram", "text": "hi", "space_id": bad,
            "employee_id": bad, "external_sender_id": bad,
            "session_id": bad, "conversation_id": bad})
        assert judged["space_id"] == "", bad
        assert judged["employee_id"] == "jarvis", bad
        assert judged["external_sender_id"] == "", bad
        assert judged["session_id"] == "", bad
        assert judged["conversation_id"] == "", bad
    # whatsapp-check配套: real phone JID canonicalizes to
    # whatsapp:+<digits>; conversation is a group JID, not a
    # Telegram negative chat id.
    ok = cv.judge_inbound_fields({
        "channel": "whatsapp", "text": "hi", "space_id": "team-1",
        "employee_id": "alice",
        "external_sender_id": "15551234567@c.us",
        "session_id": "telegram:123",
        "conversation_id": "120363012345678901@g.us"})
    assert ok["space_id"] == "team-1"
    assert ok["external_sender_id"] == "whatsapp:+15551234567"
    assert ok["conversation_id"] == "120363012345678901@g.us"


def test_id_shadow_blank_leading_zero():
    assert cv.channel_id_or_none("12345") == "12345"
    assert cv.telegram_target_or_none("-100123") == "-100123"
    for bad in ("00123", "0", "000", "\u00a0123", "123\u3000"):
        assert cv.channel_id_or_none(bad) is None, bad
    for bad in ("-0", "00123", "-00123", "0", "\u00a0123"):
        assert cv.telegram_target_or_none(bad) is None, bad
    assert cv.credential_or_none("tok-abc_123") == "tok-abc_123"
    assert cv.credential_or_none("\u00a0tok123") is None
    assert cv.credential_or_none("tok123\u3000") is None


def test_embed_interaction_residual():
    assert "timestamp" not in cv.clean_embed_dict(
        {"timestamp": "not-a-date; evil"})
    assert cv.clean_embed_dict(
        {"timestamp": "2026-12-28T00:00:00Z"})["timestamp"] == (
        "2026-12-28T00:00:00Z")
    assert cv.clean_embed_dict({"title": "t", "color": 0})["color"] == 0
    assert cv.clean_embed_dict({"color": 0}) == {"type": "rich"}
    assert cv.clean_interaction_fields({"type": 10 ** 100})["type"] == 0
    assert cv.clean_interaction_fields(
        {"type": 2})["type"] == 2
    assert cv.clean_interaction_fields(
        {"data": {"name": SECRET}})["command_name"] == ""
