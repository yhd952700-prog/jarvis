"""全球扩展第二十批分片C契约测试：前端消费例行运行汇总面。

逐项复核（基线 e8063160，第十九批登记零调用 adapter 余 31）：
第十九批登记 32 名中 skillLibraryCategories 已有宿主调用
（技能库分类面接入，前批漏计修正），余 31 零调用对版；
searchBots/searchSessions 经 globalSearch、updateAccountSettings
经 saveTimezone、listSubscriptionPresets 经 loadModelHub、
testConnection 经 testProviderConn 为 adapter 内部组合已消费；
其余或已有同面呈现、或动作/明细面不属既有入口，登记不造
假面（见 REGISTRY 第二十批分片C增补）。

真缺口一处：例行运行汇总 GET /v1/routines/summary
（total/enabled/auto_paused/failed_24h/paused_all，服务端
按 viewer 空间口径过滤）adapter routinesSummary 已备前端
零调用，例行列表只呈现逐条状态，自动暂停聚合与近 24 小时
失败数用户不可见（failed_24h 全宿主零呈现）。本批真接既有
设置>通用>系统 ops 行「例行运行」（不新增一级入口、不改
工作台形态，用量只在设置，桌面/手机同一 island）：

* 复用既有 adapter ``routinesSummary`` 单通道，宿主调用
  count 实测防合并丢失，服务端空间口径裁定不变；
* 计数-only：例行数/已启用/自动暂停/近24小时失败/全部
  暂停，不摊例行名单，不读 name/routine_id/agent_bot/
  next_run_at 等明细字段；
* 全部暂停/失败/自动暂停 warning、读取失败如实分档，
  行带 data-state；
* 双入口 ui2-clean/ui2-workbench md5 一致。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_frontend_consumes_routines_summary_surface():
    island = (ROOT / "frontend/src/workbench/settings-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    assert "例行运行" in island
    assert "routineRunState" in island
    assert page.count('request("/v1/routines/summary")') == 1
    # 防合并丢失：宿主接线调用 count 实测恰好一处
    assert page.count("A.routinesSummary()") == 1
    for label in ("例行 ", "已启用 ", "自动暂停 ",
                  "近24小时失败 ", "全部暂停：",
                  "只读计数不摊例行名单",
                  "例行管理走既有例行面",
                  "读不到例行运行汇总", "读取失败",
                  "全部暂停中", "运行正常", "暂无例行"):
        assert label in page, label
    view = page[page.index("function opsRoutineRunView()"):]
    view = view[:view.index("function opsSnapshot()")]
    for field in ("total", "enabled", "auto_paused",
                  "failed_24h", "paused_all"):
        assert field in view, field
    for leaked in ("routine_id", "agent_bot", "next_run_at",
                   "last_run", "name"):
        assert leaked not in view, leaked
    for item in ("工作", "组织架构", "连接模型", "设置"):
        assert item in page


def test_dual_entry_md5_identical():
    clean = hashlib.md5(
        (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
    bench = hashlib.md5(
        (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
    assert clean == bench


def test_routines_summary_shape_consistent():
    """后端 summary 返回形状与前端消费字段对齐。"""
    src = ROOT / "src/gateway/routines.py"
    if not src.exists():
        # sparse worktree 未含 src 时跳过形状核对，合并树全量复跑
        import pytest
        pytest.skip("src not in sparse checkout")
    text = src.read_text(encoding="utf-8")
    start = text.index('@router.get("/summary")')
    body = text[start:start + 1600]
    for field in ('"total"', '"enabled"', '"auto_paused"',
                  '"failed_24h"', '"paused_all"'):
        assert field in body, field
