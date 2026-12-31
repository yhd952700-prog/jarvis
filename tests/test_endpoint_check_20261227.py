"""Endpoint-check 2026-12-27 guards.

Canonical push endpoint identity: scheme/host case, trailing-dot
host and explicit :443 variants registered as four subscriptions
and sent four times; bidi/surrogate endpoints and secret-shaped
query endpoints were stored and rode outward; judged rows counted
fake-shape keys. Judgement stays in notify_value.
"""
from __future__ import annotations

import pytest

from src.common.notify_value import (
    canonical_push_endpoint_or_none,
    judged_push_rows,
    push_endpoint_text_or_none,
)
from src.tasks import webpush as push

KEYS = {"p256dh": "BGsX0fLhLEJH-Lzm5WOkQPJ3A32BLeszoPShOUXYmMKWT-NC4v4af5uO5-tKfA-eFivOM1drMV7Oy7ZAaDe_UfU", "auth": "AQIDBAUGBwgJCgsMDQ4PEA"}  # nonzero 16-byte auth; all-zero refused (endpoint-check c)
CANON = "https://fcm.googleapis.com/wpush/abc"
SECRET = "sk-1234567890abcdefghij"


@pytest.fixture()
def store(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(push, "_resolve_host_ips",
                        lambda host: ["93.184.216.34"])
    push.set_push_enabled(True)
    return tmp_path


def test_canonical_identity_variants_collapse(store):
    for variant in (
            CANON,
            "HTTPS://FCM.GOOGLEAPIS.COM:443/wpush/abc",
            "https://fcm.googleapis.com./wpush/abc",
            "https://fcm.googleapis.com:0443/wpush/abc"):
        assert push.validate_push_endpoint(variant) == CANON
        assert canonical_push_endpoint_or_none(variant) == CANON
        push.add_subscription(
            "alice", {"endpoint": variant, "keys": dict(KEYS)})
    rows = push.list_subscriptions("alice")
    assert [row["endpoint"] for row in rows] == [CANON]
    # Removal by any variant removes the canonical row.
    assert push.remove_subscription(
        "alice", "HTTPS://FCM.GOOGLEAPIS.COM.:443/wpush/abc"
    ) == {"removed": 1}
    assert push.list_subscriptions("alice") == []


def test_bidi_surrogate_secret_endpoints_refused(store):
    for bad in (
            "https://fcm.googleapis.com/wpush\u202eabc",
            "https://fcm.googleapis.com/wpush\ud800abc",
            f"https://fcm.googleapis.com/wpush?api_key={SECRET}",
            f"https://fcm.googleapis.com/wpush/{SECRET}"):
        assert push_endpoint_text_or_none(bad) is None
        assert canonical_push_endpoint_or_none(bad) is None
        with pytest.raises(ValueError):
            push.validate_push_endpoint(bad)
        with pytest.raises(ValueError):
            push.add_subscription(
                "alice", {"endpoint": bad, "keys": dict(KEYS)})
    assert push.list_subscriptions("alice") == []


def test_judged_rows_fake_keys_and_secret_endpoint_dropped():
    rows = [
        {"account": "alice", "endpoint": CANON,
         "keys": {"p256dh": "A" * 80, "auth": "A" * 16}},
        {"account": "alice",
         "endpoint": f"https://fcm.googleapis.com/x?api_key={SECRET}",
         "keys": dict(KEYS)},
        {"account": "alice",
         "endpoint": "HTTPS://FCM.GOOGLEAPIS.COM:443/wpush/abc",
         "keys": dict(KEYS)},
        {"account": "alice", "endpoint": CANON, "keys": dict(KEYS)},
    ]
    judged = judged_push_rows(rows)
    assert [row["endpoint"] for row in judged] == [CANON]


def test_send_dedupes_variants_and_judges_keys(store, monkeypatch):
    # Legacy stored variants + a fake-shape key row: one send only.
    store_rows = [
        {"account": "alice", "endpoint": CANON, "keys": dict(KEYS)},
        {"account": "alice",
         "endpoint": "HTTPS://FCM.GOOGLEAPIS.COM:443/wpush/abc",
         "keys": dict(KEYS)},
        {"account": "alice",
         "endpoint": "https://fcm.googleapis.com/wpush/other",
         "keys": {"p256dh": "A" * 80, "auth": "A" * 16}},
    ]
    push._save_store({"enabled": True, "subscriptions": store_rows})
    sent_to = []
    monkeypatch.setattr(
        push, "_encrypt_payload_pywebpush",
        lambda plaintext, endpoint, pub, auth: b"body")
    monkeypatch.setattr(push, "_vapid_authorization",
                        lambda origin: "vapid t=x, k=y")
    result = push.send_push(
        push.TEST_PUSH, account="alice",
        poster=lambda url, body, headers: sent_to.append(url) or 201)
    assert sent_to == [CANON]
    assert result["sent"] == 1 and result["failed"] == 1
