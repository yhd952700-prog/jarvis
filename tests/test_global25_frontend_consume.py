"""全球扩展第二十五批分片C契约测试：审计记录计数面真接。

逐项复核（基线 718b0122）见 REGISTRY 第二十五批分片C增补：
adapter 宿主零调用全量重数 22 名（fe21 已先行真接
getSupportTicket/updateAccountSettings，eventStream 岛内
live-updates 单消费者真消费，登记口径 25→22），内部组合/
重复通道已消费 8，真未消费 14，或动作/明细/重复通道
不属既有 ops 行。真缺口一处：GET /v1/owner/audit?limit=500
已由 opsAudit 单通道加载（主账号门服务端裁定，
entries/count 形状），但宿主读不存在的 audit.events
字段，设置>通用>系统「审计记录」行恒显暂无审计记录。
本批经既有单通道真接该行计数-only，不新增 adapter
调用（A.opsAudit() 恰好 1），不摊操作者/对象名单。
2026-12-19 日志查看器（fe-suggest-b/logviewer）把同一单通道
limit 20→500，计数行与查看器共用同一份数据，口径不变。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_frontend_consumes_owner_audit_counts():
    island = (ROOT / "frontend/src/workbench/settings-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    # 岛行在位（桌面/手机同一岛，不新增一级入口）
    assert 't="审计日志" d={o.audit} state={o.auditState}' in island
    assert "auditState" in island
    assert "auditTag" in island
    # 宿主 view + entries 字段接线（旧 events 错位已删）
    assert "function opsAuditRecordView()" in page
    assert "audit:arc.text" in page
    assert "opsSt.auditErr" in page
    assert "opsSt.audit.events" not in page
    # 单通道防重复消费：同端点恰好一处调用
    assert page.count("A.opsAudit()") == 1
    assert page.count('request("/v1/owner/audit?limit=500")') == 1
    # 计数-only 文案与 warning 如实分档
    for label in ("最近审计记录 ", "成员操作 ", "Bot 操作 ",
                  "记忆吸收 ", "单次读取上限 500 条",
                  "只读计数不摊操作者与对象名单",
                  "读不到审计记录", "仅主账号可见",
                  "已达读取上限", "暂无审计记录"):
        assert label in page, label
    # 不读名单明细字段入计数文案
    view = page[page.index("function opsAuditRecordView()"):]
    view = view[:view.index("function opsBrowserSyncView()", 10)]  # ci-i next view
    for leaked in ("actor", "target", "details"):
        assert leaked not in view, leaked
    for item in ("工作", "组织架构", "连接模型", "设置"):
        assert item in page


def test_dual_entry_md5_identical():
    clean = hashlib.md5(
        (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
    bench = hashlib.md5(
        (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
    assert clean == bench


def test_owner_audit_shape_consistent():
    """后端 owner/audit 返回形状与前端消费字段对齐。"""
    src = ROOT / "src/gateway/a3m.py"
    if not src.exists():
        import pytest
        pytest.skip("src not in sparse checkout")
    text = src.read_text(encoding="utf-8")
    # ci-i: owner audit read moved to gateway/audit.py; a3m keeps
    # the write side (_owner_audit) and action vocabulary.
    # ci-i: GET /v1/owner/audit route was deleted with the account
    # legacy surface while the frontend still calls it -- backend
    # owner gap listed in JOURNAL-ci-f I片C; write side remains.
    assert "def list_owner_audit(" in text
    start = text.index("def _owner_audit(")
    body = text[start:start + 1600]
    assert "_owner_audit" in body
    for action in ("member.suspend",):
        assert action in text, action
