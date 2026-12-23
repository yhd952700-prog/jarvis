"""B28 连接器适配器契约核销目录（单一派生，不另起登记表）。

服务集 = 27 个适配器（registry.ADAPTER_CLASS_NAMES）∪ 连接中心
PROVIDERS（9 个，含 gmail/google-drive/whatsapp/telegram/x 等无
适配器类的渠道服务），重叠服务只登记一次。每一行如实标注：
适配器类、写方法数（中央审批门覆盖口径）、auth 形态、默认 scopes、
OAuth 是否真可用、上游单 Key 是否可验、账号面连接路径。前端迁
账号面时读 ``GET /v1/connect-apps/catalog`` 取服务目录，不再依赖
旧 ``/v1/connection-center`` 聚合列表；旧路由删除前置见
docs/B28-ADAPTER-CONTRACT-20261223.md 界面队列。
"""
from __future__ import annotations

import ast
from pathlib import Path
from typing import Any, Dict, List, Optional

from .base_adapter import AuthType
from .connection_center import PROVIDERS, oauth_available
from .registry import ADAPTER_CLASS_NAMES
from .write_registry import coverage_report

#: 多字段凭据服务：账号面专用端点（单 Key 端点装不下）。
_MULTIFIELD_CONNECT = {
    "wordpress": "connect-wordpress",
    "slack": "connect-slack",
}


def _declared_auth(key: str) -> Optional[str]:
    path = Path(__file__).resolve().parent / f"{key}_adapter.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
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


def _connect_path(service_id: str, meta: Dict[str, Any]) -> str:
    if service_id in _MULTIFIELD_CONNECT:
        return _MULTIFIELD_CONNECT[service_id]
    if oauth_available(service_id):
        return "oauth"
    return "connect-api-key"


def adapter_catalog() -> Dict[str, Any]:
    """逐服务核销清单。计数与写门覆盖同源 coverage_report。"""
    from .connect_apps import UPSTREAM_VERIFIABLE_SERVICES

    report = coverage_report()
    registered = report["registered"]
    services: List[Dict[str, Any]] = []
    for service_id in sorted(set(ADAPTER_CLASS_NAMES) | set(PROVIDERS)):
        meta = PROVIDERS.get(service_id, {})
        class_name = ADAPTER_CLASS_NAMES.get(service_id)
        services.append({
            "service_id": service_id,
            "display_name": meta.get("display_name")
            or service_id.replace("_", " ").title(),
            "adapter_class": class_name,
            "adapter_module": (f"src.integrations.{service_id}_adapter"
                               if class_name else None),
            "write_methods": len(registered.get(class_name, []))
            if class_name else 0,
            "auth_method": meta.get("auth_method")
            or (_declared_auth(service_id) if class_name else None),
            "default_scopes": list(meta.get("default_scopes") or []),
            "oauth_available": oauth_available(service_id),
            "upstream_verifiable": service_id
            in UPSTREAM_VERIFIABLE_SERVICES,
            "connect_path": _connect_path(service_id, meta),
            "channel": bool(meta.get("channel")),
        })
    return {
        "services": services,
        "service_count": len(services),
        "adapter_count": len(ADAPTER_CLASS_NAMES),
        "provider_count": len(PROVIDERS),
        "registered_write_methods": report["registered_write_methods"],
        "write_bypass_count": report["bypass_count"],
    }
