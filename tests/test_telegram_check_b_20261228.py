"""telegram-check-b 20261228 守卫：Telegram 残留新形状。

登记 docs/TELEGRAM-CHECK-B-20261228.md。离线，不发真请求。
"""
import pytest

from src.ai import channels
from src.ai.channels import (
    TelegramBotSender, normalize_telegram_update,
    verify_telegram_webhook,
)


@pytest.fixture(autouse=True)
def _no_whitelist(monkeypatch):
    monkeypatch.setattr(channels, "is_whitelisted",
                        lambda channel, sender: False)


def _msg(sender="123", chat="123", text="hello", mid="7",
         username="alice"):
    return {"message": {
        "message_id": mid, "date": 1700000000, "text": text,
        "chat": {"id": chat, "type": "private"},
        "from": {"id": sender, "username": username,
                 "first_name": "Alice"}}}


def _cb(data):
    return {"callback_query": {
        "id": "9", "data": data,
        "from": {"id": "123", "username": "alice"},
        "message": {"chat": {"id": "123"}}}}


def test_inbound_ids_second_identity_read_empty():
    # Leading-zero / decimal / variant-separator / zero ids
    # rode sender+conversation beside the bare numeric id
    # while the outbound target authority already refused
    # them; sender/message ids are positive, chat may be a
    # negative group id.
    for bad in ("0123", "123.0", "alice•bob", "0", "-0",
                "account:alice", "nu11", "【alice】"):
        msg = normalize_telegram_update(_msg(sender=bad, chat=bad))
        assert msg is not None
        assert msg.external_sender_id == ""
        assert msg.conversation_id == ""
        assert msg.is_owner is False
    msg = normalize_telegram_update(_msg(sender="-100123"))
    assert msg.external_sender_id == ""
    msg = normalize_telegram_update(
        _msg(sender=123, chat=-100123, mid=7))
    assert (msg.external_sender_id, msg.conversation_id,
            msg.message_id) == ("123", "-100123", "7")
    msg = normalize_telegram_update(_msg(mid="07"))
    assert msg.message_id == ""
    # Second-identity username empties with no fallback;
    # judged label falls back to first name / sender id.
    msg = normalize_telegram_update(_msg(username="team nu11"))
    assert msg.sender_label == "Alice"


def test_approval_vocabulary_shadow_spellings_read_true():
    for data in ("approve:appr-9", "【approve】:appr-9",
                 "appr0ve:appr-9", "a.pprove:appr-9",
                 "approve：appr-9", "approve/appr-9"):
        msg = normalize_telegram_update(_cb(data))
        assert msg is not None, data
        assert msg.approval_action == ("approve", "appr-9")
    for text in ("approve appr-9", "【approve】 appr-9",
                 "appr0ve appr-9", "允许 appr-9",
                 "【允许】 appr-9", "拒绝 appr-9",
                 "【拒绝】 appr-9"):
        msg = normalize_telegram_update(_msg(text=text))
        verb = "reject" if "拒绝" in text else "approve"
        assert msg.approval_action == (verb, "appr-9"), text
    # Wrapped approval id is a second identity, never rides.
    assert normalize_telegram_update(
        _cb("approve:【appr-9】")) is None
    msg = normalize_telegram_update(_msg(text="approve 【appr-9】"))
    assert msg.approval_action is None
    assert normalize_telegram_update(_cb("superuser:appr-9")) is None


def test_outbound_labelled_text_and_error_description_refused(
        monkeypatch):
    monkeypatch.setattr(channels, "_audit", lambda *a, **k: None)
    monkeypatch.setattr(
        channels, "_truncate_for_channel", lambda text, limit: text)
    sender = TelegramBotSender.__new__(TelegramBotSender)
    sender._token = "x"
    captured = {}
    sender._post = lambda method, payload: captured.update(payload) \
        or {"ok": True}
    for bad in ("my pin is 1234", "magiclinkabc123xyz",
                "credit score750", "信用分750"):
        with pytest.raises(ValueError):
            sender.send_message("123", bad)
    for good in ("token count 5", "bank account explained",
                 "alice@example.com", "hello"):
        sender.send_message("123", good)
        assert captured["text"] == good

    class _Resp:
        def raise_for_status(self):
            pass

        def json(self):
            return {"ok": False,
                    "description": "my pin is 1234 magiclinkabc123xyz"}

    class _Client:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def post(self, *args, **kwargs):
            return _Resp()

    import src.common.http_client as http_client
    monkeypatch.setattr(http_client, "httpx_client",
                        lambda **kwargs: _Client())
    real = TelegramBotSender.__new__(TelegramBotSender)
    real._token = "x"
    with pytest.raises(RuntimeError) as excinfo:
        real._post("sendMessage", {})
    assert "1234" not in str(excinfo.value)
    assert "magiclink" not in str(excinfo.value)


def test_evil_containers_and_duplicate_secret_header_fail_closed():
    class EvilDict(dict):
        def get(self, key, default=None):
            raise RuntimeError("boom")

    assert normalize_telegram_update(EvilDict(_msg())) is None
    assert verify_telegram_webhook(
        EvilDict({"x-telegram-bot-api-secret-token": "s3cret"}),
        secret="s3cret") is False

    class EvilStr(str):
        def encode(self, *args, **kwargs):
            raise RuntimeError("boom")

    assert verify_telegram_webhook(
        {"x-telegram-bot-api-secret-token": EvilStr("s3cret")},
        secret="s3cret") is False
    # Case-variant duplicate secret headers: first-good must
    # not silently win over a second, different value.
    assert verify_telegram_webhook(
        {"x-telegram-bot-api-secret-token": "s3cret",
         "X-Telegram-Bot-Api-Secret-Token": "bad"},
        secret="s3cret") is False
    assert verify_telegram_webhook(
        {"x-telegram-bot-api-secret-token": "s3cret"},
        secret="s3cret") is True
