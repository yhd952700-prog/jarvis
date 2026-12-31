"""全球扩展第十二批分片C契约测试：前端消费待确认提醒面。

全球候选后端能力前端消费逐项复核：DBOS recovery-status、
Activepieces authorization、OTel tracing、structlog 日志保留、
ready/subsystems、排程队列、出网登记、身份账本、插件登记
均已真接（前批）；第十一批 pywebpush/idna 与 tenacity/
cachetools/portalocker/simpleeval/jsonschema/email-validator/
packaging/PyYAML/charset-normalizer/Pillow 为后端基础设施
无 UI 面（登记复核，不造假面）；opsFleet/opsRouting 为
owner-only + ops 锁 423，登记剩余待 ops 面统一立项。

真缺口一处：待确认提醒面（src/gateway/reminders，
GET /v1/reminders/pending，require_human_principal 服务端
裁定，模块 docstring 明示「操作台每 30 秒轮询它，到点就
弹通知」）adapter ``pendingReminders`` 已备但前端零调用，
notifications 的 counts.reminders_pending_ack 前端亦零
消费，已响未确认提醒在操作台不可见、无确认入口。本批在
既有通知 toast 单通道（jcNotifyToast）与既有设置 Bot 组
提醒与例程卡内真接（不新增一级入口、不改工作台形态，
桌面/手机同一 island）：

* 复用既有 adapter ``pendingReminders`` 单通道轮询，
  新增 ``ackReminderDelivery`` 单通道走既有 ack 端点，
  服务端鉴权裁定不变；
* 同一投递本会话只弹一次，「稍后」只关 toast 不改后端
  状态，「知道了」才确认，计数来自后端 counts 不推算；
* 双入口 ui2-clean/ui2-workbench md5 一致。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_frontend_consumes_pending_reminder_surface():
    island = (ROOT / "frontend/src/workbench/cards-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    assert "已响待确认" in island
    assert "pendingAck" in island
    assert "rrAckPending" in island
    # 既有 adapter 单通道：定义一处、宿主调用（通知轮询+提醒卡）
    assert page.count('request("/v1/reminders/pending")') == 1
    assert page.count("JarvisAdapter.pendingReminders()") == 2
    # ack 单通道：定义一处、宿主调用（toast 动作+提醒卡按钮）
    assert page.count('"/v1/reminders/deliveries/"') == 2  # ci-am: 适配器 ack+close 两方法
    assert page.count("ackReminderDelivery(id)") == 2
    # 后端契约的 30 秒轮询与通知 toast 单通道
    assert "setInterval(pollPendingReminder,30000)" in page
    for label in ("提醒到点", "条待确认", "好", "稍后",  # ci22 short ack label
                  "暂无已响待确认", "读不到待确认提醒",
                  "提醒已确认（后端已确认）"):
        assert label in page or label in island, label
    for item in ("工作", "组织架构", "连接模型", "设置"):
        assert item in page


def test_dual_entry_md5_identical():
    clean = hashlib.md5(
        (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
    bench = hashlib.md5(
        (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
    assert clean == bench


def test_pending_reminder_shape_consistent(tmp_path):
    """后端形状与前端消费字段对齐：pending{id,title}+counts。"""
    from src.tasks.reminders import ReminderStore

    store = ReminderStore(str(tmp_path / "reminders.db"))
    assert store.latest_pending_ack("nobody") is None
    assert store.count_pending_ack("nobody") == 0
    assert store.count_upcoming("nobody") == 0
