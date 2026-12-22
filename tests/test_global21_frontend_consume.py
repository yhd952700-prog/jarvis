"""全球扩展第二十一批分片C契约测试：前端消费审计趋势汇总面。

逐项复核（基线 046f8894，第二十批登记零调用 adapter 余 30）：
宿主 A./JarvisAdapter. 调用实测 30 名全部为零，对版；其中
searchBots/searchSessions 经 globalSearch、updateAccountSettings
经 saveTimezone、listSubscriptionPresets 经 loadModelHub、
testConnection 经 testProviderConn、pushUnsubscribe 经宿主
unregisterPushSubscription 重复通道，为已消费/重复通道；真未
消费 25 个其余或已有同面呈现、或动作/明细面不属既有入口，
登记不造假面（见 REGISTRY 第二十一批分片C增补）。

真缺口一处：审计趋势 GET /v1/dashboard/analytics（近 14 天
timeseries actual/sampled/truncated + 按天 allowed/denied 聚合
+ breakdown total_events/excluded_noise_events，服务端账号
作用域）adapter dashboardAnalytics 已备前端零调用，既有审计
记录行只摊最近 5 条动作名，近 14 天实际/采样/截断/拒绝聚合
全宿主零呈现（total_events/sampled_events count 0）。本批真接
既有设置>通用>系统 ops 行「审计趋势」（不新增一级入口、不改
工作台形态，用量只在设置，桌面/手机同一 island）：

* 复用既有 adapter ``dashboardAnalytics`` 单通道，宿主调用
  count 实测防合并丢失，服务端账号作用域裁定不变；
* 计数-only：近14天实际/已采样/允许/拒绝/累计事件/已排除
  噪声，不摊事件名单，不读 breakdown items/type/outcome、
  principal、event_type 等明细字段；
* 采样截断/统计不完整/拒绝 warning、读取失败如实分档，
  行带 data-state；
* 双入口 ui2-clean/ui2-workbench md5 一致。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_frontend_consumes_dashboard_analytics_surface():
    island = (ROOT / "frontend/src/workbench/settings-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    assert "审计趋势" in island
    assert "auditTrendState" in island
    assert page.count('request("/v1/dashboard/analytics")') == 1
    # 防合并丢失：宿主接线调用 count 实测恰好一处
    assert page.count("A.dashboardAnalytics()") == 1
    for label in ("近14天审计事件 ", "已采样 ", "允许 ",
                  "拒绝 ", "累计事件 ", "已排除噪声 ",
                  "只读计数不摊事件名单",
                  "审计明细走既有审计记录行",
                  "读不到审计趋势汇总", "读取失败",
                  "已达采样上限", "统计不完整",
                  "审计正常", "暂无审计事件"):
        assert label in page, label
    view = page[page.index("function opsAuditTrendView()"):]
    view = view[:view.index("function opsHealthView()", 10)]  # ci-i next view
    for field in ("timeseries", "breakdown", "actual_events",
                  "sampled_events", "truncated", "allowed",
                  "denied", "total_events",
                  "excluded_noise_events", "available"):
        assert field in view, field
    for leaked in ("items", "outcome", "principal",
                   "event_type", "generated_at", "read_scope"):
        assert leaked not in view, leaked
    for item in ("工作", "组织架构", "连接模型", "设置"):
        assert item in page


def test_dual_entry_md5_identical():
    clean = hashlib.md5(
        (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
    bench = hashlib.md5(
        (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
    assert clean == bench


def test_dashboard_analytics_shape_consistent():
    """后端 analytics 返回形状与前端消费字段对齐。"""
    src = ROOT / "src/gateway/dashboard.py"
    if not src.exists():
        import pytest
        pytest.skip("src not in sparse checkout")
    text = src.read_text(encoding="utf-8")
    start = text.index('@router.get("/dashboard/analytics")')
    body = text[start:start + 700]
    for field in ('"timeseries"', '"breakdown"'):
        assert field in body, field
    for field in ('"actual_events"', '"sampled_events"',
                  '"truncated"', '"available"'):
        assert field in text, field
    # ci-i: bucket counts (total/allowed/denied/noise) judged in
    # the TS core; gateway merges verdict buckets into days.
    ts = (ROOT / "sidecar/src/dashboard-analytics.ts").read_text(
        encoding="utf-8")
    for field in ("allowed", "denied", "total", "noise"):
        assert field in ts, field
