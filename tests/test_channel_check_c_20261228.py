"""channel-check c guards (2026-12-28): residual shadow/evil shapes."""
import math

from src.common import channel_value as cv


class EvilStr(str):
    def strip(self, *a):
        raise RuntimeError("boom")


class EvilDict(dict):
    def items(self):
        raise RuntimeError("boom")

    def get(self, *a):
        raise RuntimeError("boom")


class EvilList(list):
    def __iter__(self):
        raise RuntimeError("boom")


class EvilInt(int):
    def __le__(self, other):
        raise RuntimeError("boom")

    __lt__ = __ge__ = __gt__ = __le__


def test_channel_identity_shadow_evil():
    assert cv.channel_key(" Telegram ") == "telegram"
    assert cv.channel_key("ｔｅｌｅｇｒａｍ") == "telegram"
    assert cv.channel_key("tеlegram") == ""  # cyrillic e
    assert cv.channel_key("telegram\u202e") == ""
    assert cv.channel_key("agent:telegram") == ""
    assert cv.channel_key("null") == ""
    assert cv.channel_key("CON") == ""
    assert cv.channel_key(EvilStr("telegram")) == ""
    assert cv.channel_key("a" * 100000) == ""
    assert cv.credential_or_none("tok-abc_123") == "tok-abc_123"
    for bad in ("tok\u202eabc", "tok\ue000abc", "tok\u0378abc",
                "null", "undefined"):
        assert cv.credential_or_none(bad) is None
    assert cv.credential_or_none(EvilStr("tok123")) is None
    assert cv.channel_text_or_none("café 中文\n第二行") is not None
    for bad in ("hi\u202egnp.exe", "a\x00b", "x\ue000y", "x\u0378y"):
        assert cv.channel_text_or_none(bad) is None
    assert cv.channel_text_or_none(EvilStr("hi")) is None


def test_shadow_duplicates_and_evil_containers():
    # deny covers shadow duplicate, either order
    assert cv.clean_enabled_save(
        {"Telegram": False, "telegram": True}, ["telegram"]) == {
        "telegram": False}
    assert cv.clean_enabled_save(
        {"telegram": True, "ｔｅｌｅｇｒａｍ": False},
        ["telegram"]) == {"telegram": False}
    # duplicate whitelist channel spelling drops the channel
    assert cv.clean_whitelist_map(
        {"Telegram": ["111"], "telegram": ["222"]},
        ["telegram"]) == {}
    assert cv.clean_whitelist_map(
        {"telegram": ["111"]}, ["telegram"]) == {"telegram": ["111"]}
    assert cv.clean_whitelist_map(EvilDict(), ["telegram"]) == {}
    assert cv.clean_whitelist_map(
        {"telegram": EvilList(["111"])}, ["telegram"]) == {
        "telegram": []}
    assert cv.clean_enabled_save(EvilDict(), ["telegram"]) == {}


def test_webhook_embed_interaction_residual():
    assert cv.webhook_url_or_none(
        "https://discord.com/api/webhooks/1/abc") is not None
    for bad in ("https://127.0.0.1/hook", "https://localhost/hook",
                "https://169.254.169.254/latest",
                "https://0177.0.0.1/hook", "https://[::1]/hook",
                "http://discord.com/hook"):
        assert cv.webhook_url_or_none(bad) is None
    embed = cv.clean_embed_dict({
        "title": "t",
        "image": {"url": "https://127.0.0.1/x.png"},
        "fields": EvilList([{"name": "a", "value": "b"}])})
    assert "image" not in embed and "fields" not in embed
    assert cv.clean_embed_dict(EvilDict()) == {"type": "rich"}
    out = cv.clean_interaction_fields({
        "id": "1", "type": 2,
        "data": {"name": "cmd", "options": [
            {"name": "a", "value": float("inf")},
            {"name": "b", "value": 10 ** 100},
            {"name": "c", "value": -0.0},
            {"name": "ｃ", "value": 9},
            {"name": "d", "value": "ok"}]}})
    assert out["options"] == {"c": 0.0, "d": "ok"}
    assert math.copysign(1.0, out["options"]["c"]) == 1.0
    assert cv.clean_interaction_fields(EvilDict())["options"] == {}


def test_inbound_approval_fetch_evil_residual():
    assert cv.judge_inbound_fields(EvilDict())["channel"] == ""
    judged = cv.judge_inbound_fields({
        "channel": "telegram", "text": "hi",
        "employee_id": "system", "space_id": "agent:alice"})
    assert judged["employee_id"] == "jarvis"
    assert judged["space_id"] == ""
    assert cv.approval_action_or_none(
        EvilList(["approve", "abc"])) is None
    card = cv.approval_card_fields(
        {"approval_id": "a1", "title": "sk-" + "B" * 40})
    assert "sk-" not in card["title"]
    assert cv.approval_card_fields(EvilDict()) is None
    assert cv.fetch_params_or_none(EvilInt(5), 10, None, None) is None
    assert cv.fetch_params_or_none(
        5, 10, None, ["ｍｅｓｓａｇｅ"]) == {
        "timeout": 5, "limit": 10, "allowed_updates": ["message"]}
    assert cv.channel_limit(EvilInt(5), 10, 100) == 10
    assert cv.channel_id_or_none("١٢٣") is None
    assert cv.channel_id_or_none("12345") == "12345"
    assert cv.telegram_target_or_none("-100123") == "-100123"
    assert cv.store_path_or_none(EvilStr("/tmp/x")) is None
