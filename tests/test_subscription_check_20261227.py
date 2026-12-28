"""Subscription check 20261227: docs/SUBSCRIPTION-CHECK-20261227.md."""
from __future__ import annotations

import base64
import json
import time

import pytest


@pytest.fixture()
def push(tmp_path, monkeypatch):
    from src.tasks import webpush

    monkeypatch.setattr(webpush, "push_dir", lambda: tmp_path)
    monkeypatch.setattr(webpush, "_resolve_host_ips", lambda h: ["8.8.8.8"])
    return webpush


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


# P-256 generator point: a real uncompressed public key.
_GX = int("6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296", 16)
_GY = int("4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5", 16)
GOOD_KEYS = {
    "p256dh": _b64(b"\x04" + _GX.to_bytes(32, "big") + _GY.to_bytes(32, "big")),
    "auth": _b64(b"\x02" * 16),
}
EP = "https://fcm.googleapis.com/fcm/send/abc123"
ROW = {"account": "alice", "endpoint": EP, "keys": dict(GOOD_KEYS)}


def _store(tmp_path, store):
    (tmp_path / "subscriptions.json").write_text(
        json.dumps(store), encoding="utf-8")


def test_invalid_ec_point_never_registers_or_counts(push, tmp_path):
    _store(tmp_path, {"enabled": True, "subscriptions": []})
    off_curve = _b64(b"\x04" + _GX.to_bytes(32, "big")
                     + (_GY + 1).to_bytes(32, "big"))
    for raw in (bytes(65), b"\x04" + bytes(64), b"\x04" + b"\xff" * 64,
                b"\x02" + bytes(64)):
        with pytest.raises(ValueError):
            push.add_subscription("alice", {
                "endpoint": EP,
                "keys": {"p256dh": _b64(raw), "auth": GOOD_KEYS["auth"]}})
    with pytest.raises(ValueError):
        push.add_subscription("alice", {
            "endpoint": EP,
            "keys": {"p256dh": off_curve, "auth": GOOD_KEYS["auth"]}})
    # Stock invalid-point rows never count or list.
    _store(tmp_path, {"enabled": True, "subscriptions": [
        dict(ROW, keys={"p256dh": "A" * 87, "auth": GOOD_KEYS["auth"]})]})
    assert push.list_subscriptions("alice") == []
    assert push.push_status("alice")["subscriptions_here"] == 0
    # Padding variants of a real key store in canonical form.
    _store(tmp_path, {"enabled": True, "subscriptions": []})
    push.add_subscription("alice", {
        "endpoint": EP,
        "keys": {"p256dh": GOOD_KEYS["p256dh"] + "=",
                 "auth": GOOD_KEYS["auth"] + "=="}})
    listed = push.list_subscriptions("alice")
    assert listed[0]["keys"] == GOOD_KEYS


def test_expiration_judged_end_to_end(push, tmp_path, monkeypatch):
    _store(tmp_path, {"enabled": True, "subscriptions": []})
    now_ms = int(time.time() * 1000)
    for bad in (1, now_ms - 1000, True, 1.5, "9999999999999", -5,
                4102444800001):
        with pytest.raises(ValueError):
            push.add_subscription("alice", {
                "endpoint": EP, "keys": dict(GOOD_KEYS),
                "expirationTime": bad})
    future = now_ms + 86400_000
    push.add_subscription("alice", {
        "endpoint": EP, "keys": dict(GOOD_KEYS),
        "expirationTime": future})
    listed = push.list_subscriptions("alice")
    assert listed[0]["expiration_time"] == future
    # Stock expired / garbage-expiration rows never count, list
    # or send (and are not silently deleted).
    _store(tmp_path, {"enabled": True, "subscriptions": [
        dict(ROW, expiration_time=1),
        dict(ROW, endpoint=EP + "2", expiration_time="soon"),
    ]})
    assert push.list_subscriptions("alice") == []
    assert push.push_status("alice")["subscriptions_here"] == 0
    posted = []
    monkeypatch.setattr(push, "_encrypt_payload_pywebpush",
                        lambda *a: b"x")
    monkeypatch.setattr(push, "_vapid_authorization", lambda o: "vapid")
    result = push.send_push({"title": "t", "body": "b"}, account="alice",
                            poster=lambda *a: posted.append(a) or 201)
    assert result["sent"] == 0 and result["failed"] == 2 and not posted
    remaining = json.loads(
        (tmp_path / "subscriptions.json").read_text(encoding="utf-8"))
    assert len(remaining["subscriptions"]) == 2  # stock not deleted
    # Gateway request carries expirationTime as a strict int.
    from src.gateway.push import SubscriptionRequest

    req = SubscriptionRequest(endpoint=EP, keys=dict(GOOD_KEYS),
                              expirationTime=future)
    assert req.expirationTime == future
    with pytest.raises(Exception):
        SubscriptionRequest(endpoint=EP, keys=dict(GOOD_KEYS),
                            expirationTime="soon")


def test_account_whitespace_variant_is_one_identity(push, tmp_path,
                                                     monkeypatch):
    variant = dict(ROW, account=" alice ")
    bob = dict(ROW, account="bob")
    _store(tmp_path, {"enabled": True, "subscriptions": [variant, bob]})
    assert len(push.list_subscriptions("alice")) == 1
    # Re-registering replaces the variant row, never duplicates it.
    push.add_subscription("alice", {"endpoint": EP, "keys": dict(GOOD_KEYS)})
    stored = json.loads(
        (tmp_path / "subscriptions.json").read_text(encoding="utf-8"))
    assert [r["account"] for r in stored["subscriptions"]] == ["bob", "alice"]
    # Removal and dead-endpoint cleanup match the variant too.
    _store(tmp_path, {"enabled": True, "subscriptions": [variant, bob]})
    assert push.remove_subscription("alice", EP) == {"removed": 1}
    _store(tmp_path, {"enabled": True, "subscriptions": [variant, bob]})
    monkeypatch.setattr(push, "_encrypt_payload_pywebpush",
                        lambda *a: b"x")
    monkeypatch.setattr(push, "_vapid_authorization", lambda o: "vapid")
    result = push.send_push({"title": "t", "body": "b"}, account="alice",
                            poster=lambda *a: 410)
    assert result["expired_removed"] == 1
    stored = json.loads(
        (tmp_path / "subscriptions.json").read_text(encoding="utf-8"))
    assert [r["account"] for r in stored["subscriptions"]] == ["bob"]


def test_counts_scoped_to_account(push, tmp_path):
    _store(tmp_path, {"enabled": True, "subscriptions": []})
    assert push.add_subscription(
        "alice", {"endpoint": EP, "keys": dict(GOOD_KEYS)}
    ) == {"subscriptions": 1}
    # Bob's registration response never reveals Alice's devices.
    assert push.add_subscription(
        "bob", {"endpoint": EP + "2", "keys": dict(GOOD_KEYS)}
    ) == {"subscriptions": 1}
    status = push.push_status("alice")
    assert status["subscriptions_here"] == 1
    assert status["subscriptions_total"] == 1
    # Unscoped (internal/owner) status still sees the whole store.
    assert push.push_status()["subscriptions_total"] == 2
