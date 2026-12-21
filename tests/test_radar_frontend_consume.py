"""机会与风险雷达前端真接契约测试（V3-V10 前五项之三）。

设置岛「机会风险雷达」行经 adapter 单通道 opsRadar 消费
GET /v1/radar/status 计数-only 状态，不新增一级入口、不摊
信号名单/路径/原串，双入口 md5 一致。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_frontend_consumes_radar_status_counts():
    island = (ROOT / "frontend/src/workbench/settings-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    assert 't="机会风险雷达"' in island
    assert "radarState" in island and "radarTag" in island
    assert "function opsRadarView()" in page
    assert "radar:rad.text" in page
    assert "radarState:rad.state" in page
    assert "radarTag:rad.tag" in page
    assert "opsSt.radarErr" in page
    # 单通道防重复消费
    assert page.count("A.opsRadar()") == 1
    assert page.count('"/v1/radar/status"') == 1
    for label in ("盯守信号 ", "机会 ", "风险 ", "留意 ",
                  "待你批准 ", "先备方案再提醒，不代执行",
                  "读不到机会风险雷达", "有风险", "有机会", "盯守中"):
        assert label in page, label
    view = page[page.index("function opsRadarView()"):]
    view = view[:view.index("function opsLearningView()")]
    for leaked in ("file_path", "label", "reason", "plan",
                   "space_id", "findings"):
        assert leaked not in view, leaked
    for item in ("工作", "组织架构", "连接模型", "设置"):
        assert item in page


def test_dual_entry_md5_identical():
    clean = hashlib.md5(
        (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
    bench = hashlib.md5(
        (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
    assert clean == bench


def test_radar_status_shape_consistent():
    src = ROOT / "src/ai/opportunity_radar.py"
    if not src.exists():
        import pytest
        pytest.skip("src not in sparse checkout")
    text = src.read_text(encoding="utf-8")
    for field in ('"signals"', '"opportunities"', '"risks"',
                  '"watches"', '"awaiting_approval"'):
        assert field in text, field
    api = (ROOT / "src/gateway/radar_api.py").read_text(encoding="utf-8")
    assert 'prefix="/v1/radar"' in api
    assert "require_admin_principal" in api
