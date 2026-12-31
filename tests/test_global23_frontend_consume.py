"""全球扩展第二十三批分片C契约测试：权限授予面单消费去重。

逐项复核（基线 653fbab8）见 REGISTRY 第二十三批分片C增补：
adapter 零调用 28 名、真未消费 18，选 identityPermissions
（GET /v1/identity/permissions）真接。分片C 原以设置>通用>
系统 ops 行「权限授予」计数-only 自动消费（d39fb04c）；
合并续跑语义同步 integration 时 fe20（8cabe1a9）已先行以
身份账本行「看权限名单」钮真接同一 adapter 入 integration。
唯一权威去重（global22/fe19 先例）：保 fe20 面、删 global23
permGrant 重复消费（opsPermGrantView/自动调用/快照字段全删），
宿主 A.identityPermissions() 调用 count 恰好 1。本测改钉
单消费：fe20 钮与名单行在位、permGrant 面零残留、双入口
md5 一致、后端形状对齐。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_frontend_consumes_identity_permissions_surface():
    island = (ROOT / "frontend/src/workbench/settings-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    # fe20 单消费面在位（身份账本行看权限名单钮 + 名单行）
    assert "看权限名单" in island
    assert "identityPerms" in island
    assert page.count('request("/v1/identity/permissions")') == 1
    # 防合并丢失 + 防重复消费：宿主接线调用 count 恰好一处
    assert page.count("A.identityPermissions()") == 1
    assert 'act==="identity-perms"' in page
    for label in ("权限名单（账号作用域内，后端裁定，只读）：共 ",
                  "条授权", "已达上限截断", "读不到权限名单"):
        assert label in page, label
    # global23 permGrant 重复消费已删净，零残留
    for gone in ("opsPermGrantView", "opsSt.permGrant",
                 "permGrantState", "权限授予分布"):
        assert gone not in page, gone
        assert gone not in island, gone
    for item in ("工作", "组织架构", "连接模型", "设置"):
        assert item in page


def test_dual_entry_md5_identical():
    clean = hashlib.md5(
        (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
    bench = hashlib.md5(
        (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
    assert clean == bench


def test_identity_permissions_shape_consistent():
    """后端 permissions 返回形状与前端消费字段对齐。"""
    src = ROOT / "src/gateway/identity.py"
    if not src.exists():
        import pytest
        pytest.skip("src not in sparse checkout")
    text = src.read_text(encoding="utf-8")
    start = text.index('@router.get("/permissions")')
    body = text[start:start + 2600]
    for field in ('"grants"', '"count"', '"truncated"'):
        assert field in body, field
    for field in ('"identity_active"', '"derived_resource"',
                  '"kind"', '"scope"'):
        assert field in text, field
