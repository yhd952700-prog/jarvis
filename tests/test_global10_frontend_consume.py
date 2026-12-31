"""全球扩展第十批分片C契约测试：设置页消费身份账本面。

全球候选后端能力前端消费逐项复核：DBOS recovery-status、
Activepieces authorization、OTel tracing、structlog 日志保留、
ready/subsystems、排程队列、出网登记均已真接（前批）；
tenacity/cachetools/portalocker/simpleeval/jsonschema/
email-validator/packaging/PyYAML 为后端基础设施无 UI 面
（登记复核，不造假面）。

真缺口一处：身份/权限可解释性面（src/gateway/identity 严格
只读，GET /v1/identity/summary，require_human_principal 服务端
裁定，模块 docstring 明示身份内核「从未出现在用户面前」）
adapter ``identitySummary`` 已备但前端零调用（ui2-clean 仅
定义+导出，宿主从未调用；P35 系统状态卡文案称身份总览已接，
实测其 diagnostics 处理只读 systemHealth），主体计数、权限
授予总数与注册表完整性提醒（被拒登记/清单不完整）对用户
不可见。本批在既有设置>通用>系统 ops 行内真接「身份账本」
一行（不新增一级入口、不改工作台形态，桌面/手机同一 island）：

* 复用既有 adapter ``identitySummary`` 单通道，不另开第二
  通道，服务端鉴权裁定不变；
* 文案按账本实况如实呈现（可见主体按人类/代理/服务、启用/
  暂停/已停用、权限授予总数、注册表提醒与被拒登记数、
  读取失败），不摊主体名单与权限明细，本行不赋权；
* 双入口 ui2-clean/ui2-workbench md5 一致。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from src.gateway.identity import summary

ROOT = Path(__file__).resolve().parent.parent


def test_frontend_consumes_identity_summary_surface():
    island = (ROOT / "frontend/src/workbench/settings-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    assert "身份账本" in island
    assert "identityState" in island
    # 既有 adapter 单通道：定义一处、宿主调用一处
    assert page.count('request("/v1/identity/summary")') == 1
    assert page.count("A.identitySummary()") == 1
    for label in ("可见主体", "权限授予共", "只读账本，本行不赋权",
                  "清单可能不完整", "被拒登记", "读取失败"):
        assert label in page, label
    for item in ("工作", "组织架构", "连接模型", "设置"):
        assert item in page


def test_dual_entry_md5_identical():
    clean = hashlib.md5(
        (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
    bench = hashlib.md5(
        (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
    assert clean == bench


def test_identity_summary_shape_consistent():
    payload = summary(_principal="test", payload=None)
    assert payload["read_only"] is True
    assert payload["total_principals"] == \
        sum(payload["by_kind"].values())
    assert payload["total_principals"] == \
        sum(payload["by_status"].values())
    assert payload["total_grants"] >= 0
    assert isinstance(payload["warnings"], list)
    registry = payload["registry"]
    assert isinstance(registry["rows_refused"], list)
    assert isinstance(registry["configured"], bool)
    assert isinstance(registry["integrity_enforced"], bool)
