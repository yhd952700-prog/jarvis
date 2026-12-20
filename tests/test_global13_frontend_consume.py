"""全球扩展第十三批分片C契约测试：前端消费操作台舰队/路由面。

逐项复核（基线 e8ee72df，adapter request 定义 281 个逐个
计数，零调用 38 个）：DBOS recovery-status、Activepieces
authorization、OTel tracing、structlog 日志保留、
ready/subsystems、排程队列、出网登记、身份账本、插件
登记、待确认提醒均已真接（前批）；tenacity/cachetools/
portalocker/simpleeval/jsonschema/email-validator/
packaging/PyYAML/charset-normalizer/Pillow/pywebpush/idna/
python-dateutil 为后端基础设施无 UI 面（登记复核，不造
假面）。

ops fleet/routing 评估（第十二批剩余）：owner-only + ops
锁 423 不是不可接理由——既有 p35 操作台卡已消费同 guard
的 lock-status/unit-cost/balance-alerts/token-weekly，
锁定/非 Owner 如实分档即可；舰队与路由计数不摊员工名
单与密钥名单（routing 后端只给状态字段、无密钥材料），
不新增控制动作。本批真接既有设置>通用>系统 ops 行
「操作台舰队」（不新增一级入口、不改工作台形态，桌面/
手机同一 island）：

* 复用既有 adapter ``opsFleet``/``opsRouting`` 单通道，
  服务端 _guard（root + 锁 423）裁定不变；
* 只读计数：舰队总数/暂停/被接管/试用监督/待审批，
  路由开闭/密钥配置/已启用/已填/失效缺失；锁定、仅
  Owner、部分读取、读取失败如实分档不造假；
* opsInbox/opsDailySummary/opsTokenRanking/
  setOpsBalanceAlert 维持登记剩余（收件箱与既有通知面
  重复、日报/排行归用量与 ops 面统一立项、余额告警
  设置为写动作不单行硬接）；
* 双入口 ui2-clean/ui2-workbench md5 一致。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_frontend_consumes_ops_fleet_routing_surface():
    island = (ROOT / "frontend/src/workbench/settings-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    assert "操作台舰队" in island
    assert "fleetState" in island
    # 既有 adapter 单通道：定义一处、宿主 opsLoad 调用一处
    assert page.count('request("/v1/ops/fleet")') == 1
    assert page.count('request("/v1/ops/routing")') == 1
    assert page.count("A.opsFleet()") == 1
    assert page.count("A.opsRouting()") == 1
    for label in ("名员工", "被接管", "试用/监督中", "待审批",
                  "模型路由", "密钥配置", "已填密钥", "失效/缺失",
                  "已锁定", "仅 Owner", "部分读取",
                  "不摊员工与密钥名单"):
        assert label in page, label
    for item in ("工作", "组织架构", "连接模型", "设置"):
        assert item in page


def test_dual_entry_md5_identical():
    clean = hashlib.md5(
        (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
    bench = hashlib.md5(
        (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
    assert clean == bench


def test_ops_fleet_routing_shape_consistent(tmp_path):
    """后端形状与前端消费字段对齐，且路由无密钥材料。"""
    from src.ai import ops_console as ops

    store = ops.OpsStateStore(tmp_path / "ops.json")
    fleet = ops.fleet_view(
        bots=[{"bot_id": "b1", "name": "甲"},
              {"bot_id": "b2", "name": "乙"}],
        pump_status={"pumps": {}}, store=store)
    assert fleet["count"] == 2
    for row in fleet["bots"]:
        for key in ("paused", "taken_over", "probation_state",
                    "pending_approvals"):
            assert key in row
    routing = ops.routing_view(
        key_statuses=[{"id": "k1", "name": "主密钥",
                       "provider": "p", "model": "m",
                       "enabled": True, "key_present": True,
                       "validity": "valid",
                       "api_key": "sk-should-not-leak"}],
        router_enabled=True)
    assert routing["router_enabled"] is True
    assert len(routing["keys"]) == 1
    for key in ("enabled", "key_present", "validity"):
        assert key in routing["keys"][0]
    assert "sk-should-not-leak" not in str(routing)
    assert "api_key" not in routing["keys"][0]
