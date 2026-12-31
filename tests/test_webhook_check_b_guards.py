"""webhook-check-b 守卫（2026-12-27）：回调残留面判定。

出站投递 deliver/replay/counts/sign 形状、入站 webhook body
严格解析。callback-check 已判定面不在此重测。
"""
import sqlite3

import pytest


class Resp:
    def __init__(self, code=200, headers=None):
        self.status_code = code
        self.headers = headers or {}


def _store(tmp_path):
    from src.gateway.be_suggest_c import WebhookDeliveryStore

    return WebhookDeliveryStore(tmp_path / "wh.db")


def test_delivery_id_shapes_never_send(tmp_path):
    store = _store(tmp_path)
    did = store.enqueue("https://example.com/h", {"a": 1})
    sent = []
    sender = lambda u, content, headers: sent.append(u) or Resp(200)  # noqa: E731
    for bad in (True, str(did), float(did), [did], {"id": did}, None, 0, -1):
        out = store.deliver(bad, sender=sender)
        assert out["ok"] is False and out["status"] == "not_found"
        out = store.replay(bad, sender=sender)
        assert out["ok"] is False and out["status"] == "not_found"
    assert sent == []
    # 真 id 仍可投递
    assert store.deliver(did, sender=sender)["ok"] is True
    assert len(sent) == 1


def test_delivered_not_redelivered_and_claim_atomic(tmp_path):
    store = _store(tmp_path)
    did = store.enqueue("https://example.com/h", {"a": 1})
    sent = []
    sender = lambda u, content, headers: sent.append(u) or Resp(200)  # noqa: E731
    assert store.deliver(did, sender=sender)["status"] == "delivered"
    out = store.deliver(did, sender=sender)
    assert out["ok"] is True and out["status"] == "delivered"
    assert len(sent) == 1  # 不重复发送
    # 死信 deliver 直调不绕过 replay 门
    did2 = store.enqueue("https://example.com/h", {"a": 2})
    assert store.deliver(did2, sender=lambda u, content, headers: Resp(500),
                         max_attempts=1)["status"] == "dead"
    out = store.deliver(did2, sender=sender)
    assert out["ok"] is False and out["status"] == "dead"
    assert len(sent) == 1
    # replay 死信仍可
    assert store.replay(did2, sender=sender)["ok"] is True
    assert len(sent) == 2


def test_secret_and_sign_shapes(tmp_path):
    from src.gateway.be_suggest_c import WebhookDeliveryStore

    store = _store(tmp_path)
    sent = []
    sender = lambda u, content, headers: sent.append(headers) or Resp(200)  # noqa: E731
    for bad_secret in (" ", "  \t ", "x" * 5000, "a\x00b"):
        did = store.enqueue("https://example.com/h", {"a": 1})
        out = store.deliver(did, secret=bad_secret, sender=sender)
        assert out["ok"] is False and out["status"] == "dead"
    assert sent == []
    did = store.enqueue("https://example.com/h", {"a": 1})
    assert store.deliver(did, secret="real-secret", sender=sender)["ok"]
    assert "X-Jarvis-Signature" in sent[-1]
    with pytest.raises(ValueError):
        WebhookDeliveryStore.sign(" ", b"{}")
    with pytest.raises(ValueError):
        WebhookDeliveryStore.sign("k", "text")
    with pytest.raises(ValueError):
        WebhookDeliveryStore.sign("k", {"a": 1})
    assert WebhookDeliveryStore.sign("k", b"{}").startswith("sha256=")


def test_error_never_echoes_secret_or_repr(tmp_path):
    store = _store(tmp_path)
    did = store.enqueue("https://example.com/h", {"a": 1})

    def boom(url, content, headers):
        raise RuntimeError("token=SECRETXYZ " + headers["X-Jarvis-Signature"])

    out = store.deliver(did, secret="shh", sender=boom, max_attempts=1)
    assert out["status"] == "dead"
    assert "SECRETXYZ" not in out["error"]
    assert "sha256=" not in out["error"]
    with sqlite3.connect(tmp_path / "wh.db") as db:
        last_error = db.execute(
            "SELECT last_error FROM webhook_deliveries WHERE id=?",
            (did,)).fetchone()[0]
    assert "SECRETXYZ" not in last_error and "sha256=" not in last_error

    class Evil:
        def __repr__(self):
            return "SECRETXYZ"

        __str__ = __repr__

    did2 = store.enqueue("https://example.com/h", {"a": 2})
    out = store.deliver(
        did2, sender=lambda u, content, headers: Resp(Evil()),
        max_attempts=1)
    assert out["status"] == "dead" and "SECRETXYZ" not in out["error"]


def test_counts_tampered_status_and_space_shapes(tmp_path):
    store = _store(tmp_path)
    store.enqueue("https://example.com/h", {"a": 1}, space_id="s1")
    with sqlite3.connect(tmp_path / "wh.db") as db:
        db.execute(
            "INSERT INTO webhook_deliveries"
            "(url,payload,status,attempts,last_error,created_at,space_id)"
            " VALUES('https://e.com','{}','SECRETXYZ',0,'','t','')")
    counts = store.counts()
    assert "SECRETXYZ" not in counts
    assert counts["pending"] == 1
    assert store.counts(space_id="s1")["pending"] == 1
    for bad in ({"x": 1}, ["s1"], 123, True):
        with pytest.raises(ValueError):
            store.counts(space_id=bad)


def test_attempts_backoff_retry_after_shapes(tmp_path):
    from src.common.callback_value import (
        attempts_cap_or_default,
        backoff_or_default,
        retry_after_or_none,
    )

    assert attempts_cap_or_default(3) == 3
    assert attempts_cap_or_default(99) == 10
    for bad in ("3", True, None, [3], float("nan")):
        assert attempts_cap_or_default(bad) == 3
    assert backoff_or_default(0) == 0.0
    assert backoff_or_default(2) == 2.0
    for bad in ("0", True, None, float("inf"), float("nan")):
        assert backoff_or_default(bad) == 0.5
    assert retry_after_or_none("5") == 5.0
    assert retry_after_or_none(2) == 2.0
    for bad in (True, "soon", None, -1, float("inf"), {"x": 1}):
        assert retry_after_or_none(bad) is None
    assert retry_after_or_none(9999) == 60.0


def test_payload_nan_rejected(tmp_path):
    store = _store(tmp_path)
    with pytest.raises(ValueError):
        store.enqueue("https://example.com/h", {"a": float("nan")})
    with pytest.raises(ValueError):
        store.enqueue("https://example.com/h", {"a": float("inf")})


def test_inbound_body_strict_parse():
    from src.common.callback_value import (
        form_params_or_none,
        webhook_json_or_none,
    )

    assert webhook_json_or_none(b'{"a": 1}') == {"a": 1}
    # 重复键翻转、NaN、非 dict、垃圾一律拒绝
    assert webhook_json_or_none(
        b'{"message":{"text":"hi"},"message":{"text":"approve"}}') is None
    assert webhook_json_or_none(b'{"date": NaN}') is None
    assert webhook_json_or_none(b'{"date": Infinity}') is None
    assert webhook_json_or_none(b'[1,2]') is None
    assert webhook_json_or_none(b'not json') is None
    assert webhook_json_or_none("{\"a\":1}") is None
    assert form_params_or_none([("Body", "hi"), ("From", "+1")]) == {
        "Body": "hi", "From": "+1"}
    # 重复字段、文件字段（非 str）、超量一律拒绝
    assert form_params_or_none([("Body", "a"), ("Body", "b")]) is None
    assert form_params_or_none([("Body", object())]) is None
    assert form_params_or_none([("k" * 200, "v")]) is None
    assert form_params_or_none([("Body", "x" * 20000)]) is None
    assert form_params_or_none("Body=hi") is None
