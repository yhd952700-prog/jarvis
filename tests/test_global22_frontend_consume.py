"""全球扩展第二十二批分片C契约测试（合并去重版）。

分片C原真接设置 ops 行「记忆决定」计数面；合并期间 fe19 已先行
真接同一 adapter（记忆卡「记忆决定」钮、Space 口径
A.listMemoryDecisions("",curSpaceId())）并入 integration。唯一权威
防重叠：同一 adapter 只保留一处宿主消费，保 fe19 Space 口径面，
删 global22 ops 行重复消费（memDecision 字段/行/宿主调用全删）。
本测钉住单消费与双入口一致，防合并丢失与重复通道复发。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_frontend_consumes_memory_decisions_single_surface():
    island = (ROOT / "frontend/src/workbench/settings-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    assert "记忆决定" in island
    # 重复消费面已删，不复发
    assert "memDecision" not in island
    assert "memDecision" not in page
    assert page.count('request("/v1/memory/decisions"') == 1
    # 唯一宿主消费：fe19 Space 口径，count 恰好一处
    assert page.count('A.listMemoryDecisions("",curSpaceId())') == 1
    assert page.count("A.listMemoryDecisions()") == 0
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
