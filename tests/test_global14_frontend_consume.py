"""全球扩展第十四批分片C契约测试：前端消费操作台日报/排行面。

逐项复核（基线 dc5ea7d0，adapter request 定义 293 个逐个
计数 A./JarvisAdapter. 调用，零调用 36 个）：DBOS
recovery-status、Activepieces authorization、OTel tracing、
structlog 日志保留、ready/subsystems、排程队列、出网登记、
身份账本、插件登记、待确认提醒、操作台舰队/路由均已真接
（前批）；tenacity/cachetools/portalocker/simpleeval/
jsonschema/email-validator/packaging/PyYAML/charset-
normalizer/Pillow/pywebpush/idna/python-dateutil 为后端
基础设施无 UI 面（登记复核，不造假面）。

ops 剩余评估：owner-only + ops 锁 423 不是不可接理由——
既有 p35 操作台卡已消费同 guard 的 lock-status/unit-cost/
balance-alerts/token-weekly，且卡文案称「舰队/账本/日报/
锁/预算已接后端接口」而 opsDailySummary/opsTokenRanking
实测零调用（同第十/十一/十三批假接文案）。日报与排行计数
不摊员工名单与建议对象，不新增日报生成/效率调整动作。
本批真接既有设置>通用>系统 ops 行「操作台日报」（不新增
一级入口、不改工作台形态，桌面/手机同一 island）：

* 复用既有 adapter ``opsDailySummary``/``opsTokenRanking``
  单通道，服务端 _guard（root + 锁 423）裁定不变；
* 只读计数：日报产出/参与员工数/完成事项类/令牌用量/
  被拦下类/待处理，排行人数/每产出令牌最低最高/优化建议
  条数；锁定、仅 Owner、部分读取、读取失败如实分档；
* opsInbox（与既有收件箱/审批/通知面重复）、
  setOpsBalanceAlert（写动作，供应商+阈值表单与二次确认
  面大于 ops 行，读面 p35 已呈现）维持登记剩余；
* 双入口 ui2-clean/ui2-workbench md5 一致。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_frontend_consumes_ops_daily_ranking_surface():
    island = (ROOT / "frontend/src/workbench/settings-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    assert "操作台日报" in island
    assert "dailyState" in island
    # 既有 adapter 单通道：定义一处、宿主 opsLoad 调用一处
    assert page.count('request("/v1/ops/daily-summary")') == 1
    assert page.count('request("/v1/ops/token-efficiency/ranking")') == 1
    assert page.count("A.opsDailySummary()") == 1
    assert page.count("A.opsTokenRanking()") == 1
    for label in ("日报", "产出", "参与员工", "完成事项", "个令牌",
                  "被拦下", "待处理", "令牌效率排行",
                  "每产出令牌最低", "优化建议", "只建议、不自动调整",
                  "已锁定", "仅 Owner", "部分读取",
                  "不摊员工名单"):
        assert label in page, label
    for item in ("工作", "组织架构", "连接模型", "设置"):
        assert item in page


def test_dual_entry_md5_identical():
    clean = hashlib.md5(
        (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
    bench = hashlib.md5(
        (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
    assert clean == bench


def test_ops_daily_ranking_shape_consistent():
    """后端形状与前端消费字段对齐，排行只建议不自动调整。"""
    from src.ai import ops_console as ops
    from src.tasks.daily_summary import build_daily_summary

    daily = build_daily_summary(
        "owner", day="2026-12-19",
        usage_rows=[
            {"actor": "甲", "total_tokens": 1200,
             "created_at": "2026-12-19T08:00:00+00:00"},
            {"actor": "乙", "total_tokens": 800,
             "created_at": "2026-12-19T09:00:00+00:00"},
        ],
        audit_events=[], pending={}, blocked_events=[])
    for key in ("date", "worked_bots", "jobs_done", "outputs",
                "tokens_used", "blocked_or_tripped", "pending_count"):
        assert key in daily, key
    assert daily["outputs"] == 2
    assert daily["tokens_used"] == 2000
    assert daily["pending_count"] == 0

    ranking = ops.bot_ranking(usage_rows=[
        {"actor": "甲", "total_tokens": 100, "cost": 0.01},
        {"actor": "乙", "total_tokens": 1000, "cost": 0.10},
    ])
    assert len(ranking["ranking"]) == 2
    for row in ranking["ranking"]:
        assert "tokens_per_output" in row
    assert ranking["automatic_action_taken"] is False
    for suggestion in ranking["suggestions"]:
        assert suggestion["automatic_action_taken"] is False
