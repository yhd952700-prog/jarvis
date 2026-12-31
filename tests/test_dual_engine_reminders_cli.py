"""Reminders CLI judgement: TS sole authority (dual154 A)."""
from __future__ import annotations

from datetime import UTC

import pytest

from src.dual_engine import reminders_cli as contract
from src.tasks import reminders_cli as cli


class _Store:
    def __init__(self, records, counts=None, deliveries=None, history=None):
        self._records = records
        self._counts = counts or {}
        self._deliveries = deliveries or {}
        self._history = history or []

    def list(self, user_id, limit=10000):
        return [r for r in self._records if r["user_id"] == user_id]

    def delivery_status_counts(self):
        return self._counts

    def list_deliveries(self, user_id, status=None, limit=50):
        return [r for r in self._deliveries.get(status, [])
                if r["user_id"] == user_id][:limit]

    def list_history(self, user_id, limit=20):
        return [r for r in self._history
                if r["user_id"] == user_id][:limit]


def _record(rid, status, created, **extra):
    base = {
        "id": rid, "user_id": "u1", "title": f"title-{rid}",
        "status": status, "repeat_kind": "once", "hour": 9,
        "minute": 5, "weekday": 0, "run_at": "2026-01-01T03:00:00",
        "created_at": created, "last_fired_at": None,
        "last_error": None,
    }
    base.update(extra)
    return base


def test_contract_methods_and_envelope():
    assert frozenset({
        "list", "failures", "dead", "history", "limit",
    }) == contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"


def test_list_judgement_through_core():
    store = _Store(
        [
            _record("a", "active", "2026-01-01T00:00:00"),
            _record("b", "completed", "2026-01-02T00:00:00",
                    repeat_kind="daily"),
            _record("c", "cancelled", "2026-01-02T00:00:00",
                    repeat_kind="weekly", weekday=6),
        ],
        counts={"b": {"missed": 2, "delivered": 0}},
    )
    items, counts = cli._reminder_items(store, ["u1"], UTC)
    assert [i["id"] for i in items] == ["c", "b", "a"]
    assert [i["status_label"] for i in items] == ["已取消", "已错过", "正常"]
    assert [i["repeat_label"] for i in items] == [
        "每周日 09:05", "每天 09:05", "一次"]
    assert counts == {"total": 3, "normal": 1, "missed": 1,
                      "completed": 0, "cancelled": 1}
    assert items[2]["next_run_at"] == "2026-01-01T03:00:00"
    assert items[0]["next_run_at"] is None


def test_failures_history_limit_through_core():
    store = _Store(
        [_record("a", "active", "2026-01-01T00:00:00")],
        deliveries={
            "failed": [{"id": 1, "reminder_id": "a", "user_id": "u1",
                        "occurrence": "2026-01-01T01:00:00",
                        "created_at": "2026-01-01T01:00:00",
                        "status": "failed", "error": "boom",
                        "channels": []}],
            "unknown": [{"id": 3, "reminder_id": "gone", "user_id": "u1",
                         "occurrence": "2026-01-01T02:00:00",
                         "created_at": "2026-01-01T02:00:00",
                         "status": "unknown", "error": None,
                         "channels": []}],
        },
        history=[{"id": 2, "reminder_id": "a", "user_id": "u1",
                  "status": "missed",
                  "occurrence": "2026-01-01T01:00:00",
                  "created_at": "2026-01-01T01:00:00",
                  "lateness_seconds": 60, "ack_status": "snoozed",
                  "acked_at": None}],
    )
    titles = cli._title_map(store, ["u1"])
    failed = cli._failed_delivery_items(
        store, ["u1"], titles, UTC, 50)
    assert [f["delivery_id"] for f in failed] == [3, 1]
    assert [f["status_label"] for f in failed] == ["结果不明", "投递失败"]
    assert failed[0]["title"] == "（提醒记录已不存在）"
    history = cli._history_items(store, ["u1"], titles, UTC, 20)
    assert history[0]["status_label"] == "已错过"
    assert history[0]["ack_label"] == "稍后提醒"
    assert cli._positive_int("3") == 3
    import argparse

    with pytest.raises(argparse.ArgumentTypeError):
        cli._positive_int("0")


def test_core_unavailable_fails_closed(monkeypatch):
    def boom(*args, **kwargs):
        raise contract.RemindersCliContractError("down")

    monkeypatch.setattr(contract, "judge", boom)
    store = _Store([_record("a", "active", "2026-01-01T00:00:00")])
    with pytest.raises(contract.RemindersCliContractError):
        cli._reminder_items(store, ["u1"], UTC)
