"""机会与风险雷达测试（V3-V10 前五项之三）。

判定唯一权威：numpy 异常/趋势、watchfiles 文件事件、dateutil
日程解析、goal_watch verdict；先备方案再提醒、审批不绕过、
Space 隔离、fail-closed。
"""
from __future__ import annotations

import asyncio
import hashlib
from pathlib import Path

import pytest

from src.ai import opportunity_radar as radar


def _hasher(path, *, space_id="system"):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def test_price_drop_is_opportunity_with_approval_plan(tmp_path):
    store = tmp_path / "radar.json"
    radar.ingest_signal(
        space_id="sp-a", kind="price", label="面膜进价",
        values=[10, 10.2, 9.8, 10.1, 9.9, 8.0, 7.0, 6.0],
        favorable="down", path=store)
    sent = []
    out = asyncio.run(radar.scan_once(
        path=store, notifier=lambda *a, **k: sent.append((a, k))))
    assert out["opportunities"] == 1
    finding = out["findings"][0]
    assert finding["verdict"] == "opportunity"
    assert finding["requires_approval"] is True
    assert "须你批准" in finding["plan"]
    assert sent and sent[0][0][0].startswith("radar:")
    assert "account" in sent[0][1]  # G1: account 真传到通知权威
    # 第二轮同发现去重，不重复提醒
    out2 = asyncio.run(radar.scan_once(
        path=store, notifier=lambda *a, **k: sent.append((a, k))))
    assert out2["fresh"] == 0 and len(sent) == 1


def test_inventory_decline_is_risk(tmp_path):
    store = tmp_path / "radar.json"
    radar.ingest_signal(
        space_id="sp-a", kind="inventory", label="气垫库存",
        values=[500, 480, 460, 430, 400, 360, 300, 220],
        favorable="up", path=store)
    out = asyncio.run(radar.scan_once(path=store, notifier=lambda *a: None))
    assert out["risks"] == 1
    assert "补货" in out["findings"][0]["plan"]


def test_schedule_conflict_and_bad_time_fail_closed(tmp_path):
    store = tmp_path / "radar.json"
    radar.ingest_signal(
        space_id="sp-a", kind="schedule", label="本周日程",
        intervals=[
            {"label": "客户会", "start": "2026-12-20T10:00:00+08:00",
             "end": "2026-12-20T11:00:00+08:00"},
            {"label": "工厂视频", "start": "2026-12-20T10:30:00+08:00",
             "end": "2026-12-20T11:30:00+08:00"},
            {"label": "晚饭", "start": "2026-12-20T18:00:00+08:00",
             "end": "2026-12-20T19:00:00+08:00"},
        ], path=store)
    out = asyncio.run(radar.scan_once(path=store, notifier=lambda *a: None))
    assert out["risks"] == 1
    assert "日程冲突" in out["findings"][0]["reason"]
    with pytest.raises(radar.RadarError):
        radar.ingest_signal(
            space_id="sp-a", kind="schedule", label="坏日程",
            intervals=[{"label": "x", "start": "Dec 20 2026",
                        "end": "2026-12-20T11:00:00+08:00"}], path=store)


def test_file_change_fingerprint_and_watchfiles_event(tmp_path):
    store = tmp_path / "radar.json"
    target = tmp_path / "报价单.txt"
    target.write_text("v1", encoding="utf-8")
    radar.ingest_signal(
        space_id="sp-a", kind="file", label="报价单",
        file_path=str(target), path=store, hasher=_hasher)
    target.write_text("v2", encoding="utf-8")
    out = asyncio.run(radar.scan_once(
        path=store, notifier=lambda *a: None, hasher=_hasher))
    assert out["watches"] == 1
    assert "文件已变化" in out["findings"][0]["reason"]
    # 基线已推进，同一变化不重复报
    out2 = asyncio.run(radar.scan_once(
        path=store, notifier=lambda *a: None, hasher=_hasher))
    assert out2["fresh"] == 0


def test_watchfiles_collects_real_event(tmp_path):
    target = tmp_path / "watched.txt"
    target.write_text("a", encoding="utf-8")

    async def run():
        task = asyncio.create_task(
            radar.collect_file_changes([str(target)], timeout_ms=3000))
        await asyncio.sleep(0.3)
        target.write_text("b", encoding="utf-8")
        return await task

    events = asyncio.run(run())
    assert events and events[0]["path"].endswith("watched.txt")
    assert events[0]["change"] in ("modified", "added")


def test_goal_stall_becomes_risk_without_rejudging(tmp_path):
    store = tmp_path / "radar.json"
    out = asyncio.run(radar.scan_once(
        path=store, notifier=lambda *a: None,
        goal_report=[
            {"goal_id": "g1", "verdict": "stalled", "space_id": "sp-a"},
            {"goal_id": "g2", "verdict": "ok", "space_id": "sp-a"},
            {"goal_id": "g3", "verdict": "overdue", "space_id": "sp-b"},
        ]))
    assert out["risks"] == 2
    assert all("不代跑" in f["plan"] for f in out["findings"])


def test_space_isolation_and_fail_closed_ingest(tmp_path):
    store = tmp_path / "radar.json"
    radar.ingest_signal(
        space_id="sp-a", kind="price", label="A价",
        values=[10, 10, 10, 9, 8, 7, 6, 5], path=store)
    radar.ingest_signal(
        space_id="sp-b", kind="price", label="B价",
        values=[10, 10, 10, 9, 8, 7, 6, 5], path=store)
    asyncio.run(radar.scan_once(path=store, notifier=lambda *a: None))
    assert radar.status(space_id="sp-a", path=store)["signals"] == 1
    rows_a = radar.list_findings(space_id="sp-a", path=store)
    assert rows_a and all(f["space_id"] == "sp-a" for f in rows_a)
    with pytest.raises(radar.RadarError):
        radar.list_findings(space_id="", path=store)
    with pytest.raises(radar.RadarError):
        radar.ingest_signal(space_id="", kind="price", label="无空间",
                            values=[1, 2, 3], path=store)
    with pytest.raises(radar.RadarError):
        radar.ingest_signal(space_id="sp-a", kind="price", label="坏样本",
                            values=[1, float("nan"), 3], path=store)
    with pytest.raises(radar.RadarError):
        radar.ingest_signal(space_id="sp-a", kind="unknown", label="x",
                            path=store)


def test_status_counts_only_no_paths(tmp_path):
    store = tmp_path / "radar.json"
    target = tmp_path / "secret.txt"
    target.write_text("x", encoding="utf-8")
    radar.ingest_signal(
        space_id="sp-a", kind="file", label="文件",
        file_path=str(target), path=store, hasher=_hasher)
    st = radar.status(path=store)
    assert st["signals"] == 1 and st["signals_by_kind"] == {"file": 1}
    assert "secret" not in str(st)
