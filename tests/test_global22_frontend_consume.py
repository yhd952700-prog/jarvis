"""全球扩展第二十二批分片C契约测试：前端消费记忆决定汇总面。

逐项复核（基线 314e6deb，第二十一批登记零调用 adapter 余 29）：
宿主 A./JarvisAdapter. 调用实测对版；其中 searchBots/searchSessions
经 globalSearch、updateAccountSettings 经 saveTimezone、
listSubscriptionPresets 经 loadModelHub、testConnection 经
testProviderConn 为 adapter 内部组合已消费，pushUnsubscribe 宿主走
unregisterPushSubscription 重复通道，真未消费 24 个其余或已有同面
呈现、或动作/明细面不属既有入口，登记不造假面（见 REGISTRY
第二十二批分片C增补）。

真缺口一处：记忆决定 GET /v1/memory/decisions（账号作用域 +
Space 实体门过滤，decisions[] 带 scope/space_scope/hits）adapter
listMemoryDecisions 已备前端零调用，决定计数全宿主零呈现
（decisions/hits 宿主 count 0；p35 记忆卡只走条目搜索/导出/删除，
未归属记忆认领面只摊 legacy 条目不报决定计数）。本批真接既有
设置>通用>系统 ops 行「记忆决定」（不新增一级入口、不改工作台
形态，用量只在设置，桌面/手机同一 island）：

* 复用既有 adapter ``listMemoryDecisions`` 单通道，宿主调用
  count 实测防合并丢失，服务端账号/Space 裁定不变；
* 计数-only：决定总数/全局共享/Bot 专用/未归属旧决定/累计命中，
  不摊 trigger/action 名单，不读 owner/bot_id/id/created_at
  等明细字段；
* 未归属旧决定 warning 指既有认领面、读取失败如实分档，
  行带 data-state；
* 双入口 ui2-clean/ui2-workbench md5 一致。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_frontend_consumes_memory_decisions_surface():
    island = (ROOT / "frontend/src/workbench/settings-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
    assert "记忆决定" in island
    assert "memDecisionState" in island
    assert page.count('request("/v1/memory/decisions"') == 1
    # 防合并丢失：宿主接线调用 count 实测恰好一处
    assert page.count("A.listMemoryDecisions()") == 1
    for label in ("记忆决定共 ", "全局共享 ", "Bot 专用 ",
                  "未归属旧决定 ", "累计命中 ",
                  "只读计数不摊决定内容",
                  "认领走既有未归属记忆认领面",
                  "读不到记忆决定汇总", "读取失败",
                  "决定正常", "暂无记忆决定"):
        assert label in page, label
    view = page[page.index("function opsMemDecisionView()"):]
    view = view[:view.index("function opsSnapshot()")]
    for field in ("decisions", "scope", "space_scope", "hits",
                  "global_legacy"):
        assert field in view, field
    for leaked in ("trigger", "action", "owner", "bot_id",
                   "created_at", "updated_at", "claim_deadline"):
        assert leaked not in view, leaked
    for item in ("工作", "组织架构", "连接模型", "设置"):
        assert item in page


def test_dual_entry_md5_identical():
    clean = hashlib.md5(
        (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
    bench = hashlib.md5(
        (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
    assert clean == bench


def test_memory_decisions_shape_consistent():
    """后端 decisions 返回形状与前端消费字段对齐。"""
    src = ROOT / "src/gateway/account_memory.py"
    if not src.exists():
        import pytest
        pytest.skip("src not in sparse checkout")
    text = src.read_text(encoding="utf-8")
    start = text.index('@router.get("/decisions")')
    body = text[start:start + 900]
    assert '"decisions"' in body
    for field in ('"scope"', '"space_scope"', '"hits"',
                  '"global_legacy"'):
        assert field in text, field
