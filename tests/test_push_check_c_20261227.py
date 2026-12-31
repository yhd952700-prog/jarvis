"""Push check c 20261227: docs/PUSH-CHECK-C-20261227.md."""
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


class FakeCore:
    """Gate/classify verdicts mirroring the TS core contract."""

    def __init__(self):
        self.classify_facts = None

    def call(self, method, space, facts):
        if method == "gate":
            if not facts["ledger_checked"]:
                return {"action": "check_ledger"}
            if facts["in_ledger"] or facts["in_attempted"]:
                return {"action": "skip_duplicate",
                        "mark_attempted": True}
            return {"action": "proceed", "mark_attempted": True,
                    "send_mode": "no_account" if facts["account_blank"]
                    else "send"}
        if method == "classify":
            self.classify_facts = facts
            reason = facts["reason"]
            reason = reason["value"] if reason["kind"] == "string" else ""
            sent = int(facts["sent"]["value"]) \
                if facts["sent"]["kind"] == "int" else 0
            status = "skipped_disabled" if reason == "disabled" else (
                "sent" if sent > 0 else "failed")
            return {"status": status, "sent": str(sent), "failed": "0",
                    "reason": reason}
        if method == "ledger_shape":
            return {"shape": "keep" if facts["has_entries"]
                    else "keep_add_entries"}
        raise AssertionError(method)


def _notify(sender, *, payload=None, account="alice", item="item1",
            ledger=None, core=None):
    from src.tasks.push_ledger import notify_once

    ledger = ledger if ledger is not None else {"entries": {}}
    result = notify_once(
        lock=threading.Lock(), attempted=set(),
        load_ledger=lambda: ledger, save_ledger=lambda led: None,
        kind="alert", item_id=item, id_field="item_id",
        payload=payload or {"title": "hi", "body": "b",
                            "url": "/x", "tag": "t"},
        account=account, sender=sender, log_label="test",
        include_url=True, client=core or FakeCore())
    return result, ledger


def test_store_garbage_prefix_and_expiry_conflict(push, tmp_path):
    rows = [{"junk": i} for i in range(10000)] + [dict(ROW)]
    (tmp_path / "subscriptions.json").write_text(json.dumps(
        {"enabled": True, "subscriptions": rows}), encoding="utf-8")
    assert len(push.list_subscriptions("alice")) == 1
    assert push.push_status("alice")["subscriptions_here"] == 1

    future = int(time.time() * 1000) + 10 ** 9
    past = int(time.time() * 1000) - 10 ** 9
    (tmp_path / "subscriptions.json").write_text(json.dumps(
        {"enabled": True, "subscriptions": []}), encoding="utf-8")
    # Conflicting expiry spellings never register a row the read
    # face then treats as expired (or the reverse).
    with pytest.raises(ValueError):
        push.add_subscription("alice", {
            "endpoint": ROW["endpoint"], "keys": dict(GOOD_KEYS),
            "expirationTime": future, "expiration_time": past})
    with pytest.raises(ValueError):
        push.add_subscription("alice", {
            "endpoint": ROW["endpoint"], "keys": dict(GOOD_KEYS),
            "expirationTime": past, "expiration_time": future})
    assert push.add_subscription("alice", {
        "endpoint": ROW["endpoint"], "keys": dict(GOOD_KEYS),
        "expirationTime": future, "expiration_time": future})
    assert len(push.list_subscriptions("alice")) == 1


def test_notify_once_sends_judged_wire_and_canonical_account():
    seen = {}

    def sender(payload, account=None):
        seen.update(payload=payload, account=account)
        return {"sent": 1, "failed": 0}

    result, ledger = _notify(sender, account="ａｌｉｃｅ", payload={
        "title": "Ｈｅｌｌｏ\u00a0world", "body": "body",
        "url": "https://evil.example/x", "tag": "!!!"})
    assert result["status"] == "sent"
    assert seen["account"] == "alice"
    assert seen["payload"]["title"] == "Ｈｅｌｌｏ world"
    assert seen["payload"]["url"] == "" and seen["payload"]["tag"] == ""
    entry = ledger["entries"]["alert:item1"]
    assert entry["account"] == "alice" and entry["url"] == ""
    assert entry["title"] == "Ｈｅｌｌｏ world"

    # Missing url/tag is a judged payload, not a KeyError burn.
    result, _ = _notify(sender, item="item2",
                        payload={"title": "hi", "body": "b"})
    assert result["status"] == "sent"
    assert seen["payload"]["url"] == "" and seen["payload"]["tag"] == ""


def test_sender_reason_and_facts_are_judged_bounded_exact():
    core = FakeCore()
    result, ledger = _notify(
        lambda p, account=None: {"sent": 0, "failed": 1,
                                 "reason": "x" * 100000},
        core=core)
    assert result["reason"] == ""
    assert ledger["entries"]["alert:item1"]["reason"] == ""
    assert len(str(core.classify_facts["reason"]["value"])) <= 64

    result, _ = _notify(
        lambda p, account=None: {"sent": 0, "failed": 1,
                                 "reason": ["secret"]}, item="i2")
    assert result["reason"] == ""

    class EvilStr(str):
        def __str__(self):
            return "disabled"

    result, _ = _notify(
        lambda p, account=None: {"sent": 1, "failed": 0,
                                 "reason": EvilStr("whatever")},
        item="i3")
    assert result["status"] == "sent" and result["reason"] == ""

    # A shadow spelling of a known reason reads the true reason.
    result, _ = _notify(
        lambda p, account=None: {"sent": 5, "failed": 0,
                                 "reason": "ｄｉｓａｂｌｅｄ"}, item="i4")
    assert result["status"] == "skipped_disabled"
    assert result["reason"] == "disabled"

    class EvilDict(dict):
        def get(self, key, default=None):
            return {"sent": 1}.get(key, default)

    result, _ = _notify(lambda p, account=None: EvilDict(), item="i5")
    assert result["status"] == "failed" and result["sent"] == 0

    from src.tasks.push_ledger import _fact

    assert _fact(10 ** 200000)["kind"] == "other"
    assert len(str(_fact("9" * 100000)["value"])) <= 8192
    assert len(str(_fact(b"9" * 100000)["value"])) <= 8192

    class EvilInt(int):
        def __eq__(self, other):
            return True

        __hash__ = int.__hash__

    assert _fact(EvilInt(3))["kind"] == "other"


def test_ledger_shadow_dedupe_strict_load_and_clean_view(tmp_path):
    ledger = {"entries": {"ａｌｅｒｔ:item9": {"status": "sent"}}}
    called = []
    result, _ = _notify(
        lambda p, account=None: called.append(1) or {"sent": 1},
        item="item9", ledger=ledger)
    assert result["status"] == "duplicate_skipped" and not called

    from src.common.notify_value import judged_push_ledger
    from src.tasks.push_ledger import load_push_ledger

    dirty = {"entries": {
        "ａｌｅｒｔ:i1": {"kind": "ａｌｅｒｔ", "item_id": "i1",
                          "title": "sk-" + "A" * 40,
                          "url": "https://evil.example",
                          "account": "ａｌｉｃｅ", "at": 1,
                          "status": "sent", "sent": 1, "failed": 0,
                          "reason": "x" * 5000, "api_key": "nope"},
        "alert:i1": {"kind": "alert", "item_id": "i1", "title": "second"},
        "!!!": {"title": "junk"},
    }}
    view = judged_push_ledger(dirty)
    assert list(view["entries"]) == ["alert:i1"]
    entry = view["entries"]["alert:i1"]
    assert entry["account"] == "alice" and entry["url"] == ""
    assert "api_key" not in entry and len(entry["reason"]) <= 64
    assert "sk-" not in entry["title"]

    core = FakeCore()
    dup = tmp_path / "dup.json"
    dup.write_text('{"entries":{"a:1":{}},"entries":{}}',
                   encoding="utf-8")
    assert load_push_ledger(dup, client=core) == {"entries": {}}
    nan = tmp_path / "nan.json"
    nan.write_text('{"entries":{"a:1":{"sent":NaN}}}', encoding="utf-8")
    assert load_push_ledger(nan, client=core) == {"entries": {}}
    target = tmp_path / "outside.json"
    target.write_text('{"entries":{"a:b":{}}}', encoding="utf-8")
    link = tmp_path / "link.json"
    link.symlink_to(target)
    assert load_push_ledger(link, client=core) == {"entries": {}}
    big = tmp_path / "big.json"
    big.write_text('{"entries":{' + ",".join(
        f'"k{i}":{{}}' for i in range(600000)) + "}}", encoding="utf-8")
    assert load_push_ledger(big, client=core) == {"entries": {}}


def test_service_worker_url_rejects_whitespace_splice():
    from src.gateway.push import PUSH_SW_JS

    # /\n/evil.example must never splice into //evil.example
    # when the browser strips tab/newline during URL parsing.
    assert "\\s" in PUSH_SW_JS or "charCodeAt" in PUSH_SW_JS
    assert "Array.isArray" in PUSH_SW_JS
