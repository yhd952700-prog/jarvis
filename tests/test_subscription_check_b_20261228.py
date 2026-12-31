"""Subscription check b 20261228: docs/SUBSCRIPTION-CHECK-B-20261228.md."""
from __future__ import annotations

import base64
import json
import os
import stat
import threading

import pytest


@pytest.fixture()
def push(tmp_path, monkeypatch):
    from src.tasks import webpush

    monkeypatch.setattr(webpush, "push_dir", lambda: tmp_path)
    monkeypatch.setattr(webpush, "_resolve_host_ips", lambda h: ["8.8.8.8"])
    return webpush


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


_GX = int("6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296", 16)
_GY = int("4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5", 16)
GOOD_KEYS = {
    "p256dh": _b64(b"\x04" + _GX.to_bytes(32, "big") + _GY.to_bytes(32, "big")),
    "auth": _b64(b"\x02" * 16),
}
EP = "https://fcm.googleapis.com/fcm/send/abc123"
ROW = {"account": "alice", "endpoint": EP, "keys": dict(GOOD_KEYS)}


def _store(tmp_path, store):
    path = tmp_path / "subscriptions.json"
    path.write_text(json.dumps(store), encoding="utf-8")
    return path


def test_gateway_extra_fields_refuse_not_drop(push):
    # expiration_time (snake) was silently dropped by the
    # gateway model, registering an immortal subscription;
    # shadow/account extras were ignored beside exact fields.
    from src.gateway.push import (
        EnabledRequest,
        SubscriptionRequest,
        UnsubscribeRequest,
    )

    for extra in ({"expiration_time": 1}, {"account": "bob"},
                  {"ｅｎｄｐｏｉｎｔ": EP}, {"enabled": True}):
        with pytest.raises(Exception):
            SubscriptionRequest(endpoint=EP, keys=dict(GOOD_KEYS), **extra)
    with pytest.raises(Exception):
        EnabledRequest(enabled=False, **{"ｅｎａｂｌｅｄ": True})
    with pytest.raises(Exception):
        UnsubscribeRequest(endpoint=EP, account="bob")
    # The exact browser shape still registers.
    req = SubscriptionRequest(endpoint=EP, keys=dict(GOOD_KEYS),
                              expirationTime=None)
    assert req.endpoint == EP


def test_store_shadow_or_unknown_top_level_never_overwritten(push, tmp_path):
    # Shadow/unknown top-level fields read as a healthy store
    # and the next save silently wiped them (and any rows
    # under a shadow subscriptions key).
    for store in (
            {"enabled": False, "ｅｎａｂｌｅｄ": True,
             "subscriptions": [dict(ROW)]},
            {"enabled": True, "subscriptions": [dict(ROW)],
             "ｓｕｂｓｃｒｉｐｔｉｏｎｓ": [dict(ROW, account="bob")]},
            {"enabled": True, "subscriptions": [dict(ROW)],
             "extra_secret": "keepme"},
            {"enabled": True, "Subscriptions": [dict(ROW)]}):
        path = _store(tmp_path, store)
        before = path.read_text(encoding="utf-8")
        assert push._load_store_state()[1] is False
        with pytest.raises(ValueError):
            push.set_push_enabled(True)
        with pytest.raises(ValueError):
            push.add_subscription(
                "alice", {"endpoint": EP + "2", "keys": dict(GOOD_KEYS)})
        with pytest.raises(ValueError):
            push.remove_subscription("alice", EP)
        assert path.read_text(encoding="utf-8") == before


def test_non_dict_stock_rows_preserved_through_saves(push, tmp_path):
    # Non-dict stock rows were filtered at load, so the next
    # toggle/add/remove save silently deleted them.
    path = _store(tmp_path, {"enabled": True, "subscriptions": [
        123, "junk", None, dict(ROW)]})
    assert push.push_status("alice")["subscriptions_here"] == 1
    push.set_push_enabled(True)
    rows = json.loads(path.read_text(encoding="utf-8"))["subscriptions"]
    assert rows[:3] == [123, "junk", None]
    push.add_subscription(
        "alice", {"endpoint": EP + "2", "keys": dict(GOOD_KEYS)})
    rows = json.loads(path.read_text(encoding="utf-8"))["subscriptions"]
    assert rows[:3] == [123, "junk", None]
    assert push.remove_subscription("alice", EP) == {"removed": 1}
    rows = json.loads(path.read_text(encoding="utf-8"))["subscriptions"]
    assert rows[:3] == [123, "junk", None]


def test_corrupt_store_remove_raises_not_zero(push, tmp_path):
    # Remove read the corrupt store as empty and reported
    # removed=0 while toggle/add honestly refused.
    path = tmp_path / "subscriptions.json"
    path.write_text("{corrupt", encoding="utf-8")
    with pytest.raises(ValueError):
        push.remove_subscription("alice", EP)
    assert path.read_text(encoding="utf-8") == "{corrupt"
    # A symlinked store is corrupt the same way, never a
    # silent no-op against the link target's rows.
    target = tmp_path / "elsewhere.json"
    target.write_text(json.dumps(
        {"enabled": True, "subscriptions": [dict(ROW)]}),
        encoding="utf-8")
    path.unlink()
    try:
        path.symlink_to(target)
    except (OSError, NotImplementedError):
        pytest.skip("symlink unavailable")
    with pytest.raises(ValueError):
        push.remove_subscription("alice", EP)
    assert json.loads(target.read_text(
        encoding="utf-8"))["subscriptions"] == [ROW]


def test_fifo_store_load_refuses_promptly(push, tmp_path):
    # A FIFO squatting on subscriptions.json hung every push
    # read (status held the lock) on a blocking open.
    path = tmp_path / "subscriptions.json"
    if not hasattr(os, "mkfifo"):
        pytest.skip("mkfifo unavailable")
    os.mkfifo(path)
    done = []
    thread = threading.Thread(
        target=lambda: done.append(push._load_store_state()),
        daemon=True)
    thread.start()
    thread.join(5)
    assert done and done[0][1] is False


def test_store_mode_tightened_on_read(push, tmp_path):
    # The store holds auth secrets; a stock 0644 store stayed
    # world-readable through every status/list read (the
    # VAPID key file already tightens on load).
    path = _store(tmp_path, {"enabled": True, "subscriptions": [dict(ROW)]})
    os.chmod(path, 0o644)
    assert push.push_status("alice")["subscriptions_here"] == 1
    assert stat.S_IMODE(os.stat(path).st_mode) == 0o600
