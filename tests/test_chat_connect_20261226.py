# docs/CHAT-CONNECT-20261226.md
from types import SimpleNamespace

from src.ai.chat_reply import handle_external, load_state, save_state, set_paused
from src.common.chat_connect_value import (
    clean_enabled_map, clean_rules, evaluate_reply)


def test_enabled_false_string_refused():
    assert clean_enabled_map({"telegram": "false", "slack": True}) == {
        "telegram": False, "slack": True}
    assert clean_enabled_map(["x"]) == {}


def test_rule_shape_and_evaluate():
    rules = clean_rules([
        {"keyword": "price", "reply": "See catalogue."},
        {"keyword": ["x"], "reply": "bad"},
        {"keyword": "off", "reply": "no", "enabled": "false"},
        {"keyword": "PRICE", "reply": "dup"}])
    assert [r["keyword"] for r in rules] == ["price", "off"]
    assert evaluate_reply("What is the PRICE?", rules, False) == (
        "reply", "See catalogue.")
    assert evaluate_reply("hello", rules, False) == ("hold", "")
    assert evaluate_reply("price", rules, True) == ("paused", "")
    assert evaluate_reply("price", rules, "false")[0] == "reply"


def test_handle_external_reply_hold_pause_visible_log(tmp_path):
    path = tmp_path / "rules.json"
    save_state({"paused": False, "log": [], "rules": [
        {"keyword": "price", "reply": "See catalogue."}]}, path)
    sent = []
    msg = SimpleNamespace(channel="telegram", sender_label="buyer",
                          text="price please")
    assert handle_external(msg, sent.append, path)["chat_reply"] == "reply"
    assert sent == ["See catalogue."]
    msg.text = "can you do credit?"
    assert handle_external(msg, sent.append, path)["chat_reply"] == "hold"
    assert sent == ["See catalogue."]
    set_paused(True, path)
    msg.text = "price"
    assert handle_external(msg, sent.append, path)["chat_reply"] == "paused"
    log = load_state(path)["log"]
    assert [e["action"] for e in log] == ["reply", "hold", "paused"]
    assert log[0]["inbound"] == "price please"
    assert log[0]["outbound"] == "See catalogue."


def test_social_order_and_publish_gates(monkeypatch):
    from src.integrations.social_adapters import list_platforms, publish
    ids = [p["id"] for p in list_platforms()]
    assert ids.index("facebook") < ids.index("tiktok") < ids.index("youtube")
    assert ids.index("youtube") < ids.index("linkedin") < ids.index("bluesky")
    assert ids.index("bluesky") < ids.index("x") < ids.index("xiaohongshu")
    assert publish("facebook", "hi")["reason"] == "approval_required"
    assert publish("facebook", "hi", "ap-1")["reason"].startswith("not_connected")
    assert publish("xiaohongshu", "hi", "ap-1")["reason"].startswith("no_official")
    assert publish("facebook", ["hi"], "ap-1")["reason"] == "bad_text"
    assert all(p["connected"] is False for p in list_platforms()
               if p["id"] == "xiaohongshu")


def test_all_chat_platforms_registered_unofficial_off():
    from src.integrations.chat_adapters import list_chat_platforms, send
    rows = {p["id"]: p for p in list_chat_platforms()}
    for pid in ("telegram", "whatsapp_business", "line", "messenger",
                "instagram_dm", "slack", "discord", "teams", "google_chat",
                "dingtalk", "feishu", "wecom", "viber", "kakao", "zalo",
                "qq", "matrix", "mattermost", "rocketchat", "zulip"):
        assert rows[pid]["official"] is True, pid
    for pid in ("wechat_personal", "whatsapp_personal", "signal", "imessage"):
        assert rows[pid]["official"] is False
        assert rows[pid]["default_enabled"] is False
        assert rows[pid]["risk"]
        assert send(pid, "hi", "ap-1")["reason"] == "unofficial_bridge_default_off"
    assert send("telegram", "hi")["reason"] == "approval_required"
    assert send("telegram", "hi", "ap-1")["reason"].startswith("not_connected")
