"""全球扩展第十五批分片C契约测试：前端消费操作台待办/余额告警面。

逐项复核（基线 d7b36e08，adapter request 定义 295 个逐个
计数 A./JarvisAdapter. 调用，零调用 34 个）：DBOS
recovery-status、Activepieces authorization、OTel tracing、
structlog 日志保留、ready/subsystems、排程队列、出网登记、
身份账本、插件登记、待确认提醒、操作台舰队/路由/日报/
排行均已真接（前批）；tenacity/cachetools/portalocker/
simpleeval/jsonschema/email-validator/packaging/PyYAML/
charset-normalizer/Pillow/pywebpush/idna/python-dateutil
为后端基础设施无 UI 面（登记复核，不造假面）。

ops 剩余评估：opsInbox 为只读聚合待办（workflow/gate/
probation 去重计数，后端 read_only），既有审批/收件箱/通知
面各管一摊、聚合计数本身不可见，可计数-only 真接 ops 行
不摊标题与员工名单；setOpsBalanceAlert 为写动作，但既有
p35「操作台锁/预算/控制」行已有表单+二次确认范式
（ops-budget/ops-control），余额告警读面已呈现而阈值无处
可设（告警永不触发），可真接该行（供应商+花费上限+告警
比例，确认后写、读回校验，只告警不自动充值、不暴露
auto_recharge 开关防误读）。本批双真接既有设置入口
（不新增一级入口、不改工作台形态，桌面/手机同一 island）：

* 复用既有 adapter ``opsInbox``/``setOpsBalanceAlert``
  单通道，服务端 _guard（root + 锁 423）裁定不变；
* 待办只读计数：总件数/工作流/审批门/试用监督，锁定、
  仅 Owner、读取失败如实分档；
* 余额告警写面校验：供应商必填、上限与比例至少一项、
  上限 >=0、比例 0-100 百分数换算 alert_ratio，二次确认
  后才写，写后读回 ops 面；
* 双入口 ui2-clean/ui2-workbench md5 一致。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_frontend_consumes_ops_inbox_balance_surface():
    island = (ROOT / "frontend/src/workbench/settings-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    assert "操作台待办" in island
    assert "inboxState" in island
    assert "设置余额告警" in island
    assert "balanceProvider" in island
    # 既有 adapter 单通道：定义一处、宿主调用一处
    assert page.count('request("/v1/ops/inbox")') == 1
    assert page.count('"/v1/ops/balance-alerts/"') == 1
    assert page.count("A.opsInbox()") == 1
    assert page.count("A.setOpsBalanceAlert(prov,body)") == 1
    for label in ("待处理共", "工作流", "审批门", "试用/监督",
                  "只读汇总不摊标题与员工名单",
                  "处理走既有审批与通知面",
                  "已锁定", "仅 Owner", "读取失败",
                  "只告警、绝不自动充值", "只告警不自动充值",
                  "告警比例须为 0–100"):
        assert label in page, label
    # 不暴露 auto_recharge 开关：写面不发送该字段
    assert "body.auto_recharge" not in page
    for item in ("工作", "组织架构", "连接模型", "设置"):
        assert item in page


def test_dual_entry_md5_identical():
    clean = hashlib.md5(
        (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
    bench = hashlib.md5(
        (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
    assert clean == bench


def test_ops_inbox_balance_shape_consistent(tmp_path):
    """后端形状与前端消费字段对齐，告警只标记不自动充值。"""
    from src.ai import ops_console as ops

    view = ops.inbox_view(pending={
        "workflow": [{"id": "w1", "title": "甲", "bot_id": "b1"}],
        "gate": [{"id": "g1", "title": "乙", "bot_id": "b2"}],
        "probation": [{"id": "g1", "title": "乙", "bot_id": "b2"},
                      {"id": "p1", "title": "丙", "bot_id": "b3"}],
    })
    assert view["read_only"] is True
    assert view["count"] == 3  # gate/probation 同 id 去重
    kinds = sorted(item["kind"] for item in view["items"])
    assert kinds == ["gate", "probation", "workflow"]

    store = ops.OpsStateStore(tmp_path / "ops_state.json")
    cfg = store.set_balance_config(
        "openai", alert_ratio=0.8, spend_cap=100.0)
    assert cfg["alert_ratio"] == 0.8
    assert cfg["spend_cap"] == 100.0
    alerts = ops.balance_alerts(
        store=store,
        spends={"openai": {"cost": 90.0, "cost_complete": True}})
    assert alerts["alerting"] == 1
    item = alerts["items"][0]
    assert item["alert"] is True
    assert item["auto_recharge_executed"] is False
