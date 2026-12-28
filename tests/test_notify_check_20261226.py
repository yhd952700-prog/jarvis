"""Notify check 20261226: docs/NOTIFY-CHECK-20261226.md."""
from __future__ import annotations

import json

import pytest


@pytest.fixture()
def a2a(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_A2A_STATE_FILE", str(tmp_path / "a2a-state.json"))
    from src.gateway import a2a as mod
    return mod


def test_push_notice_refuses_garbage_text_and_identity(a2a):
    for kwargs in (
        dict(title=["x"], body="b"),
        dict(title="t\n伪造行", body="b"),
        dict(title="", body="b"),
        dict(title="x" * 501, body="b"),
        dict(title="t", body="x" * 5001),
        dict(title="t", body=["b"]),
        dict(title="t", body="b", owner=["alice"]),
        dict(title="t", body="b", bot_id="b" * 201),
    ):
        with pytest.raises(ValueError):
            a2a.push_notice("done", **{"owner": "alice", **kwargs})
    assert a2a.list_notices("alice", is_root=True) == []
    # Unknown event is not stored verbatim; it reads as the kind event.
    n = a2a.push_notice("done", "甲", "b", owner="alice",
                        event="evil\n" + "x" * 500)
    assert n["event"] == "completed"


def test_stored_acked_garbage_reads_unacked(a2a, tmp_path):
    state = {"notifications": [
        {"id": "n1", "kind": "done", "title": "甲", "body": "b",
         "owner": "alice", "acked": "false"},
        {"id": "n2", "kind": "done", "title": ["乙"], "body": None,
         "owner": ["alice"], "acked": 1},
        {"id": "n3", "kind": "done", "title": "丙", "body": "b",
         "owner": "alice", "acked": True},
    ]}
    (tmp_path / "a2a-state.json").write_text(
        json.dumps(state), encoding="utf-8")
    unacked = a2a.list_notices("alice", only_unacked=True)
    assert [n["id"] for n in unacked] == ["n1"]
    assert unacked[0]["acked"] is False
    # Non-string owner is ownerless (root only), never a repr identity;
    # outward shape is strings, not stored containers.
    root = a2a.list_notices("root", is_root=True)
    assert [n["id"] for n in root] == ["n2"]
    assert root[0]["title"] == "" and root[0]["body"] == ""
    assert a2a.ack_all_notices("alice") == 1


def test_ack_delete_match_canonical_id_once(a2a, tmp_path):
    state = {"notifications": [
        {"id": "dup", "kind": "done", "title": "甲", "body": "b",
         "owner": "alice", "acked": False},
        {"id": "dup", "kind": "done", "title": "乙", "body": "b",
         "owner": "bob", "acked": False},
        {"id": None, "kind": "done", "title": "丙", "body": "b",
         "owner": "alice", "acked": False},
    ]}
    (tmp_path / "a2a-state.json").write_text(
        json.dumps(state), encoding="utf-8")
    assert a2a.ack_notice("None") is False
    assert a2a.ack_notice(["dup"]) is False  # type: ignore[arg-type]
    assert a2a.delete_notice("dup") is True
    # Only the first duplicate goes; bob's same-id notice survives.
    assert [n["title"] for n in a2a.list_notices("bob")] == ["乙"]


@pytest.fixture()
def webpush(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    from src.tasks import webpush as mod
    monkeypatch.setattr(mod, "_resolve_host_ips", lambda host: ["8.8.8.8"])
    return mod


def _sub(endpoint="https://fcm.googleapis.com/fcm/send/abc"):
    return {"endpoint": endpoint,
            "keys": {"p256dh": "BGsX0fLhLEJH-Lzm5WOkQPJ3A32BLeszoPShOUXYmMKWT-NC4v4af5uO5-tKfA-eFivOM1drMV7Oy7ZAaDe_UfU", "auth": "c" * 22}}


def test_push_enabled_only_canonical_true(webpush, tmp_path):
    store = tmp_path / "push" / "subscriptions.json"
    store.parent.mkdir(parents=True)
    for raw in ('{"enabled": "false", "subscriptions": []}',
                '{"enabled": 1, "subscriptions": "junk"}',
                '{"enabled": [], "subscriptions": [42]}'):
        store.write_text(raw, encoding="utf-8")
        assert webpush.push_enabled() is False
        assert webpush.push_status("alice")["enabled"] is False
        assert webpush.list_subscriptions("alice") == []
    webpush.set_push_enabled("false")  # type: ignore[arg-type]
    assert webpush.push_enabled() is False
    webpush.set_push_enabled(True)
    assert webpush.push_enabled() is True


def test_add_subscription_judges_keys_and_account(webpush):
    webpush.set_push_enabled(True)
    for account, sub in (
        ("alice", {"endpoint": _sub()["endpoint"], "keys": "junk"}),
        ("alice", {"endpoint": _sub()["endpoint"],
                   "keys": {"p256dh": ["x"], "auth": "c" * 22}}),
        ("alice", {"endpoint": _sub()["endpoint"],
                   "keys": {"p256dh": "has space" + "a" * 80,
                            "auth": "c" * 22}}),
        ("alice", {"endpoint": _sub()["endpoint"],
                   "keys": {"p256dh": "B" + "a" * 86, "auth": "short"}}),
        (["alice"], _sub()),
        ("", _sub()),
    ):
        with pytest.raises(ValueError):
            webpush.add_subscription(account, sub)  # type: ignore[arg-type]
    assert webpush.list_subscriptions("alice") == []
    webpush.add_subscription("alice", _sub())
    # Unsubscribe strips like subscribe does.
    assert webpush.remove_subscription(
        "alice", "  " + _sub()["endpoint"] + " ")["removed"] == 1


def test_send_push_payload_judgement(webpush, monkeypatch):
    webpush.set_push_enabled(True)
    webpush.add_subscription("alice", _sub())
    sent = []
    monkeypatch.setattr(
        webpush, "_encrypt_payload_pywebpush",
        lambda plaintext, *a: sent.append(json.loads(plaintext)) or b"x")
    monkeypatch.setattr(webpush, "_vapid_authorization", lambda origin: "v")
    poster = lambda *a: 201  # noqa: E731
    bad = webpush.send_push({"title": ["x"], "body": "b"},
                            account="alice", poster=poster)
    assert bad["sent"] == 0 and bad["reason"] == "invalid_payload"
    ok = webpush.send_push(
        {"title": "题", "body": "文",
         "url": "https://evil.example/phish", "tag": "t" * 500},
        account="alice", poster=poster)
    assert ok["sent"] == 1
    # External deep link and oversized tag are dropped, not sent.
    assert sent == [{"title": "题", "body": "文"}]
    ok2 = webpush.send_push(
        {"title": "题", "body": "文", "url": "/?approval=1",
         "tag": "jarvis-approval-1"},
        account="alice", poster=poster)
    assert ok2["sent"] == 1
    assert sent[-1]["url"] == "/?approval=1"


def test_notification_preference_shape_and_off():
    from src.workbench.advanced_config import notification_allowed

    assert notification_allowed(None, "completed") is True
    assert notification_allowed(["junk"], "completed") is True
    assert notification_allowed(
        {"collaboration": "junk"}, "completed") is True
    assert notification_allowed(
        {"collaboration": {"notifications": {"completed": False}}},
        "completed") is False
    assert notification_allowed(
        {"collaboration": {"notifications": {"completed": True}}},
        "completed") is True
