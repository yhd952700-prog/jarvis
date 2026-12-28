"""channel-check b guards: whatsapp/discord residual shapes fail-closed."""
import pytest
from src.integrations.whatsapp_business import send_whatsapp_message, handle_owner_task_message
from src.integrations.discord_adapter import DiscordAdapter, DiscordEmbed, DiscordEmbedField, DiscordMessage
from src.integrations.base_adapter import IntegrationConfig, AuthType

def _adapter():
    return DiscordAdapter(IntegrationConfig(name="discord", base_url="https://discord.com/api/v10", auth_type=AuthType.BEARER_TOKEN, api_key="x"))

def test_whatsapp_window_false_string_never_free_text(monkeypatch):
    monkeypatch.delenv("JARVIS_TWILIO_WHATSAPP_TEMPLATE_SID", raising=False)
    for bad in ("false", "true", 1, ["x"], None):
        out = send_whatsapp_message("+15550001111", "hi", within_24h_window=bad)
        assert out["sent"] is False and out["reason"] == "template_required"

def test_whatsapp_handle_garbage_no_crash_no_draft():
    class M: is_owner=True; text={"a": "SECRET"}; message_id="x"; sender_label={"s": 1}
    with pytest.raises(ValueError):
        handle_owner_task_message(M())
    class M2: is_owner="false"; text="task: evil"; message_id="y"; sender_label="o"
    with pytest.raises(ValueError):
        handle_owner_task_message(M2())

def test_discord_embed_judged():
    e = DiscordEmbed(title={"k": "SECRET"}, description=["x"], color="red", embed_type="rich",
                     fields=[DiscordEmbedField(name={"k": "SECRET"}, value=["x"], inline="false"), "junk"])
    d = e.to_dict()
    assert "SECRET" not in str(d) and d.get("fields", []) == []
    e2 = DiscordEmbed(title="t", color=16711680, fields=[DiscordEmbedField(name="n", value="v", inline=True)])
    assert e2.to_dict()["fields"] == [{"name": "n", "value": "v", "inline": True}]

def test_discord_parse_interaction_garbage():
    a = _adapter()
    for payload in (None, "x", {"data": "x"}, {"member": "x", "data": {}},
                    {"data": {"options": "abc"}}, {"data": {"options": [{"value": 1}]}},
                    {"data": {"options": [{"name": {"k": "SECRET"}, "value": 1}]}}):
        r = a.parse_interaction(payload)
        assert r.options == {} and "SECRET" not in str(r.options)
    r = a.parse_interaction({"id": "1", "type": 2, "token": "t", "data": {"name": "cmd", "options": [{"name": "q", "value": "v"}]}, "member": {"user": {"id": "9"}}})
    assert r.command_name == "cmd" and r.options == {"q": "v"} and r.user_id == "9"

def test_discord_send_payload_judged(monkeypatch):
    a = _adapter()
    captured = {}
    monkeypatch.setattr(a, "_api_call", lambda m, p, params=None, json_body=None: captured.update(p=p, body=json_body) or {})
    # bypass central approval gate for payload-shape unit check
    a.send_message.__wrapped__ if hasattr(a.send_message, "__wrapped__") else None
    import src.integrations.discord_adapter as mod
    msg = DiscordMessage(channel_id="123", content="hi", mention_everyone="false",
                         extra={"content": "override", "allowed_mentions": {"parse": ["everyone"]}, "token": "SECRET"})
    with pytest.raises(Exception):
        # garbage channel id must refuse before any api call
        mod.DiscordAdapter.send_message.__wrapped__(a, DiscordMessage(channel_id={"k": "SECRET"}, content="hi"))
    assert captured == {}
    mod.DiscordAdapter.send_message.__wrapped__(a, msg)
    assert captured["body"]["content"] == "hi"
    assert captured["body"]["allowed_mentions"] == {"parse": []} and "SECRET" not in str(captured)
    with pytest.raises(Exception):
        mod.DiscordAdapter.send_embeds.__wrapped__(a, "123", "abc")
    with pytest.raises(Exception):
        a.register_webhook({"k": "SECRET"}, "http://169.254.169.254/latest")
    with pytest.raises(Exception):
        a.register_webhook("ok", "http://example.com/hook")
