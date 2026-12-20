"""全球扩展第二十三批分片C契约测试：前端消费权限授予分布面。

逐项复核（基线 653fbab8，第二十二批登记零调用余 28、真未
消费 23）：宿主 A./JarvisAdapter. 调用全量重数，零调用 28 名
（嵌套 helper 键不计）。与前批差：identityPrincipals/
listEnterpriseDocuments 已被 fe19 钻取钮真接（各 count 1），
expiringEnterpriseDocuments/toolWhitelist/listMemoryDecisions
各 count 1；新增零调用 desktopScreenUrl/browserScreenUrl
（电脑面走 desktopScreen/browserScreen 重复通道）、
connectAvatarSSE（living 走 avatarStream 重复通道）、
eventStream（islands live-updates 已调用）。内部组合/重复
通道已消费 10 名（searchBots/searchSessions 经 globalSearch、
updateAccountSettings 经 saveTimezone、listSubscriptionPresets
经 loadModelHub、testConnection 经 testProviderConn、
pushUnsubscribe 经 unregisterPushSubscription，及上三组），
真未消费 18 个其余或已有同面呈现、或动作/明细面不属既有
入口，登记不造假面（见 REGISTRY 第二十三批分片C增补）。

真缺口一处：权限授予分布 GET /v1/identity/permissions
（账号作用域扁平 grants，count/truncated + grant 行
kind/scope/identity_active/derived_resource）adapter
identityPermissions 已备前端零调用；身份账本行只呈主体
计数与 total_grants 总数，涉及主体数/不同权限串数/资源
类别数/非活跃主体仍持授予数全宿主零呈现
（identity_active/derived_resource count 0）。本批真接既有
设置>通用>系统 ops 行「权限授予」（不新增一级入口、不改
工作台形态，用量只在设置，桌面/手机同一 island）：

* 复用既有 adapter ``identityPermissions`` 单通道，宿主
  调用 count 实测恰好 1 防合并丢失，服务端账号作用域
  裁定不变；
* 计数-only：授予条数/涉及主体/不同权限/资源类别/
  非活跃主体仍持授予，不摊主体/权限名单，distinct 只在
  宿主内算计数，不把 principal/permission 原串写入文案；
* 截断（默认上限）/非活跃持授予 warning、读取失败如实
  分档，行带 data-state；
* 双入口 ui2-clean/ui2-workbench md5 一致。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_frontend_consumes_identity_permissions_surface():
    island = (ROOT / "frontend/src/workbench/settings-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
    assert "权限授予" in island
    assert "permGrantState" in island
    assert page.count('request("/v1/identity/permissions")') == 1
    # 防合并丢失：宿主接线调用 count 实测恰好一处
    assert page.count("A.identityPermissions()") == 1
    for label in ("授予 ", "涉及主体 ", "不同权限 ",
                  "资源类别 ", "非活跃主体仍持授予 ",
                  "只读计数不摊主体与权限名单",
                  "身份名单走既有身份账本行",
                  "读不到权限授予分布", "读取失败",
                  "已达返回上限", "授予分布正常",
                  "暂无权限授予"):
        assert label in page, label
    view = page[page.index("function opsPermGrantView()"):]
    view = view[:view.index("function opsSubsystemsView()")]
    for field in ("grants", "count", "truncated",
                  "identity_active", "derived_resource"):
        assert field in view, field
    # 计数-only：principal_id/permission 只作 distinct 集合键，
    # 不入文案；其余明细字段不读
    for leaked in ("derived_action",
                   "read_scope", "registry", "warnings",
                   "filters", "notes"):
        assert leaked not in view, leaked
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
