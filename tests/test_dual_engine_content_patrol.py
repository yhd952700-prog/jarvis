"""Content patrol judgement: TS sole authority (dual149 A)."""
from __future__ import annotations

from datetime import UTC, date, datetime

import pytest

from src.dual_engine import content_patrol as contract
from src.tasks.content_patrol import (
    build_patrol_report,
    inspect_snapshot,
    snapshot_from_rows,
)

TODAY = date(2026, 11, 22)
NOW = datetime(2026, 11, 22, 9, 0, tzinfo=UTC)


def test_contract_methods_and_envelope():
    assert frozenset({"judge_patrol"}) == contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp ") == "sp"


def test_patrol_judgement_through_core():
    rows = [
        {"item": "040", "group": "图片线", "title": "超额条目",
         "planned": 5, "done": 7, "status": "进行中",
         "last_activity": "2026-11-22", "due": "2026-11-15"},
        {"item": "040", "group": "图片线", "title": "重复编号",
         "planned": 5, "done": 1, "status": "进行中",
         "last_activity": "2026-11-10", "due": "2026-12-01"},
        {"item": "050", "group": "视频线", "title": "已完成",
         "planned": 4, "done": 4, "status": "进行中",
         "last_activity": "2026-10-01", "due": "2026-10-02"},
    ]
    snapshot = snapshot_from_rows(
        rows, source="fixture", declared_planned=99)
    anomalies = inspect_snapshot(
        snapshot, today=TODAY, stall_threshold_days=2)
    assert [a.kind for a in anomalies] == [
        "count_mismatch", "count_mismatch", "stalled",
        "count_mismatch",
    ]
    assert anomalies[0].evidence == {"item": "040", "occurrences": 2}
    assert anomalies[1].evidence == {"planned": 5, "done": 7}
    assert anomalies[3].evidence == {
        "declared_planned": 99, "summed_planned": 14}
    report = build_patrol_report(
        snapshot, now=NOW, tz_name="UTC", stall_threshold_days=2)
    assert report.total_planned == 14
    assert report.total_done == 12
    assert report.progress_pct == 85.7
    assert report.group_progress == [
        {"group": "图片线", "planned": 10, "done": 8, "entries": 2},
        {"group": "视频线", "planned": 4, "done": 4, "entries": 1},
    ]
    assert snapshot.as_dict()["entries"][2]["complete"] is True
    assert snapshot.entries[1].is_complete is False


def test_core_unavailable_fails_closed(monkeypatch):
    def boom(*args, **kwargs):
        raise contract.ContentPatrolContractError("down")

    monkeypatch.setattr(contract, "judge", boom)
    snapshot = snapshot_from_rows([], source="fixture")
    with pytest.raises(contract.ContentPatrolContractError):
        inspect_snapshot(snapshot, today=TODAY, stall_threshold_days=2)
