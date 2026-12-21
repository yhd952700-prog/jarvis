"""记忆睡眠整理前端真接契约（V3-V10 前五项之二）。

设置 ops 行「记忆睡眠」经 opsMemorySleep 单通道消费
GET /v1/memory/sleep-status 计数-only，不摊记忆内容；
宿主调用恰好 1 处，双入口 md5 一致。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_frontend_consumes_memory_sleep_counts():
    island = (ROOT / "frontend/src/workbench/settings-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    assert 't="记忆睡眠"' in island
    assert "memorySleepState" in island
    assert "function opsMemorySleepView()" in page
    assert "memorySleep:msl.text" in page
    assert page.count("A.opsMemorySleep(curSpaceId())") == 1
    assert "/v1/memory/sleep-status" in page
    for label in ("每夜 03:45 自动整理", "合并重复", "删过期",
                  "沉淀偏好决定", "只读计数不摊记忆内容",
                  "读不到记忆睡眠整理", "尚未整理"):
        assert label in page, label
    view = page[page.index("function opsMemorySleepView()"):]
    view = view[:view.index("function opsAuditRecordView()")]
    for leaked in ("consolidated_from", "provenance", "run_id"):
        assert leaked not in view, leaked


def test_dual_entry_md5_identical():
    clean = hashlib.md5(
        (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
    bench = hashlib.md5(
        (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
    assert clean == bench
