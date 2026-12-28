"""discord-check guards: residual shapes fail-closed (2026-12-28)."""
import pytest

from src.common.discord_value import (
    discord_base_url_or_raise, discord_json_loads,
    discord_webhook_url_or_raise,
)
from src.integrations.base_adapter import AuthType, IntegrationConfig
from src.integrations.discord_adapter import (
    DiscordAdapter, DiscordEmbed, DiscordInteraction, DiscordMessage,
    DiscordSlashCommand,
)

SECRET = "sk-" + "a" * 40


def _adapter():
    return DiscordAdapter(IntegrationConfig(
        name="discord", base_url="https://discord.com/api/v10",
        auth_type=AuthType.BEARER_TOKEN, api_key="tok123"))


def _capture(adapter, result=None):
    cap = {}
    adapter._api_call = lambda m, p, params=None, json_body=None: (
        cap.update(m=m, p=p, params=params, body=json_body)
        or ({} if result is None else result))
    return cap


def test_base_url_official_only():
    for bad in ("https://evil.example/api",
                "http://169.254.169.254/latest",
                "https://discord.com.evil.example/api/v10",
                "https://discord.com:8443/api/v10",
                "https://user@discord.com/api/v10",
                "https://discord.com/api/v10?x=1"):
        with pytest.raises(ValueError):
            discord_base_url_or_raise(bad)
        with pytest.raises(ValueError):
            DiscordAdapter(IntegrationConfig(
                name="discord", base_url=bad,
                auth_type=AuthType.BEARER_TOKEN, api_key="tok123"))
    assert discord_base_url_or_raise("") == \
        "https://discord.com/api/v10"
    assert discord_base_url_or_raise(
        "https://canary.discord.com/api/v10/") == \
        "https://canary.discord.com/api/v10"


def test_content_secret_length_and_everyone_default():
    a = _adapter()
    cap = _capture(a)
    for bad in (SECRET, "s,k-" + "a" * 30, "x" * 2001, {"k": 1}):
        cap.clear()
        with pytest.raises(Exception):
            DiscordAdapter.send_message.__wrapped__(
                a, DiscordMessage(channel_id="123", content=bad))
        assert cap == {}
    DiscordAdapter.send_message.__wrapped__(
        a, DiscordMessage(channel_id="123", content="@everyone hi",
                          mention_everyone="false"))
    assert cap["body"]["allowed_mentions"] == {"parse": []}
    DiscordAdapter.send_message.__wrapped__(
        a, DiscordMessage(channel_id="123", content="@everyone hi",
                          mention_everyone=True))
    assert cap["body"]["allowed_mentions"] == {"parse": ["everyone"]}


def test_embeds_garbage_prefix_and_ids():
    a = _adapter()
    cap = _capture(a)
    embeds = [DiscordEmbed()] * 10 + [DiscordEmbed(title="real")]
    DiscordAdapter.send_message.__wrapped__(
        a, DiscordMessage(channel_id="123", content="", embeds=embeds))
    assert cap["body"]["embeds"][0]["title"] == "real"
    for cid, mid in (("../evil", "1"), ("0123", "1"),
                     ("123", "%31"), ("123", "alice:ads")):
        cap.clear()
        with pytest.raises(Exception):
            DiscordAdapter.edit_message.__wrapped__(
                a, cid, mid, content="hi")
        assert cap == {}


def test_messages_read_garbage_secret_rows():
    a = _adapter()
    rows = [{"junk": 1}] * 200 + [
        {"id": "1", "channel_id": "123", "content": SECRET,
         "author": {"id": "9", "username": SECRET},
         "mention_everyone": "false",
         "mentions": [{"id": "8"}, {"id": "8"}, "junk"],
         "token": "SECRET"},
        "junk",
        {"id": "2", "content": "hi", "author": "junk",
         "mentions": "abc"},
    ]
    _capture(a, rows)
    msgs = a.get_channel_messages("123", limit="50", around="9")
    assert [m.message_id for m in msgs] == ["1", "2"]
    assert msgs[0].content == "" and msgs[0].author_username == ""
    assert msgs[0].mention_everyone is False
    assert msgs[0].mentions == ["8"] and msgs[0].extra == {}
    assert "SECRET" not in str(msgs)
    _capture(a, {"not": "list"})
    assert a.get_channel_messages("123") == []


def test_connect_fake_and_guild_raw():
    for data in ({}, [], {"id": "../evil", "username": "bot"},
                 {"id": "9", "username": SECRET}):
        a = _adapter()
        _capture(a, data)
        with pytest.raises(Exception):
            a.connect()
    a = _adapter()
    _capture(a, {"id": "999", "name": SECRET, "member_count": True,
                 "approximate_member_count": 10 ** 30,
                 "token": "SECRET"})
    guild = a.get_guild("999")
    assert guild.name == "" and guild.member_count == 0
    assert guild.approximate_member_count == 0 and guild.extra == {}
    with pytest.raises(Exception):
        a.get_guild("../evil")


def test_slash_options_secret_shadow():
    a = _adapter()
    a._application_id = "111"
    cap = _capture(a)
    bad_commands = [
        DiscordSlashCommand(name="Bad Name!", description="d"),
        DiscordSlashCommand(name="ok", description=SECRET),
        DiscordSlashCommand(
            name="ok", description="d",
            options=[{"name": "q", "description": "d", "type": 3,
                      "api_key": "SECRET"}]),
        DiscordSlashCommand(
            name="ok", description="d",
            options=[{"name": "q", "description": SECRET, "type": 3}]),
        DiscordSlashCommand(name="ok", description="d",
                            guild_id="../evil"),
    ]
    for command in bad_commands:
        cap.clear()
        with pytest.raises(Exception):
            DiscordAdapter.register_slash_command.__wrapped__(a, command)
        assert cap == {}
    DiscordAdapter.register_slash_command.__wrapped__(
        a, DiscordSlashCommand(
            name="ok", description="d",
            options=[{"name": "q", "description": "d", "type": 3,
                      "required": True}]))
    assert cap["body"]["options"][0]["name"] == "q"


def test_interaction_raw_token_and_respond_shape():
    a = _adapter()
    parsed = a.parse_interaction({
        "id": "1", "type": 2, "token": "tok-secret-value",
        "data": {"name": "cmd"}})
    assert "tok-secret-value" not in str(parsed.raw)
    cap = _capture(a)
    for interaction, content in (
            (DiscordInteraction(id="../evil", type=2, token="abc"), "hi"),
            (DiscordInteraction(id="1", type=2, token="a/b?x=1"), "hi"),
            (DiscordInteraction(id="1", type=2, token="abc"), SECRET)):
        cap.clear()
        with pytest.raises(Exception):
            DiscordAdapter.respond_to_interaction.__wrapped__(
                a, interaction, content=content)
        assert cap == {}


def test_webhook_official_shadow_and_json_strict():
    for bad in ("https://evil.example/api/webhooks/1/abc",
                "https://discord.com/hook",
                "http://discord.com/api/webhooks/1/abc"):
        with pytest.raises(ValueError):
            discord_webhook_url_or_raise(bad)
    a = _adapter()
    DiscordAdapter.register_webhook.__wrapped__(
        a, "Ops", "https://discord.com/api/webhooks/123/abcDEF")
    DiscordAdapter.register_webhook.__wrapped__(
        a, "ｏｐｓ", "https://discord.com/api/webhooks/456/xyzABC")
    assert list(a._webhooks) == ["ops"]
    assert "/456/" in a._webhooks["ops"]
    with pytest.raises(ValueError):
        discord_json_loads('{"id":"1","id":"2"}')
    with pytest.raises(ValueError):
        discord_json_loads('{"x":NaN}')
    assert discord_json_loads('[1,2]') == [1, 2]
