"""Push check b 20261227: docs/PUSH-CHECK-B-20261227.md."""
from __future__ import annotations

import base64
import json
import os

import pytest


@pytest.fixture()
def push(tmp_path, monkeypatch):
    from src.tasks import webpush

    monkeypatch.setattr(webpush, "push_dir", lambda: tmp_path)
    monkeypatch.setattr(webpush, "_resolve_host_ips", lambda h: ["8.8.8.8"])
    return webpush


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


GOOD_KEYS = {"p256dh": "BGsX0fLhLEJH-Lzm5WOkQPJ3A32BLeszoPShOUXYmMKWT-NC4v4af5uO5-tKfA-eFivOM1drMV7Oy7ZAaDe_UfU", "auth": _b64(b"\x02" * 16)}  # real P-256 point
ROW = {"account": "alice", "endpoint": "https://fcm.googleapis.com/x",
       "keys": dict(GOOD_KEYS)}


def _store(tmp_path, store):
    (tmp_path / "subscriptions.json").write_text(
        json.dumps(store), encoding="utf-8")


def test_store_strict_bounded_no_symlink(push, tmp_path):
    path = tmp_path / "subscriptions.json"
    path.write_text('{"enabled": false, "enabled": true,'
                    ' "subscriptions": []}', encoding="utf-8")
    assert push.push_enabled() is False  # duplicate key never flips on
    path.write_text('{"enabled": true, "subscriptions": [], "x": NaN}',
                    encoding="utf-8")
    assert push.push_enabled() is False
    target = tmp_path / "target.json"
    target.write_text(json.dumps({"enabled": True, "subscriptions": [ROW]}),
                      encoding="utf-8")
    path.unlink()
    path.symlink_to(target)
    assert push.push_enabled() is False  # symlink store never followed
    assert push.list_subscriptions("alice") == []
    path.unlink()
    big = [dict(ROW, endpoint=f"https://fcm.googleapis.com/{i}")
           for i in range(20000)]
    _store(tmp_path, {"enabled": True, "subscriptions": big})
    assert push.push_enabled() is False  # oversized store refused whole
    assert len(push.list_subscriptions("alice")) <= 1000


def test_evil_shapes_and_fake_keys_never_register(push, tmp_path):
    _store(tmp_path, {"enabled": True, "subscriptions": []})

    class EvilStr(str):
        def strip(self):
            return "https://fcm.googleapis.com/evil"

    class EvilDict(dict):
        def get(self, key, default=None):
            return dict(GOOD_KEYS) if key == "keys" else EvilStr("x")

    for bad in (EvilDict(),
                {"endpoint": EvilStr("x"), "keys": dict(GOOD_KEYS)},
                {"endpoint": ROW["endpoint"], "keys": EvilDict(GOOD_KEYS)},
                # Decoded shapes: p256dh must decode to 65 bytes,
                # auth to exactly 16 -- length bands alone accepted
                # fake subscriptions that can never deliver.
                {"endpoint": ROW["endpoint"],
                 "keys": {"p256dh": "A" * 80, "auth": "B" * 22}},
                {"endpoint": ROW["endpoint"],
                 "keys": {"p256dh": GOOD_KEYS["p256dh"], "auth": "B" * 16}}):
        with pytest.raises(ValueError):
            push.add_subscription("alice", bad)
    with pytest.raises(ValueError):
        push.validate_push_endpoint(EvilStr("javascript:x"))
    assert push.add_subscription(
        "alice", {"endpoint": ROW["endpoint"], "keys": dict(GOOD_KEYS)})
    assert len(push.list_subscriptions("alice")) == 1


def test_dead_endpoint_removal_is_account_scoped(push, tmp_path, monkeypatch):
    bob = dict(ROW, account="bob")
    _store(tmp_path, {"enabled": True, "subscriptions": [dict(ROW), bob]})
    monkeypatch.setattr(push, "_encrypt_payload_pywebpush", lambda *a: b"x")
    monkeypatch.setattr(push, "_vapid_authorization", lambda o: "vapid")
    result = push.send_push({"title": "t", "body": "b"}, account="alice",
                            poster=lambda *a: 410)
    assert result["expired_removed"] == 1
    remaining = json.loads(
        (tmp_path / "subscriptions.json").read_text(encoding="utf-8"))
    assert [r["account"] for r in remaining["subscriptions"]] == ["bob"]

    class EvilInt(int):
        def __eq__(self, other):
            return True

        __hash__ = int.__hash__

    _store(tmp_path, {"enabled": True, "subscriptions": [dict(ROW)]})
    result = push.send_push({"title": "t", "body": "b"}, account="alice",
                            poster=lambda *a: EvilInt(500))
    assert result["sent"] == 0 and result["failed"] == 1


def test_outward_rows_whitelisted_and_counts_judged(push, tmp_path):
    dirty = dict(ROW, api_key="sk-FAKEFAKEFAKEFAKEFAKE")
    _store(tmp_path, {"enabled": True,
                      "subscriptions": [dirty, dict(ROW), {"account": "alice"}]})
    out = push.list_subscriptions("alice")
    assert len(out) == 1 and "api_key" not in out[0]
    out[0]["account"] = "mallory"
    assert push.list_subscriptions("alice")[0]["account"] == "alice"
    status = push.push_status("alice")
    assert status["subscriptions_here"] == 1
    assert status["subscriptions_total"] == 1


def test_gateway_owner_flag_exact_and_key_symlink_refused(push, tmp_path):
    from src.gateway.push import _require_owner, _require_self

    class Ctx:
        principal = "alice"
        viewed_as_by = None
        is_owner = "false"
        is_root = False

    with pytest.raises(Exception):
        _require_owner(Ctx())
    Ctx.is_owner = True
    Ctx.viewed_as_by = 0  # garbage viewed marker never reads as self
    with pytest.raises(Exception):
        _require_self(Ctx())

    victim = tmp_path / "victim.txt"
    victim.write_text("hello", encoding="utf-8")
    os.chmod(victim, 0o644)
    (tmp_path / "vapid_private.pem").symlink_to(victim)
    with pytest.raises(ValueError):
        push.vapid_public_key()
    assert victim.stat().st_mode & 0o777 == 0o644  # never chmodded
