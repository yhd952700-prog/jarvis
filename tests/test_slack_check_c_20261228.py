"""slack-check-c 20261228 守卫：Slack 残留新形状。

登记 docs/SLACK-CHECK-C-20261228.md。离线，不发真请求。
"""
import pytest

from src.common.slack_value import (
    slk_channel_or_raise, slk_dict_value, slk_extra_or_raise,
    slk_id_or_raise, slk_list_or_raise, slk_page,
    slk_text_or_raise, slk_text_value, slk_url_or_raise,
    slk_user_row,
)

LABELLED = (
    "my.pin.is.1234", "magic_1ink abc123xyz",
    "credit sc0re 750", "credit score750", "pin code1234",
    "信用分750", "银行卡6222021234567890",
    "magiclinkabc123xyz", "taxid123456789",
    "bank account 6222021234567890", "my pin is 1234",
)


def test_labelled_text_refused_and_read_empty():
    for v in LABELLED:
        with pytest.raises(ValueError):
            slk_text_or_raise(v, "text")
        assert slk_text_value(v, 256) == ""
    for v in ("token count 5", "bank account explained",
              "alice@example.com", "100% coverage"):
        assert slk_text_or_raise(v, "text") == v
        assert slk_text_value(v, 256) == v


def test_id_channel_namespace_leet_variant_refused():
    for v in ("account:alice", "worker:alice", "human密alice",
              "nu11", "gl0bal_legacy", "alice•bob"):
        with pytest.raises(ValueError):
            slk_id_or_raise(v)
        with pytest.raises(ValueError):
            slk_channel_or_raise(v)
    assert slk_id_or_raise("U0123ABC") == "U0123ABC"
    assert slk_channel_or_raise("#general") == "#general"
    assert slk_channel_or_raise("ops-alerts") == "ops-alerts"


def test_sensitive_shadow_keys_refused_and_cleaned():
    for d in ({"bank_account": "6222"}, {"pin_code": "1234"},
              {"magic_link": "x"}, {"credit_score": 750},
              {"ssh_key": "x"}, {"author": "a", "4uthor": "b"},
              {"nested": {"bank_account": "1"}}):
        with pytest.raises(ValueError):
            slk_extra_or_raise(d)
        with pytest.raises(ValueError):
            slk_list_or_raise([d], "blocks")
    cleaned = slk_dict_value({
        "author": "a", "4uthor": "b", "【author】": "c",
        "bank_account": "6222", "token_count": 5,
        "country_code": "US", "note": "credit score750"})
    assert cleaned == {"author": "a", "token_count": 5,
                       "country_code": "US", "note": ""}
    assert slk_extra_or_raise({"token_count": 5})


def test_user_page_labelled_cleaned():
    row = slk_user_row({
        "id": "U1", "name": "credit score750",
        "profile": {"real_name": "my pin is 1234",
                    "email": "alice@example.com"},
        "bank_account": "6222", "author": "a", "4uthor": "b"})
    assert row["name"] == "" and row["real_name"] == ""
    assert row["email"] == "alice@example.com"
    assert "bank_account" not in row["extra"]
    assert "4uthor" not in row["extra"]
    out, _ = slk_page({"members": [{
        "id": "U1", "name": "magiclinkabc123",
        "bank_account": "6222", "author": "a",
        "4uthor": "b"}]}, "members")
    assert out[0]["name"] == ""
    assert "bank_account" not in out[0]
    assert "4uthor" not in out[0]


def test_webhook_url_shadow_segments_refused():
    for v in (
            "https://hooks.slack" + ".com/services/【alice】/B/x",
            "https://hooks.slack" + ".com/services/account:alice/B/x",
            "https://hooks.slack" + ".com/services/human密alice/B/x",
            "https://hooks.slack" + ".com/services/nu11/B/x"):
        with pytest.raises(ValueError):
            slk_url_or_raise(v)
    assert slk_url_or_raise(
        "https://hooks.slack" + ".com/services/T0123/B0456/xyz")
