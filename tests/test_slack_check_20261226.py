"""slack-check 20261226 守卫：Slack 适配器本体判定。

登记 docs/SLACK-CHECK-20261226.md。离线 mock _api_call，
不发真请求；写面用 stub 审批门（审批本体另有守卫）。
"""
import pytest

from src.integrations.slack_adapter import (
    SlackAdapter, SlackMessage,
    SlackMessageType, SlackUser,
)
from src.integrations.base_adapter import (
    AuthType, IntegrationConfig,
)


class _Gate:
    def require(self, *a, **k):
        pass


def _adapter(ret=None):
    config = IntegrationConfig(
        name="slack", base_url="https://slack.com/api",
        auth_type=AuthType.BEARER_TOKEN, api_key="xoxb-x",
        webhook_secret="secret")
    ad = SlackAdapter(config)
    ad.set_central_approval_gate(_Gate())
    calls = []

    def fake(method, params=None, http_method="POST"):
        calls.append((method, params))
        return ret if ret is not None else {"ok": True}

    ad._api_call = fake
    return ad, calls


def test_connect_identity_cleaning():
    ad, _ = _adapter({"ok": "false", "user_id": "U1"})
    with pytest.raises(Exception):
        ad.connect()
    ad, _ = _adapter({"ok": True, "user_id": ["U"],
                      "team_id": "T1"})
    with pytest.raises(Exception):
        ad.connect()
    assert ad._bot_user_id is None
    ad, _ = _adapter({"ok": True, "user_id": "U1",
                      "team_id": {"x": 1}, "user": ["b"]})
    assert ad.connect() is True
    assert ad._bot_user_id == "U1"
    assert ad._team_id is None


def test_write_shape_zero_call():
    ad, calls = _adapter()
    for fn in (
            lambda: SlackMessage(channel=["C"], text="hi"),
            lambda: SlackMessage(channel="C", text={"x": 1}),
            lambda: SlackMessage(
                channel="C", text="hi",
                extra={"channel": "EVIL"}),
            lambda: SlackMessage(
                channel="C", text="hi",
                extra={"approval_id": "A1"}),
            lambda: SlackMessage(
                channel="C", text="hi", blocks="x"),
            lambda: SlackMessage(
                channel="C", text="hi",
                message_type="text"),
            lambda: ad.send_message(SlackMessage(
                channel="C", text="hi",
                message_type=SlackMessageType.EPHEMERAL)),
            lambda: ad.update_message("C", {"x": 1}, "t"),
            lambda: ad.delete_message(["C"], "1.2"),
            lambda: ad.upload_file("C1", "notbytes", "f.txt"),
            lambda: ad.upload_file([], b"x", "f.txt"),
            lambda: ad.upload_file("C1", b"x", ["f.txt"]),
            lambda: ad.get_file_info(["F1"]),
            lambda: ad.get_user_info(["U1"]),
            lambda: ad.lookup_user_by_email("not-email"),
            lambda: ad.list_users(limit="x"),
            lambda: ad.list_users(limit=True),
            lambda: ad.list_users(cursor=["c"]),
            lambda: ad.list_channels(
                channel_type="public_channel"),
            lambda: ad.get_channel_history(
                "C", oldest={"x": 1}),
            lambda: ad.register_webhook(["n"], "https://h/x"),
            lambda: ad.register_webhook(
                "n", "javascript:alert(1)"),
            lambda: ad.register_webhook(
                "n", "http://hooks.example/x"),
            lambda: ad.send_via_webhook(["n"], "hi"),
    ):
        with pytest.raises((ValueError, Exception)):
            fn()
    assert calls == []


def test_send_and_upload_payload_clean():
    ad, calls = _adapter()
    ad.send_text("#general", "hi\nthere")
    assert calls[-1] == ("chat.postMessage", {
        "channel": "#general", "text": "hi\nthere"})
    ad.upload_file("C1", b"data", "f.txt")
    assert calls[-1][0] == "files.upload"
    assert calls[-1][1]["channels"] == "C1"


def test_read_rows_cleaning():
    ret = {
        "ok": True,
        "members": [
            {"id": "U1", "name": "n", "is_bot": "false",
             "is_admin": "false",
             "profile": {"real_name": ["r"],
                         "email": 123,
                         "image_512": "javascript:x"}},
            "junk",
            {"id": ["U2"], "name": "x"},
        ],
        "channels": [{"id": "C1"}, "junk"],
        "messages": [{"text": "hi"}, 42],
        "response_metadata": {"next_cursor": 123},
    }
    ad, _ = _adapter(ret)
    users, cursor = ad.list_users()
    assert [u.id for u in users] == ["U1"]
    assert users[0].is_bot is False
    assert users[0].is_admin is False
    assert users[0].avatar_url == ""
    assert cursor is None
    channels, _ = ad.list_channels()
    assert channels == [{"id": "C1"}]
    messages, _ = ad.get_channel_history("C1")
    assert messages == [{"text": "hi"}]


def test_user_direct_construct_cleaning():
    user = SlackUser(
        id="U1", name={"x": 1}, is_bot="false",
        avatar_url="javascript:x", extra={"a": {"b": 1}})
    assert user.name == "" and user.is_bot is False
    assert user.avatar_url == ""
    with pytest.raises(ValueError):
        SlackUser(id=["U1"], name="n")


def test_parse_payloads_cleaning():
    ad, _ = _adapter()
    assert ad.parse_webhook_payload(["x"]) is None
    assert ad.parse_webhook_payload(
        {"event": "junk"}) is None
    msg = ad.parse_webhook_payload({"event": {
        "type": "message", "channel": "C1",
        "text": {"x": 1}, "user": 123, "ts": {}}})
    assert msg.channel == "C1" and msg.text == ""
    assert msg.user is None and msg.ts is None
    comps = ad.parse_interactive_payload({
        "actions": [{"action_id": "a1"}, "junk",
                    {"action_id": ["x"]}],
        "user": {"id": ["U"]},
        "response_url": "javascript:x"})
    assert [c.action_id for c in comps] == ["a1"]
    assert comps[0].user_id == ""
    assert comps[0].response_url == ""
    assert ad.parse_interactive_payload(["x"]) == []


def test_verify_signature_timestamp_shape():
    import time
    ad, _ = _adapter()
    assert ad.verify_webhook_signature(
        "b", "v0=x", str(time.time())) is False
    assert ad.verify_webhook_signature(
        "b", "v0=x", "junk") is False
    assert ad.verify_webhook_signature(
        b"b", "v0=x", str(int(time.time()))) is False
