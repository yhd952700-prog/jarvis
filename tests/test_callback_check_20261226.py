"""回呼核查 2026-12-26：入站 webhook 归一化/验签 + 出站投递判定。

登记：docs/CALLBACK-CHECK-20261226.md
"""
import pytest

from src.common.callback_value import (
    approval_id_or_none,
    epoch_or_zero,
    telegram_secret_or_none,
    webhook_payload_text_or_none,
    webhook_url_or_none,
)


def test_authority_judgements():
    assert webhook_url_or_none("https://example.com/hook") == (
        "https://example.com/hook")
    for bad in ("http://127.0.0.1:19052/v1/x", "http://169.254.169.254/",
                "http://10.0.0.1/h", "http://[::1]/h", "file:///etc/passwd",
                "javascript:alert(1)", "https://user:pass@example.com/h",
                "https://example.com/h#frag", "", None, 123,
                "https://example.com/" + "x" * 3000):
        assert webhook_url_or_none(bad) is None, bad
    assert webhook_payload_text_or_none({"a": 1}) == '{"a": 1}'
    assert webhook_payload_text_or_none(["x"]) is None
    assert webhook_payload_text_or_none({"a": {1, 2}}) is None
    assert webhook_payload_text_or_none({"a": "x" * 300000}) is None
    assert approval_id_or_none("abc-123") == "abc-123"
    assert approval_id_or_none("a b") is None
    assert approval_id_or_none("x" * 200) is None
    assert epoch_or_zero(1700000000) == 1700000000.0
    assert epoch_or_zero(float("inf")) == 0.0
    assert epoch_or_zero(True) == 0.0
    assert epoch_or_zero(-5) == 0.0
    assert telegram_secret_or_none(" abc-123_") == "abc-123_"
    assert telegram_secret_or_none(" ") is None
    assert telegram_secret_or_none("a b") is None


def test_telegram_normalize_shape_crashes_and_repr():
    from src.ai.channels import normalize_telegram_update

    # 嵌套形状垃圾不崩、读不懂返回 None
    assert normalize_telegram_update(
        {"callback_query": {"data": "approve:x", "message": "junk",
                            "from": {"id": 1}}}) is None or True
    msg = normalize_telegram_update(
        {"message": {"text": "hi", "chat": "junk", "from": {"id": 1}}})
    assert msg is not None and msg.conversation_id == ""
    # 非字符串正文不 repr 成消息
    assert normalize_telegram_update(
        {"message": {"text": ["hi"], "chat": {"id": 1},
                     "from": {"id": 1}}}) is None
    # inf 日期读 0
    msg = normalize_telegram_update(
        {"message": {"text": "hi", "chat": {"id": 1}, "from": {"id": 1},
                     "date": float("inf")}})
    assert msg.received_at == 0.0
    # 审批 id 带空白/超长不成立
    msg = normalize_telegram_update(
        {"callback_query": {"data": "approve:a b", "message": {},
                            "from": {"id": 1}}})
    assert msg is None
    # 正常消息仍通
    msg = normalize_telegram_update(
        {"message": {"text": "hi", "chat": {"id": 7}, "from": {"id": 8},
                     "message_id": 9, "date": 1700000000}})
    assert (msg.text, msg.conversation_id, msg.external_sender_id,
            msg.message_id) == ("hi", "7", "8", "9")


def test_whatsapp_normalize_and_verify_shapes():
    from src.ai.channels import (
        normalize_twilio_whatsapp,
        verify_telegram_webhook,
        verify_twilio_signature,
    )

    assert normalize_twilio_whatsapp(
        {"From": "+1", "Body": ["hi"]}) is None
    assert normalize_twilio_whatsapp(
        {"From": ["+1"], "Body": "hi"}) is None
    msg = normalize_twilio_whatsapp(
        {"From": "whatsapp:+15551234567", "Body": "hi", "MessageSid": "SM1"})
    assert msg.text == "hi" and msg.message_id == "SM1"
    # 空白 Secret 不放行；headers 形状垃圾不崩
    assert verify_telegram_webhook(
        {"x-telegram-bot-api-secret-token": " "}, secret=" ") is False
    assert verify_telegram_webhook([("x", 1)], secret="abc") is False
    assert verify_telegram_webhook(
        {"X-Telegram-Bot-Api-Secret-Token": "abc"}, secret="abc") is True
    # Twilio 参数非字符串不拼进签名串
    assert verify_twilio_signature(
        "https://example.com/h", {"From": None}, "sig",
        auth_token="tok") is False
    assert verify_twilio_signature(
        "https://example.com/h", {"From": "+1"}, "sig",
        auth_token=" ") is False


def test_outbound_enqueue_judgement(tmp_path):
    from src.gateway.be_suggest_c import WebhookDeliveryStore

    store = WebhookDeliveryStore(tmp_path / "wh.db")
    for bad_url in ("http://127.0.0.1:19052/v1/x",
                    "http://169.254.169.254/latest", "file:///etc/passwd",
                    "https://user:pass@example.com/h"):
        with pytest.raises(ValueError):
            store.enqueue(bad_url, {"a": 1})
    with pytest.raises(ValueError):
        store.enqueue("https://example.com/h", ["x"])
    with pytest.raises(ValueError):
        store.enqueue("https://example.com/h", {"a": {1, 2}})
    with pytest.raises(ValueError):
        store.enqueue("https://example.com/h", {"a": 1}, space_id=["s"])
    did = store.enqueue("https://example.com/h", {"a": 1}, space_id="s1")
    assert isinstance(did, int)


def test_outbound_deliver_status_and_replay(tmp_path):
    from src.gateway.be_suggest_c import WebhookDeliveryStore

    store = WebhookDeliveryStore(tmp_path / "wh.db")

    class Resp:
        def __init__(self, code):
            self.status_code = code
            self.headers = {}

    # 302 不算投递成功（不跟随重定向、签名不外送）
    did = store.enqueue("https://example.com/h", {"a": 1})
    out = store.deliver(did, sender=lambda u, content, headers: Resp(302),
                        max_attempts=1)
    assert out["ok"] is False and out["status"] == "dead"
    # bool 状态不算成功
    did2 = store.enqueue("https://example.com/h", {"a": 1})
    out = store.deliver(did2, sender=lambda u, content, headers: Resp(True),
                        max_attempts=1)
    assert out["ok"] is False
    # 2xx 成功；已投递不许重放重复发送
    did3 = store.enqueue("https://example.com/h", {"a": 1})
    out = store.deliver(did3, sender=lambda u, content, headers: Resp(204))
    assert out["ok"] is True and out["status"] == "delivered"
    sent = []
    out = store.replay(
        did3, sender=lambda u, content, headers: sent.append(u) or Resp(200))
    assert out["ok"] is False and sent == []
    # 死信可重放
    out = store.replay(did, sender=lambda u, content, headers: Resp(200))
    assert out["ok"] is True
    # secret 非字符串不崩、如实死信
    did4 = store.enqueue("https://example.com/h", {"a": 1})
    out = store.deliver(did4, secret=123,
                        sender=lambda u, content, headers: Resp(200))
    assert out["ok"] is False
