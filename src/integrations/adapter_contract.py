"""B28 连接器适配器契约核销目录（单一派生，不另起登记表）。

服务集 = 27 个适配器（registry.ADAPTER_CLASS_NAMES）∪ 连接中心
PROVIDERS（9 个，含 gmail/google-drive/whatsapp/telegram/x 等无
适配器类的渠道服务），重叠服务只登记一次。每一行如实标注：
适配器类、写方法数（中央审批门覆盖口径）、auth 形态、默认 scopes、
OAuth 是否真可用、上游单 Key 是否可验、账号面连接路径。前端迁
账号面读 ``GET /v1/connect-apps/catalog`` 取服务目录（旧
``/v1/connection-center`` 聚合列表已于 2026-12-23 删除）。

判定唯一权威是 TS 核心
``sidecar/src/adapter-catalog-judgement.ts``
（双引擎 221A 真移植，判定形态 Paperclip MIT
validators，IPC ``adapter.catalog``）：服务集并集
去重排序、display 回落、adapter_module 派生、
write_methods 选取、auth 元数据/声明优先序、
scopes 选取、connect_path 多字段>oauth>api-key
优先序（含多字段表）与目录计数。此前 Python
判定已删，本模块只做分阶段探针适配保旧序短路：
select（上游导入/coverage/registered/注册表键
迭代）、connect、逐服务探针、final 计数探针。
typed facts 进 IPC（探针结果、真值事实、计数）；
service id 是公开注册表常量进 IPC 供 TS 排序，
display/class/auth/scopes/report 原文不进本地
回填。global_legacy 信封。核心不可用上抛
fail-closed，绝不本地编造目录。冷路径（连接
应用目录路由）。

怪癖保：重叠服务只登记一次、display 回落为
下划线空格化后 title、class 为假无 module 且
write_methods 为 0、声明 auth 只在元数据 auth
为假且有 class 时咨询、oauth 先探字段再探
connect 路径（多字段胜出时不探第二次）、探针
错误只在旧判定抛出处按旧序抛。登记收窄：
注册表键为 str 常量，非 str service id 在 TS
核 fail-closed 抛 TypeError（不复刻旧 sorted/
replace 行为），str 子类 eq/hash/title 重写不
honoured（精确存储值）。
"""
from __future__ import annotations

import ast
from pathlib import Path
from typing import Any

from src.common.atomic_write import read_bounded_text

from .base_adapter import AuthType
from .connection_center import PROVIDERS, oauth_available
from .registry import ADAPTER_CLASS_NAMES
from .write_registry import coverage_report


def _declared_auth(key: str) -> str | None:
    path = Path(__file__).resolve().parent / f"{key}_adapter.py"
    tree = ast.parse(read_bounded_text(path))
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and isinstance(
                node.value, ast.Attribute):
            targets = [t.attr for t in node.targets
                       if isinstance(t, ast.Attribute)]
            if "auth_type" in targets and isinstance(
                    node.value.value, ast.Name) and \
                    node.value.value.id == "AuthType":
                return AuthType[node.value.attr].value
    return None


def _judge(params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.adapter_catalog_judgement import GLOBAL_SPACE, judge

    verdict = judge("adapter_catalog", GLOBAL_SPACE, params)
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        if source == "key_type":
            raise TypeError(
                "adapter catalog service id must be str, not "
                f"{verdict.get('type_name')}")
        raise TypeError(
            f"adapter catalog probe {source} failed "
            "without a captured error")
    return verdict


def _key_fact(key: Any) -> dict[str, Any]:
    if isinstance(key, str):
        return {"kind": "str", "value": str.__str__(key),
                "type_name": "str"}
    return {"kind": "other", "value": None,
            "type_name": type(key).__name__}


def adapter_catalog() -> dict[str, Any]:
    """逐服务核销清单。计数与写门覆盖同源 coverage_report。"""
    errors: dict[str, BaseException] = {}
    upstream: Any = ()
    report: Any = {}
    registered: Any = {}
    adapter_keys: list[Any] = []
    provider_keys: list[Any] = []
    stage = "upstream_import"
    try:
        from .connect_apps import UPSTREAM_VERIFIABLE_SERVICES

        upstream = UPSTREAM_VERIFIABLE_SERVICES
        stage = "coverage"
        report = coverage_report()
        stage = "registered"
        registered = report["registered"]
        stage = "adapter_keys"
        adapter_keys = [key for key in ADAPTER_CLASS_NAMES]  # noqa: C416 - list() would probe __len__
        stage = "provider_keys"
        provider_keys = [key for key in PROVIDERS]  # noqa: C416 - list() would probe __len__
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors[stage] = exc
    verdict = _judge({
        "phase": "select",
        "adapter_keys": [_key_fact(k) for k in adapter_keys],
        "provider_keys": [_key_fact(k) for k in provider_keys],
        "error_source": next(iter(errors), None),
    }, errors)

    services: list[dict[str, Any]] = []
    for service_id in verdict.get("service_ids") or []:
        services.append(_service_row(
            service_id, registered, upstream))

    errors = {}
    adapter_count = provider_count = 0
    registered_write_methods: Any = None
    bypass_count: Any = None
    stage = "adapter_len"
    try:
        adapter_count = len(ADAPTER_CLASS_NAMES)
        stage = "provider_len"
        provider_count = len(PROVIDERS)
        stage = "registered_write_methods"
        registered_write_methods = report["registered_write_methods"]
        stage = "bypass_count"
        bypass_count = report["bypass_count"]
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors[stage] = exc
    final = _judge({
        "phase": "final",
        "service_count": len(services),
        "adapter_count": adapter_count,
        "provider_count": provider_count,
        "error_source": next(iter(errors), None),
    }, errors)
    return {
        "services": services,
        "service_count": final.get("service_count"),
        "adapter_count": final.get("adapter_count"),
        "provider_count": final.get("provider_count"),
        "registered_write_methods": registered_write_methods,
        "write_bypass_count": bypass_count,
    }


def _service_row(service_id: str, registered: Any,
                 upstream: Any) -> dict[str, Any]:
    errors: dict[str, BaseException] = {}
    meta: Any = {}
    class_name: Any = None
    display_raw: Any = None
    display_truthy = False
    class_truthy_module = False
    class_truthy_write = False
    write_count: int | None = None
    auth_raw: Any = None
    auth_truthy = False
    class_truthy_auth = False
    declared: Any = None
    scopes_list: list[Any] = []
    scopes_truthy = False
    oauth_raw: Any = None
    upstream_verifiable = False
    stage = "meta_get"
    try:
        meta = PROVIDERS.get(service_id, {})
        stage = "class_get"
        class_name = ADAPTER_CLASS_NAMES.get(service_id)
        stage = "display_get"
        display_raw = meta.get("display_name")
        stage = "display_truthy"
        display_truthy = bool(display_raw)
        stage = "class_truthy_module"
        class_truthy_module = bool(class_name)
        stage = "class_truthy_write"
        class_truthy_write = bool(class_name)
        if class_truthy_write:
            stage = "write_get"
            write_list = registered.get(class_name, [])
            stage = "write_len"
            write_count = len(write_list)
        stage = "auth_get"
        auth_raw = meta.get("auth_method")
        stage = "auth_truthy"
        auth_truthy = bool(auth_raw)
        if not auth_truthy:
            stage = "class_truthy_auth"
            class_truthy_auth = bool(class_name)
        if not auth_truthy and class_truthy_auth:
            stage = "declared_auth"
            declared = _declared_auth(service_id)
        stage = "scopes_get"
        scopes_raw = meta.get("default_scopes")
        stage = "scopes_truthy"
        scopes_truthy = bool(scopes_raw)
        if scopes_truthy:
            stage = "scopes_list"
            scopes_list = list(scopes_raw)
        stage = "oauth_field"
        oauth_raw = oauth_available(service_id)
        stage = "upstream_in"
        upstream_verifiable = service_id in upstream
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors[stage] = exc
    if errors:
        _judge({
            "phase": "service", "service_id": service_id,
            "error_source": next(iter(errors), None),
        }, errors)

    connect = _judge({
        "phase": "connect", "service_id": service_id,
        "error_source": None,
    }, {})
    errors = {}
    oauth2_truthy = False
    channel = False
    stage = "oauth_connect"
    try:
        if connect.get("need_oauth2"):
            oauth2_truthy = bool(oauth_available(service_id))
        stage = "channel_get"
        channel_raw = meta.get("channel")
        stage = "channel_truthy"
        channel = bool(channel_raw)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors[stage] = exc
    verdict = _judge({
        "phase": "service",
        "service_id": service_id,
        "display_truthy": display_truthy,
        "class_truthy_module": class_truthy_module,
        "class_truthy_write": class_truthy_write,
        "write_count": write_count,
        "auth_truthy": auth_truthy,
        "class_truthy_auth": class_truthy_auth,
        "declared_present": declared is not None,
        "scopes_truthy": scopes_truthy,
        "oauth2_truthy": oauth2_truthy,
        "upstream_verifiable": upstream_verifiable,
        "channel": channel,
        "error_source": next(iter(errors), None),
    }, errors)
    return {
        "service_id": service_id,
        "display_name": (
            display_raw
            if verdict.get("display_source") == "meta"
            else verdict.get("display_fallback")),
        "adapter_class": class_name,
        "adapter_module": verdict.get("adapter_module"),
        "write_methods": verdict.get("write_methods"),
        "auth_method": (
            auth_raw if verdict.get("auth_source") == "meta"
            else declared
            if verdict.get("auth_source") == "declared"
            else None),
        "default_scopes": (
            scopes_list
            if verdict.get("scopes_source") == "meta" else []),
        "oauth_available": oauth_raw,
        "upstream_verifiable": verdict.get("upstream_verifiable"),
        "connect_path": verdict.get("connect_path"),
        "channel": verdict.get("channel"),
    }
