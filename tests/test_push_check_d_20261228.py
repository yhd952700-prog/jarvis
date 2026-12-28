"""Push check d 20261228: docs/PUSH-CHECK-D-20261228.md."""
from __future__ import annotations

import base64
import json
import threading
import time

import pytest


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


GOOD_KEYS = {
    "p256dh": "BGsX0fLhLEJH-Lzm5WOkQPJ3A32BLeszoPShOUXYmMKWT-NC4v4af5uO5-tKfA-eFivOM1drMV7Oy7ZAaDe_UfU",
    "auth": _b64(b"\x02" * 16),
}
ROW = {"account": "alice", "endpoint": "https://fcm.googleapis.com/x",
       "keys": dict(GOOD_KEYS)}


@pytest.fixture()
def push(tmp_path, monkeypatch):
    from src.tasks import webpush

    monkeypatch.setattr(webpush, "push_dir", lambda: tmp_path)
    monkeypatch.setattr(webpush, "_resolve_host_ips", lambda h: ["8.8.8.8"])
    return webpush


def test_garbage_prefix_never_evicts_real_subscription(push, tmp_path):
    # 100001 empty dict rows fit the 1MiB store cap; slicing the
    # first 100000 rows evicted the real row behind them, and a
    # fresh registration appended past the slice vanished on
    # the next load while reporting success.
    rows = [{} for _ in range(100001)] + [dict(ROW)]
    (tmp_path / "subscriptions.json").write_text(json.dumps(
        {"enabled": True, "subscriptions": rows}), encoding="utf-8")
    assert len(push.list_subscriptions("alice")) == 1
    assert push.push_status("alice")["subscriptions_here"] == 1
    assert push.add_subscription("alice", {
        "endpoint": "https://fcm.googleapis.com/y",
        "keys": dict(GOOD_KEYS)})["subscriptions"] == 2
    assert len(push.list_subscriptions("alice")) == 2


def test_shadow_fields_refuse_registration_and_send(push, tmp_path):
    (tmp_path / "subscriptions.json").write_text(json.dumps(
        {"enabled": True, "subscriptions": []}), encoding="utf-8")
    future = int(time.time() * 1000) + 10 ** 9
    past = int(time.time() * 1000) - 10 ** 9
    # A shadow expiry beside the exact one is a conflicting
    # second spelling, never silently ignored into an
    # immortal (or differently-expired) subscription.
    with pytest.raises(ValueError):
        push.add_subscription("alice", {
            "endpoint": ROW["endpoint"], "keys": dict(GOOD_KEYS),
            "expirationTime": future,
            "ｅｘｐｉｒａｔｉｏｎTime": past})
    with pytest.raises(ValueError):
        push.add_subscription("alice", {
            "endpoint": ROW["endpoint"],
            "ｅｎｄｐｏｉｎｔ": "https://evil.example/z",
            "keys": dict(GOOD_KEYS)})
    # Stock shadow row: judged list/count already exclude it;
    # the send path must not attempt it either.
    row = dict(ROW)
    row["ｅｘｐｉｒａｔｉｏｎ_time"] = past
    (tmp_path / "subscriptions.json").write_text(json.dumps(
        {"enabled": True, "subscriptions": [row]}), encoding="utf-8")
    assert push.list_subscriptions("alice") == []
    posted = []
    result = push.send_push(
        {"title": "t", "body": "b"}, account="alice",
        poster=lambda u, b, h: posted.append(u) or 201)
    assert result["sent"] == 0 and result["failed"] == 1
    assert posted == []


def test_corrupt_store_never_wiped_by_toggle(push, tmp_path):
    broken = '{"enabled":true,"subscriptions":[{"account":"alice", BROKEN'
    (tmp_path / "subscriptions.json").write_text(broken, encoding="utf-8")
    with pytest.raises(ValueError):
        push.set_push_enabled(True)
    assert (tmp_path / "subscriptions.json").read_text(
        encoding="utf-8") == broken
    # Oversized store likewise: refuse, never overwrite empty.
    big = json.dumps({"enabled": True, "subscriptions": [dict(ROW)]})
    big = big + " " * (1024 * 1024)
    (tmp_path / "subscriptions.json").write_text(big, encoding="utf-8")
    with pytest.raises(ValueError):
        push.set_push_enabled(False)
    assert (tmp_path / "subscriptions.json").read_text(
        encoding="utf-8") == big
    # Missing store still toggles from empty.
    (tmp_path / "subscriptions.json").unlink()
    assert push.set_push_enabled(True)["enabled"] is True


class _Core:
    def __init__(self, gate, classify=None):
        self.gate = gate
        self.classify = classify or {
            "status": "sent", "sent": "1", "failed": "0", "reason": ""}

    def call(self, method, space, facts):
        if method == "gate":
            return self.gate(facts)
        if method == "classify":
            return self.classify
        return {"shape": "keep"}


def _notify(core, item="i1"):
    from src.tasks.push_ledger import notify_once

    ledger = {"entries": {}}
    called = []
    result = notify_once(
        lock=threading.Lock(), attempted=set(),
        load_ledger=lambda: ledger, save_ledger=lambda led: None,
        kind="alert", item_id=item, id_field="item_id",
        payload={"title": "hi", "body": "b"}, account="alice",
        sender=lambda p, account=None: called.append(1)
        or {"sent": 1, "failed": 0},
        log_label="test", client=core)
    return result, called, ledger


def _proceed(facts):
    if not facts["ledger_checked"]:
        return {"action": "check_ledger"}
    return {"action": "proceed", "mark_attempted": True,
            "send_mode": "send"}


def test_gate_refusal_and_garbage_verdict_never_send():
    for gate in (
            lambda f: {"error": "core refused"},
            lambda f: {},
            lambda f: {"action": "proceed"},
            lambda f: {"action": "check_ledger"},
            lambda f: {"action": "broadcast_everyone",
                       "mark_attempted": True},
            lambda f: {"action": "proceed", "mark_attempted": "yes",
                       "send_mode": "send"}
            if f["ledger_checked"] else {"action": "check_ledger"}):
        result, called, ledger = _notify(_Core(gate))
        assert result["status"] == "failed" and called == []
        assert ledger["entries"] == {}
    result, called, _ = _notify(_Core(_proceed), item="ok")
    assert result["status"] == "sent" and called == [1]


def test_classify_verdict_tamper_never_fabricates_counts():
    for classify in (
            {"status": "sk-" + "A" * 40, "sent": "1", "failed": "0"},
            {"status": ["sent"], "sent": "1", "failed": "0"},
            {"status": "sent", "sent": "9" * 5000, "failed": "0"},
            {"status": "sent", "sent": "1", "failed": "-3"},
            {"status": "sent", "sent": "007", "failed": "0"},
            {"status": "delivered_everywhere", "sent": "1",
             "failed": "0"}):
        result, called, ledger = _notify(
            _Core(_proceed, classify=classify), item="x")
        assert result["status"] == "failed"
        assert result["sent"] == 0 and result["failed"] == 0
        entry = ledger["entries"]["alert:x"]
        assert entry["status"] == "failed" and entry["sent"] == 0
    result, _, _ = _notify(_Core(_proceed), item="ok2")
    assert result["status"] == "sent" and result["sent"] == 1


def test_explicit_garbage_account_never_falls_back_to_owner(monkeypatch):
    from src.tasks import alert_push

    monkeypatch.setattr(
        alert_push, "resolve_machine_owner_account", lambda: "owner1")
    captured = {}
    monkeypatch.setattr(
        alert_push, "_notify_once",
        lambda **kw: captured.update(kw) or {"status": "sent"})
    for garbage in ([], {"a": 1}, 42):
        captured.clear()
        alert_push.notify_event(
            kind="circuit", event_id="e1",
            payload={"title": "t", "body": "b"}, account=garbage)
        # Explicit garbage rides to the judged face (which
        # refuses it), never silently redirected to the owner.
        assert captured["account"] is garbage
    captured.clear()
    alert_push.notify_event(
        kind="circuit", event_id="e2",
        payload={"title": "t", "body": "b"}, account=None)
    assert captured["account"] == "owner1"

    # Gateway subscription keys: key names are bounded too,
    # a megabyte key name never reaches the judgement face.
    from pydantic import ValidationError

    from src.gateway.push import SubscriptionRequest

    with pytest.raises(ValidationError):
        SubscriptionRequest(
            endpoint="https://fcm.googleapis.com/x",
            keys={"p256dh": "a", "auth": "b", "x" * 100000: "c"})
