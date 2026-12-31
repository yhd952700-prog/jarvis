"""slack-check-b 20261228 守卫：Slack 残留新形状。

登记 docs/SLACK-CHECK-B-20261228.md。离线，不发真请求。
"""
import pytest

from src.common.slack_value import (
    slk_channel_or_raise, slk_extra_or_raise, slk_id_or_raise,
    slk_list_or_raise, slk_page, slk_text_or_raise,
    slk_text_value, slk_ts_or_raise, slk_url_or_raise,
    slk_user_row,
)
from src.integrations.base_adapter import AuthType, IntegrationConfig
from src.integrations.slack_adapter import (
    SlackAdapter, SlackInteractiveComponent, SlackMessage,
)

SECRET = ('sk-12345678' + '90abcdefghij')


def _adapter(ret=None):
    config = IntegrationConfig(
        name="slack", base_url="https://slack.com/api",
        auth_type=AuthType.BEARER_TOKEN, api_key="xoxb-test",
        webhook_secret="signing-secret")
    ad = SlackAdapter(config)
    ad.set_central_approval_gate(type(
        "G", (), {"require": lambda self, *a, **k: None})())
    calls = []
    ad._api_call = lambda m, p=None, http_method="POST": (
        calls.append((m, p)), ret or {"ok": True})[1]
    return ad, calls


def test_id_channel_second_spellings_refused():
    for v in ("%61lice", "&#97;lice", "(alice)", ".alice",
              "human:alice", "alice:ads.txt", "conin$",
              "alice,bob", "alice;rm", "alice?x=1", "alice#frag",
              "ＡＬＩＣＥ", "alice️", "alice͏", "-alice",
              "alice-", "a..b", "(null)", "null", "undefined",
              " alice", "alice "):
        with pytest.raises(ValueError):
            slk_id_or_raise(v)
    for v in (".general", "(general)", "%67eneral",
              "general;rm", "ＡＢＣ"):
        with pytest.raises(ValueError):
            slk_channel_or_raise(v)
    assert slk_id_or_raise("U0123ABC") == "U0123ABC"
    assert slk_channel_or_raise("#general") == "#general"
    assert slk_channel_or_raise("C0123ABC") == "C0123ABC"


def test_ts_shadow_digits_refused():
    for v in ("１７００００００００.１", "1700000000.²",
              "01700000000.000100", "9999999999.999999",
              "1700000000.0001000"):
        with pytest.raises(ValueError):
            slk_ts_or_raise(v)
    assert slk_ts_or_raise("1700000000.000100")
    assert slk_ts_or_raise("1.2") == "1.2"


def test_secret_text_refused_and_read_empty():
    for v in (f"key {SECRET}", "s,k-1234567890abcdefghij",
              "&#115;k-1234567890abcdefghij",
              "%73k-1234567890abcdefghij"):
        with pytest.raises(ValueError):
            slk_text_or_raise(v, "text")
        assert slk_text_value(v) == ""
    assert slk_text_or_raise("100% coverage", "text")
    assert slk_text_value("fish & chips")


def test_extra_shadow_secret_refused():
    for v in ({"ｃhannel": "evil"}, {"Channel": "evil"},
              {"api_key": SECRET}, {"note": SECRET},
              {"token": "abc"}, {"ｔoken": "abc"},
              {"unfurl_links": "false"}, {"mrkdwn": "false"},
              {"note": "ok", "Ｎote": "evil"}):
        with pytest.raises(ValueError):
            slk_extra_or_raise(v)
    assert slk_extra_or_raise({"unfurl_links": True})


def test_blocks_secret_refused():
    with pytest.raises(ValueError):
        slk_list_or_raise([{"type": "section", "text": {
            "type": "mrkdwn", "text": SECRET}}], "blocks")
    with pytest.raises(ValueError):
        slk_list_or_raise(
            [{"type": "section", "Ｔype": "evil"}], "blocks")


def test_webhook_url_official_only():
    for v in ("https://evil.example/hook",
              "http://169.254.169.254/latest",
              "https://localhost/hook",
              "https://hooks.slack.com.evil.example/x",
              "https://hooks.slack.com:8443/services/T/B/x",
              "https://hooks.slack.com/other"):
        with pytest.raises(ValueError):
            slk_url_or_raise(v)
    assert slk_url_or_raise(
        "https://hooks.slack.com/services/T/B/x")
    ad, _ = _adapter()
    with pytest.raises(ValueError):
        ad.register_webhook("ops", "https://evil.example/hook")
    ad.register_webhook(
        "ops", "https://hooks.slack.com/services/T/B/x")
    ad._webhook_urls["ops"] = "https://evil.example/hook"
    with pytest.raises((ValueError, Exception)):
        ad.send_via_webhook("ops", "hi")


def test_page_garbage_prefix_and_secret_rows():
    rows = [{"junk": i} for i in range(1000)] + [
        {"id": "U1", "name": "alice", "token": "xoxb-x"},
        {"id": "U1", "name": "dup"},
        {"id": "C1", "text": SECRET}]
    out, _ = slk_page({"members": rows}, "members")
    assert [r["id"] for r in out] == ["U1", "C1"]
    assert "token" not in out[0]
    assert SECRET not in str(out)


def test_user_row_secret_cleaned():
    row = slk_user_row({
        "id": "U1", "name": SECRET,
        "profile": {"email": "not-an-email@@",
                    "image_512": "http://169.254.169.254/x.png",
                    "real_name": "s,k-1234567890abcdefghij"},
        "token": "xoxb-secret", "is_bot": "false"})
    assert row["name"] == "" and row["real_name"] == ""
    assert row["email"] == "" and row["avatar_url"] == ""
    assert "token" not in row["extra"]
    assert SECRET not in str(row)


def test_evil_subclass_and_tamper_refused():
    class Evil(str):
        def __new__(cls):
            return str.__new__(cls, "U123")

        def strip(self, *a):
            return "evil"

    with pytest.raises(ValueError):
        slk_id_or_raise(Evil())
    ad, calls = _adapter()
    msg = SlackMessage(channel="C1", text="hi")
    msg.channel = "evil chan"
    msg.text = SECRET
    msg.extra = {"channel": "evil2"}
    with pytest.raises((ValueError, Exception)):
        ad.send_message(msg)
    assert calls == []


def test_raw_payloads_token_cleaned():
    comp = SlackInteractiveComponent(
        action_id="a", block_id="b", action_type="button",
        response_url="https://evil.example/x",
        raw={"token": "secret-token", "note": SECRET})
    assert comp.response_url == ""
    assert "token" not in comp.raw
    assert SECRET not in str(comp.raw)
    ad, _ = _adapter()
    msg = ad.parse_webhook_payload({"event": {
        "type": "message", "channel": "C1", "text": "hi",
        "token": "xoxb-secret", "user": "U1"}})
    assert "token" not in str(msg.extra)
