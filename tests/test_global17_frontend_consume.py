"""全球扩展第十七批分片C契约测试：前端消费操作台账本面。

逐项复核（基线 b26924ee，第十六批登记零调用 adapter 余 37；
本批复算口径一致：request 定义逐个计数 A./JarvisAdapter.
调用，零调用 37，含 opsLedgerDrilldown）：前批真接面
（DBOS/Activepieces/OTel/日志/子系统/排程/出网/身份/插件/
提醒/舰队路由/日报排行/待办余额/企业知识库）无缺口维持；
其余 36 个或已有同面呈现、或动作/明细面不属既有入口，
登记不造假面（见 REGISTRY 第十七批分片C增补）。

真缺口一处：操作台账本面 GET /v1/ops/ledger/drilldown
（_guard owner-only + ops 锁 423 服务端裁定，count/
total_tokens/items 形状）adapter opsLedgerDrilldown 已备
前端零调用，p35 操作台卡文案称「舰队/账本/日报/锁/预算
已接后端接口」而账本记录数/令牌合计/价格未知条数用户
不可见（同第十/十一/十三/十四/十六批假接文案）。本批
真接既有设置>通用>系统 ops 行「操作台账本」（不新增
一级入口、不改工作台形态，桌面/手机同一 island）：

* 复用既有 adapter ``opsLedgerDrilldown`` 单通道，服务端
  _guard（not_owner 403 / ops_locked 423）裁定不变，
  前端不伪造 Space 字段；
* 计数-only：账本记录/令牌合计/已定价/价格未知条数，
  不摊员工/模型/密钥名单，不读 actor/model/key_id/
  session_id/correlation_id/cost 明细字段；
* 单次读取上限 200 条如实标（合计只含本批）、价格未知
  warning、已锁定/仅 Owner/读取失败如实分档，行带
  data-state 机读状态；
* 双入口 ui2-clean/ui2-workbench md5 一致。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

ROWS = [
    {"actor": "bot-a", "model": "m1", "key_id": "k1",
     "session_id": "task-1", "correlation_id": "task-1",
     "route_grade": "light",
     "created_at": "2026-12-19T09:00:00+00:00",
     "tokens_in": 100, "tokens_out": 50, "total_tokens": 150,
     "cost": 0.30, "pricing_status": "priced"},
    {"actor": "bot-b", "model": "m2", "key_id": "k2",
     "session_id": "task-2", "correlation_id": "task-2",
     "route_grade": "hard",
     "created_at": "2026-12-19T10:00:00+00:00",
     "tokens_in": 200, "tokens_out": 100, "total_tokens": 300,
     "cost": None, "pricing_status": "unknown"},
]


def test_frontend_consumes_ops_ledger_surface():
    island = (ROOT / "frontend/src/workbench/settings-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    assert "操作台账本" in island
    assert "ledgerState" in island
    # 既有 adapter 单通道：定义一处、宿主调用一处
    assert page.count('request("/v1/ops/ledger/drilldown"') == 1
    assert page.count("A.opsLedgerDrilldown()") == 1
    for label in ("账本记录 ", "令牌合计 ", "已定价 ",
                  "价格未知 ", "单次读取上限 200 条",
                  "只读计数不摊员工/模型/密钥名单",
                  "明细导出走既有我的数据面",
                  "读不到操作台账本", "已锁定", "仅 Owner",
                  "读取失败", "已达读取上限", "账本正常",
                  "暂无记录"):
        assert label in page, label
    # 计数-only：view 不读名单/明细字段
    view = page[page.index("function opsLedgerView()"):]
    view = view[:view.index("function opsSnapshot()")]
    for leaked in ("actor", "model", "key_id", "session_id",
                   "correlation_id", "cost", "route_grade",
                   "created_at", "filters"):
        assert leaked not in view, leaked
    for item in ("工作", "组织架构", "连接模型", "设置"):
        assert item in page


def test_dual_entry_md5_identical():
    clean = hashlib.md5(
        (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
    bench = hashlib.md5(
        (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
    assert clean == bench


def test_ops_ledger_drilldown_shape_consistent():
    """后端 drilldown 形状与前端消费字段对齐。"""
    from src.ai import ops_console as ops

    view = ops.drilldown(usage_rows=ROWS)
    assert view["count"] == 2
    assert view["total_tokens"] == 450
    priced = [r for r in view["items"]
              if r["pricing_status"] == "priced"]
    assert len(priced) == 1
    assert len(view["items"]) - len(priced) == 1
    # 单次读取上限 200：超限时 count 封顶，前端如实标上限
    many = [dict(ROWS[0], session_id=f"t-{i}",
                 correlation_id=f"t-{i}") for i in range(205)]
    capped = ops.drilldown(usage_rows=many)
    assert capped["count"] == 200
    assert capped["total_tokens"] == 200 * 150
