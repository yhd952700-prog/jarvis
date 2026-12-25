"""全球扩展第十一批分片C契约测试：设置页消费插件登记面。

全球候选后端能力前端消费逐项复核：DBOS recovery-status、
Activepieces authorization、OTel tracing、structlog 日志保留、
ready/subsystems、排程队列、出网登记、身份账本均已真接
（前批）；tenacity/cachetools/portalocker/simpleeval/
jsonschema/email-validator/packaging/PyYAML/charset-normalizer/
Pillow 为后端基础设施无 UI 面（登记复核，不造假面）。

真缺口一处：插件登记面（src/gateway/plugins，GET /v1/plugins，
require_human_principal 服务端裁定，模块 docstring 明示把已
注册插件「真实呈现给人类」、hidden 历史占位「由前端用灰字
如实说明」）adapter ``listPlugins`` 已备但前端零调用
（ui2-clean 仅定义+导出，宿主从未调用；既有插件启动卡读
/v1/startup 启动状态，与登记表 total/active/hidden 是两面），
登记数、已激活数与不可激活占位数对用户不可见。本批在既有
设置>通用>系统 ops 行内真接「插件登记」一行（不新增一级
入口、不改工作台形态，桌面/手机同一 island）：

* 复用既有 adapter ``listPlugins`` 单通道，不另开第二
  通道，服务端鉴权裁定不变，激活仍走管理员流程不在此触发；
* 文案按登记实况如实呈现（可加载登记数、已激活、内置、
  待激活、历史占位未列入数、带错误数、读取失败），
  不摊插件名单；
* 双入口 ui2-clean/ui2-workbench md5 一致。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from src.gateway.plugins import list_plugins

ROOT = Path(__file__).resolve().parent.parent


def test_frontend_consumes_plugin_registry_surface():
    island = (ROOT / "frontend/src/workbench/settings-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    assert "插件登记" in island
    assert "pluginsState" in island
    # 既有 adapter 单通道：定义一处、宿主调用两处（设置行+stock16 动作）
    assert page.count('request("/v1/plugins")') == 1
    assert page.count("A.listPlugins()") == 2  # ci-cz: 设置插件登记行 + stock16 看插件清单动作，两处显式消费同一单通道
    for label in ("个可加载插件", "历史占位登记不可激活，未列入",
                  "本行只读，激活走管理员流程", "个插件带错误状态",
                  "读不到插件登记"):
        assert label in page, label
    for item in ("工作", "组织架构", "连接模型", "设置"):
        assert item in page


def test_dual_entry_md5_identical():
    clean = hashlib.md5(
        (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
    bench = hashlib.md5(
        (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
    assert clean == bench


def test_plugin_registry_shape_consistent():
    payload = list_plugins(space_id=None, principal="test", context=None)
    rows = payload["plugins"]
    assert payload["total"] == len(rows)
    assert payload["active"] == sum(1 for row in rows if row["active"])
    assert payload["hidden"] >= 0
    for row in rows:
        # 内核插件 system global，诚实标注不伪造 Space 归属
        assert row["space_id"] == ""
        assert row["activatable"] or row["active"] or row["builtin"]
