"""全球扩展第九批分片C契约测试：设置页消费出网登记面。

全球候选后端能力前端消费逐项复核：DBOS recovery-status、
Activepieces authorization、OTel tracing、structlog 日志保留、
ready/subsystems、排程队列均已真接（前批）；tenacity/cachetools/
portalocker/simpleeval/jsonschema/email-validator/packaging 为
后端基础设施无 UI 面（登记复核，不造假面）。

真缺口一处：出站登记表（src/security/egress_registry 唯一事实
来源，GET /v1/network/egress 只读投影，docstring 明示供「关于
与隐私」页展示）adapter ``networkEgress`` 已备但前端零调用
（ui2-clean 仅定义+导出，宿主从未调用），用户看不到哪些主机
会真实出网、是否含个人信息。本批在既有设置>通用>系统 ops
行内真接「出网登记」一行（不新增一级入口、不改工作台形态，
桌面/手机同一 island）：

* 复用既有 adapter ``networkEgress`` 单通道，不另开第二通道，
  服务端鉴权裁定不变（路由挂载 _require_settings_owner）；
* 文案按登记表实况如实呈现（登记主机数/真实出站处数/分组/
  可能含个人信息处数/读取失败），不摊主机名单与字段明细；
* 双入口 ui2-clean/ui2-workbench md5 一致。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from src.security.egress_registry import grouped_egress

ROOT = Path(__file__).resolve().parent.parent


def test_frontend_consumes_egress_registry_surface():
    island = (ROOT / "frontend/src/workbench/settings-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    assert "出网登记" in island
    assert "egressState" in island
    # 既有 adapter 单通道：定义一处、宿主调用一处
    assert page.count('request("/v1/network/egress")') == 1
    assert "A.networkEgress()" in page
    for label in ("真实出站", "可能含个人信息", "读取失败",
                  "登记表为单一事实来源", "不配置不出网"):
        assert label in page, label
    for item in ("工作", "组织架构", "连接模型", "设置"):
        assert item in page


def test_dual_entry_md5_identical():
    clean = hashlib.md5(
        (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
    bench = hashlib.md5(
        (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
    assert clean == bench


def test_grouped_egress_shape_consistent():
    payload = grouped_egress()
    entries = [e for g in payload["groups"] for e in g["entries"]]
    assert payload["total"] >= payload["egress_count"]
    assert payload["egress_count"] == len(entries)
    assert payload["placeholder_count"] == \
        payload["total"] - payload["egress_count"]
    for entry in entries:
        assert entry["egress"] is True
        assert entry["personal_data"].startswith(("是", "否", "视配置"))
        assert entry["default_state"]
