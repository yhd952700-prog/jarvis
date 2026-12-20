"""全球扩展第十九批分片C契约测试：恢复余额告警宿主接线。

第十五批真接的设置「余额告警设置」表单（岛内 balanceProvider/
balanceCap/balanceRatio + ops-balance 按钮）在基线 e3fc076b
宿主零调用（A.setOpsBalanceAlert(prov,body) count 0，疑 fe
合并丢失），第十八批登记为基线既有红。本批按第十五批原口径
恢复宿主 handler（不新增一级入口、不改工作台形态）：

* 供应商必填、花费上限与告警比例至少一项、上限 >=0、
  比例 0-100 百分数换算 alert_ratio，校验后二次确认才写；
* 写后读回 ops 面（p35fLoad("ops")），只告警不自动充值、
  不发送 auto_recharge 字段；
* 锁定 423（ops_locked）/仅 Owner 403（not_owner）经
  errorText 如实分档，服务端 _guard 裁定不变；
* 双入口 ui2-clean/ui2-workbench md5 一致。

零调用 adapter 余 35 复核：setOpsBalanceAlert 本批恢复；
skillAudit/updateReminder/searchAllFiles 实测已有
JarvisAdapter./A. 调用（前批计数口径漏计）；其余 31 个或
已有同面呈现、或动作/明细面不属既有入口，登记不造假面
（见 REGISTRY 第十九批分片C增补）。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_balance_alert_host_wiring_restored():
    island = (ROOT / "frontend/src/workbench/settings-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    for field in ("balanceProvider", "balanceCap", "balanceRatio",
                  "设置余额告警", "ops-balance"):
        assert field in island, field
    # 既有 adapter 单通道：定义一处、宿主调用一处
    assert page.count('"/v1/ops/balance-alerts/"') == 1
    assert page.count("A.setOpsBalanceAlert(prov,body)") == 1
    assert page.count('kind==="ops-balance"') == 1
    handler = page[page.index('kind==="ops-balance"'):]
    handler = handler[:handler.index('else if(kind===',10)]
    # 校验在二次确认之前、二次确认在写之前、写后读回
    assert handler.index("至少填花费上限或告警比例一项") \
        < handler.index("p35eConfirm") \
        < handler.index("A.setOpsBalanceAlert(prov,body)") \
        < handler.index('p35fLoad("ops")')
    for label in ("告警比例须为 0–100", "只告警、绝不自动充值",
                  "只告警不自动充值", "body.spend_cap=cap",
                  "body.alert_ratio=ratio/100"):
        assert label in handler, label
    assert "auto_recharge" not in handler
    # 锁定/仅 Owner 如实分档
    assert "ops_locked" in page and "not_owner" in page
    for item in ("工作", "组织架构", "连接模型", "设置"):
        assert item in page


def test_dual_entry_md5_identical():
    clean = hashlib.md5(
        (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
    bench = hashlib.md5(
        (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
    assert clean == bench


def test_balance_alert_shape_only_marks_never_recharges(tmp_path):
    """后端形状与前端消费字段对齐，告警只标记不自动充值。"""
    from src.ai import ops_console as ops

    store = ops.OpsStateStore(tmp_path / "ops_state.json")
    cfg = store.set_balance_config(
        "openai", alert_ratio=0.8, spend_cap=100.0)
    assert cfg["alert_ratio"] == 0.8
    assert cfg["spend_cap"] == 100.0
    alerts = ops.balance_alerts(
        store=store,
        spends={"openai": {"cost": 90.0, "cost_complete": True}})
    assert alerts["alerting"] == 1
    assert alerts["items"][0]["auto_recharge_executed"] is False
