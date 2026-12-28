"""Push check 20261226: docs/PUSH-CHECK-20261226.md."""
from __future__ import annotations

import json

import pytest


@pytest.fixture()
def push(tmp_path, monkeypatch):
    from src.tasks import webpush

    monkeypatch.setattr(webpush, "push_dir", lambda: tmp_path)
    return webpush


def _store(tmp_path, store):
    (tmp_path / "subscriptions.json").write_text(
        json.dumps(store), encoding="utf-8")


ROW = {"account": "alice", "endpoint": "https://fcm.googleapis.com/x",
       "keys": {"p256dh": "BGsX0fLhLEJH-Lzm5WOkQPJ3A32BLeszoPShOUXYmMKWT-NC4v4af5uO5-tKfA-eFivOM1drMV7Oy7ZAaDe_UfU", "auth": "B" * 22}}


def test_vapid_subject_garbage_reads_default(push, monkeypatch):
    for raw in ("mailto:", "https:", "mailto:a b@c.example",
                "a@b\nc@d.example", "https://x y", "mailto:a@@b.example",
                "x@y\tz", "mailto:alice@localhost", "https://user@x.example/"):
        monkeypatch.setenv("JARVIS_VAPID_SUBJECT", raw)
        assert push.vapid_subject() == push.DEFAULT_VAPID_SUBJECT, raw
    monkeypatch.setenv("JARVIS_VAPID_SUBJECT", "ops@example.com")
    assert push.vapid_subject() == "mailto:ops@example.com"
    monkeypatch.setenv("JARVIS_VAPID_SUBJECT", "https://example.com/contact")
    assert push.vapid_subject() == "https://example.com/contact"


def test_corrupt_or_wrong_vapid_key_never_crashes_status(push, tmp_path):
    _store(tmp_path, {"enabled": True, "subscriptions": []})
    (tmp_path / "vapid_private.pem").write_text("garbage", encoding="utf-8")
    status = push.push_status("alice")
    assert status["vapid_public_key"] == ""
    assert status["vapid_error"]
    with pytest.raises(ValueError):
        push.vapid_public_key()
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa

    rsa_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    (tmp_path / "vapid_private.pem").write_bytes(rsa_key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption()))
    with pytest.raises(ValueError):
        push.vapid_public_key()
    assert push.push_status("alice")["vapid_public_key"] == ""


def test_send_push_bad_stored_rows_and_duplicates(push, tmp_path, monkeypatch):
    _store(tmp_path, {"enabled": True, "subscriptions": [
        {"account": "alice", "keys": {}},          # no endpoint: crashed send
        {"account": "alice", "endpoint": 123, "keys": {}},
        dict(ROW), dict(ROW),                       # duplicate: sent twice
        {"account": "alice", "endpoint": "https://fcm.googleapis.com/y",
         "keys": {"p256dh": "A" * 87}},             # missing auth
    ]})
    monkeypatch.setattr(push, "validate_push_endpoint", lambda e: e)
    monkeypatch.setattr(push, "_encrypt_payload_pywebpush",
                        lambda *a: b"body")
    monkeypatch.setattr(push, "_vapid_authorization", lambda o: "vapid")
    calls = []
    result = push.send_push({"title": "t", "body": "b"}, account="alice",
                            poster=lambda *a: calls.append(a) or 201)
    assert result["sent"] == 1 and len(calls) == 1
    assert result["failed"] == 3
    # A bool/string status from a poster is never a delivery.
    result = push.send_push({"title": "t", "body": "b"}, account="alice",
                            poster=lambda *a: True)
    assert result["sent"] == 0


def test_account_shape_and_remove_noop_never_overwrites(push, tmp_path):
    _store(tmp_path, {"enabled": True, "subscriptions": [dict(ROW)]})
    assert len(push.list_subscriptions(" alice ")) == 1
    assert push.list_subscriptions(["alice"]) == []
    assert push.push_status(["alice"])["subscriptions_here"] == 0
    # Corrupt store: a no-op unsubscribe must not overwrite it with empty.
    (tmp_path / "subscriptions.json").write_text("{broken", encoding="utf-8")
    assert push.remove_subscription(["alice"], ROW["endpoint"]) == {"removed": 0}
    assert (tmp_path / "subscriptions.json").read_text(
        encoding="utf-8") == "{broken"


def test_ledger_entries_shape_and_notify_once_judgement(tmp_path):
    from src.tasks.push_ledger import load_push_ledger, notify_once
    import threading

    path = tmp_path / "ledger.json"
    path.write_text(json.dumps({"entries": ["x"]}), encoding="utf-8")
    assert load_push_ledger(path) == {"entries": {}}
    # Garbage identity/payload refuses before burning the dedupe slot.
    attempted = set()
    sent = []
    kwargs = dict(lock=threading.Lock(), attempted=attempted,
                  load_ledger=lambda: {"entries": {}},
                  save_ledger=lambda ledger: None, kind="circuit",
                  id_field="event_id", log_label="test",
                  sender=lambda payload, account: sent.append(1) or {"sent": 1})
    for bad in (dict(item_id=["x"], payload={"title": "t", "body": "b"},
                     account="alice"),
                dict(item_id="e1", payload={"title": ["t"], "body": "b"},
                     account="alice"),
                dict(item_id="e1", payload={"title": "t", "body": "b"},
                     account=["alice"])):
        result = notify_once(**{**kwargs, **bad})
        assert result["sent"] == 0 and not sent
    assert attempted == set()
    ok = notify_once(**kwargs, item_id="e1",
                     payload={"title": "t", "body": "b", "url": "/",
                              "tag": "x"},
                     account="alice")
    assert ok["status"] == "sent" and sent == [1]


def test_gateway_push_request_shapes():
    from pydantic import ValidationError

    from src.gateway.push import EnabledRequest, SubscriptionRequest

    with pytest.raises(ValidationError):
        EnabledRequest(enabled="false")
    with pytest.raises(ValidationError):
        SubscriptionRequest(endpoint="https://fcm.googleapis.com/x",
                            keys={f"k{i}": "v" for i in range(20)})
    with pytest.raises(ValidationError):
        SubscriptionRequest(endpoint="https://fcm.googleapis.com/x",
                            keys={"p256dh": "A" * 500, "auth": "B" * 22})


def test_push_sw_only_same_origin_string_payload():
    from src.gateway.push import PUSH_SW_JS

    assert "typeof value === 'string'" in PUSH_SW_JS
    assert "cleanText(data.title" in PUSH_SW_JS
    assert "url.charAt(0) === '/'" in PUSH_SW_JS
    assert "clients.openWindow(url)" in PUSH_SW_JS
