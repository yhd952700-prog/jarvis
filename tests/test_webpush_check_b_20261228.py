"""Webpush check b 20261228: docs/WEBPUSH-CHECK-B-20261228.md."""
from __future__ import annotations

import base64
import json

import pytest


@pytest.fixture()
def push(tmp_path, monkeypatch):
    from src.tasks import webpush

    monkeypatch.setattr(webpush, "push_dir", lambda: tmp_path / "push")
    monkeypatch.setattr(webpush, "_resolve_host_ips", lambda h: ["8.8.8.8"])
    return webpush


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _keys():
    from cryptography.hazmat.primitives.asymmetric import ec

    numbers = ec.generate_private_key(
        ec.SECP256R1()).public_key().public_numbers()
    point = b"\x04" + numbers.x.to_bytes(32, "big") \
        + numbers.y.to_bytes(32, "big")
    return {"p256dh": _b64(point), "auth": _b64(b"\x01" * 16)}


def _write_store(push, rows, enabled=True):
    directory = push.push_dir()
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "subscriptions.json").write_text(
        json.dumps({"enabled": enabled, "subscriptions": rows}))


def _stub_send(push, monkeypatch):
    monkeypatch.setattr(
        push, "_encrypt_payload_pywebpush", lambda *a: b"x" * 100)
    monkeypatch.setattr(
        push, "_vapid_authorization", lambda origin: "vapid t=x, k=y")


def test_endpoint_bad_punycode_neutral_value_error(push):
    # xn-- labels raised UnicodeError past the gateway's
    # ValueError handling: a 500, not a judged refusal.
    for endpoint in ("https://xn--a.push.apple.com/x",
                     "https://xn--.push.apple.com/x"):
        with pytest.raises(ValueError) as caught:
            push.validate_push_endpoint(endpoint)
        assert "endpoint" in str(caught.value)


def test_send_attempts_capped_per_account(push, monkeypatch):
    keys = _keys()
    _write_store(push, [
        {"account": "alice",
         "endpoint": f"https://fcm.googleapis.com/fcm/send/{i}",
         "keys": keys} for i in range(60)])
    _stub_send(push, monkeypatch)
    calls = []
    result = push.send_push(
        {"title": "t", "body": "b"}, account="alice",
        poster=lambda u, b, h: calls.append(u) or 201)
    # Registration caps an account at 20 devices; a tampered
    # stock store must not amplify one send into 60 signed POSTs.
    assert result == {"sent": 20, "failed": 40, "expired_removed": 0}
    assert len(calls) == 20


def test_send_garbage_rows_scan_capped(push, monkeypatch):
    _write_store(push, [
        {"account": "alice", "endpoint": "x", "keys": {}}
        for _ in range(20000)])
    _stub_send(push, monkeypatch)
    result = push.send_push(
        {"title": "t", "body": "b"}, account="alice",
        poster=lambda *a: 201)
    # Same candidate cap as the judged read face: garbage stock
    # rows never make one send scan/count without bound.
    assert result == {"sent": 0, "failed": 10000, "expired_removed": 0}


def test_save_never_writes_unreadable_oversize_store(push):
    keys = _keys()
    _write_store(push, [
        {"account": "bob",
         "endpoint": "https://fcm.googleapis.com/fcm/send/z",
         "keys": keys, "extra": "A" * 1048300}])
    before = (push.push_dir() / "subscriptions.json").read_bytes()
    assert len(before) <= 1024 * 1024
    # Adding one row used to succeed and write a store past the
    # 1MiB read cap: every subscription then read corrupt/lost.
    with pytest.raises(ValueError):
        push.add_subscription("alice", {
            "endpoint": "https://fcm.googleapis.com/fcm/send/new",
            "keys": keys})
    assert (push.push_dir() / "subscriptions.json").read_bytes() == before
    assert push.push_enabled() is True
    assert push.list_subscriptions("bob")


def test_remove_from_near_cap_store_still_works(push):
    keys = _keys()
    _write_store(push, [
        {"account": "bob",
         "endpoint": "https://fcm.googleapis.com/fcm/send/z",
         "keys": keys, "extra": "A" * 1048000},
        {"account": "alice",
         "endpoint": "https://fcm.googleapis.com/fcm/send/a",
         "keys": keys}])
    assert push.remove_subscription(
        "alice", "https://fcm.googleapis.com/fcm/send/a") == {"removed": 1}
    assert push.push_enabled() is True
    assert push.list_subscriptions("bob")


def test_exact_account_rows_not_rejudged_per_row(push, monkeypatch):
    # Behavioural pin for the fast path: shadow spellings still
    # reconcile, exact rows still match, other accounts do not.
    keys = _keys()
    _write_store(push, [
        {"account": "alice",
         "endpoint": "https://fcm.googleapis.com/fcm/send/1",
         "keys": keys},
        {"account": "ａｌｉｃｅ",
         "endpoint": "https://fcm.googleapis.com/fcm/send/2",
         "keys": keys},
        {"account": "bob",
         "endpoint": "https://fcm.googleapis.com/fcm/send/3",
         "keys": keys}])
    _stub_send(push, monkeypatch)
    calls = []
    result = push.send_push(
        {"title": "t", "body": "b"}, account="alice",
        poster=lambda u, b, h: calls.append(u) or 201)
    assert result["sent"] == 2
    assert len(calls) == 2
