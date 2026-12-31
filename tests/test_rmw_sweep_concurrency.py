"""RMW sweep: cross-process read-modify-write must not lose updates.

Each surface is proven by holding the store's ``<path>.lock`` externally
(simulating another process inside its write transaction): the mutator
must wait, then apply on top of the other writer's change instead of
overwriting it from a stale read.
"""
from __future__ import annotations

import asyncio
import json
import threading
import time

from src.common.atomic_write import exclusive_file_lock


def _run_blocked(fn, lock_path, during=None, wait=0.6):
    """Run fn in a thread while holding lock_path; assert it waits."""
    done = threading.Event()
    box = {}

    def target():
        try:
            box["result"] = fn()
        except BaseException as exc:  # noqa: BLE001 - surfaced below
            box["error"] = exc
        finally:
            done.set()

    with exclusive_file_lock(lock_path, description="test holder"):
        thread = threading.Thread(target=target, daemon=True)
        thread.start()
        assert not done.wait(wait), "mutator did not wait for cross-process lock"
        if during is not None:
            during()
    thread.join(timeout=20)
    assert done.is_set()
    if "error" in box:
        raise box["error"]
    return box.get("result")


def test_tts_spend_record_waits_and_accumulates(tmp_path, monkeypatch):
    from src.voice import providers

    path = tmp_path / "spend.json"
    monkeypatch.setenv("JARVIS_VOICE_TTS_SPEND_FILE", str(path))
    providers.record_tts_spend(0.10)

    def other_writer():
        ledger = providers._load_tts_spend()
        day, month = providers._today_month_keys()
        ledger["days"][day] = round(ledger["days"].get(day, 0.0) + 0.20, 6)
        ledger["months"][month] = round(
            ledger["months"].get(month, 0.0) + 0.20, 6)
        providers._save_tts_spend(ledger)

    _run_blocked(lambda: providers.record_tts_spend(0.05),
                 f"{path}.lock", during=other_writer)
    ledger = providers._load_tts_spend()
    day, month = providers._today_month_keys()
    assert ledger["days"][day] == 0.35
    assert ledger["months"][month] == 0.35


def test_ops_store_mutate_waits_and_preserves(tmp_path):
    from src.ai.ops_console import OpsStateStore

    path = tmp_path / "ops.json"
    store = OpsStateStore(path)
    store.set_paused("bot-a", True, "owner")

    def other_writer():
        data = json.loads(path.read_text(encoding="utf-8"))
        data.setdefault("paused", {})["bot-b"] = {"by": "other", "at": 1}
        path.write_text(json.dumps(data), encoding="utf-8")

    _run_blocked(lambda: store.set_paused("bot-c", True, "owner"),
                 f"{path}.lock", during=other_writer)
    assert store.paused_bots() == ["bot-a", "bot-b", "bot-c"]


def test_webpush_store_mutate_waits_and_preserves(tmp_path, monkeypatch):
    from src.tasks import webpush

    path = tmp_path / "subscriptions.json"
    monkeypatch.setattr(webpush, "_store_path", lambda: path)
    monkeypatch.setattr(webpush, "push_dir", lambda: tmp_path)
    webpush.set_push_enabled(True)

    def other_writer():
        store = webpush._load_store()
        store["subscriptions"].append(
            {"account": "other", "endpoint": "https://example.invalid/x",
             "keys": {"p256dh": "p", "auth": "a"}, "created_at": 1})
        webpush._save_store(store)

    _run_blocked(lambda: webpush.set_push_enabled(False),
                 f"{path}.lock", during=other_writer)
    store = webpush._load_store()
    assert store["enabled"] is False
    assert [r["account"] for r in store["subscriptions"]] == ["other"]


def test_plugin_registry_stale_instance_does_not_overwrite(tmp_path, monkeypatch):
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit.db"))
    from src.kernels.plugin import PluginRegistry

    first = PluginRegistry(registry_path=str(tmp_path))
    second = PluginRegistry(registry_path=str(tmp_path))  # stale empty view
    first.register_plugin("Alpha", "1.0", "builtin", ["c"], "L3",
                          plugin_id="alpha")
    second.register_plugin("Beta", "1.0", "builtin", ["c"], "L3",
                           plugin_id="beta")
    third = PluginRegistry(registry_path=str(tmp_path))
    assert third.get_plugin("alpha") is not None
    assert third.get_plugin("beta") is not None
    assert second.unregister_plugin("alpha") is True
    fourth = PluginRegistry(registry_path=str(tmp_path))
    assert fourth.get_plugin("beta") is not None


class _FakePushCore:
    """Gate/classify verdicts mirroring TS core contract shapes."""

    def call(self, method, space, params):
        if method == "ledger_shape":
            return {"shape": "keep" if params["parse_ok"] and params["is_dict"]
                    else "empty"}
        if method == "gate":
            if not params["has_item_id"]:
                return {"action": "skip_no_id"}
            if params["in_attempted"] or params["in_ledger"]:
                return {"action": "skip_duplicate", "mark_attempted": True}
            if not params["ledger_checked"]:
                return {"action": "check_ledger"}
            return {"action": "proceed", "mark_attempted": True,  # TS contract
                    "send_mode": "no_account" if params["account_blank"]
                    else "send"}
        if method == "classify":
            return {"status": "sent", "sent": "1", "failed": "0",
                    "reason": ""}
        raise AssertionError(method)


def test_push_notify_claims_before_send_cross_process(tmp_path):
    from src.tasks.push_ledger import (
        load_push_ledger, notify_once, save_push_ledger)

    path = tmp_path / "ledger.json"
    sent = []

    def notify(item_id):
        return notify_once(
            lock=threading.Lock(), attempted=set(),
            load_ledger=lambda: load_push_ledger(path, client=_FakePushCore()),
            save_ledger=lambda data: save_push_ledger(path, data),
            ledger_path=path,
            kind="patrol", item_id=item_id, id_field="event_id",
            payload={"title": "t", "body": "b", "url": "/", "tag": "x"},
            account="owner",
            sender=lambda payload, account: sent.append(item_id)
            or {"sent": 1, "failed": 0},
            log_label="test", client=_FakePushCore())

    # Another process claims evt1 while we wait: we must not send again.
    def other_claim():
        save_push_ledger(path, {"entries": {
            "patrol:evt1": {"kind": "patrol", "event_id": "evt1",
                            "status": "attempting"},
            "patrol:other": {"kind": "patrol", "event_id": "other",
                             "status": "sent"},
        }})

    result = _run_blocked(lambda: notify("evt1"), f"{path}.lock",
                          during=other_claim)
    assert result["status"] == "duplicate_skipped"
    assert sent == []

    # Normal path still sends once and preserves the other entry.
    result = notify("evt2")
    assert result["status"] == "sent"
    assert sent == ["evt2"]
    entries = load_push_ledger(path, client=_FakePushCore())["entries"]
    assert entries["patrol:other"]["status"] == "sent"
    assert entries["patrol:evt2"]["status"] == "sent"


def test_bot_patrol_waits_for_state_lock(tmp_path):
    from src.ai.bot_patrol import run_patrol_once
    from src.gateway.a2a import DispatchQueue

    state_path = tmp_path / "patrol_state.json"
    restarted = []

    class Pump:
        bot_id = "bot-1"
        tried_reports = []

        def status(self):
            return {"bot_id": "bot-1", "state": "idle",
                    "stop_reason": None, "resident": False,
                    "started_at": 100.0, "tracked_goals": {"g1": "running"},
                    "monthly_tokens_used": 10, "current_item_id": "i1",
                    "deferred": 0}

    async def restarter(pump):
        restarted.append(pump.bot_id)

    class FakeCore:
        def call(self, method, space, params):
            if method == "assess_pump":
                return {"bot_id": "bot-1", "verdict": "stalled",
                        "reason": "loop_dead", "snapshot": "s",
                        "snapshot_since": 100.0}
            if method == "restart_guard":
                return {"action": "restart", "recent_restarts": []}
            raise AssertionError(method)

    def run():
        return asyncio.run(run_patrol_once(
            pumps={"bot-1": Pump()}, queue=DispatchQueue(),
            estop_fn=lambda: False,
            probation_lookup=lambda bot_id: "promoted",
            state_path=state_path, restarter=restarter,
            notifier=lambda *a, **k: {"status": "sent"},
            anomaly_notifier=lambda *a, **k: {"status": "sent"},
            goals=[], radar_scan=lambda **k: {}, rss_poll=lambda **k: {},
            external_poll=lambda **k: {}, contract_poll=lambda **k: {},
            now=10_000.0, client=FakeCore()))

    report = _run_blocked(run, f"{state_path}.lock", wait=1.5)
    assert restarted == ["bot-1"]
    assert report["restarted"] == 1
    state = json.loads(state_path.read_text(encoding="utf-8"))
    assert state["bots"]["bot-1"]["restarts"] == [10_000.0]
    assert time.time() > 0  # keep import used in stripped envs
