"""系统设置聚合端点（Wave 2 P1-9，第三层 JARVIS 系统管理）。

``GET /v1/system/settings`` 一次调用聚合四项（只读聚合，不回显敏感值）：

- ``models``：模型列表 + 每个模型的 Key 状态（是否已配/掩码状态，
  绝无 Key 片段——``key_status_payload`` 本身只给状态）；
- ``logs``：日志保留与用量（``log_settings._state()``）；
- ``usage``：当前账号可见的用量（``usage_summary``）；
- ``account``：当前账号（主体/是否根/子树规模）。

第三层能力，只供管理页调用，绝不放首页（挂载时与日志设置路由同一口径：
``_require_settings_owner``——GET 允许查看，写操作仅限根账号；本端点
只有 GET）。某一项来源失败时该项记 ``error``，不拖垮其余三项。
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends

from .account_context import AccountContext, require_account_principal

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/system", tags=["settings"])


def _models_section(principal: str) -> Dict[str, Any]:
    """模型 Key 聚合：只回是否已配/状态，绝无 Key 值与 Key 片段。"""
    from ..ai.key_limits import key_status_payload
    from ..ai.model_config import get_model_config_store
    from .account_context import key_scope_for

    scope = key_scope_for(principal=principal)
    store = get_model_config_store()
    models = store.list_models(
        visible_to=scope.visible_to, allow_unowned=scope.allow_unowned
    )
    entries: List[Dict[str, Any]] = []
    for record in models:
        status = key_status_payload(record)
        entries.append(
            {
                "id": str(record.get("id") or ""),
                "provider": str(record.get("provider") or ""),
                "configured": bool(status.get("key_present")),
                "key_status": status,
            }
        )
    return {
        "models": entries,
        "count": len(entries),
        "default_id": store.default_id(
            visible_to=scope.visible_to, allow_unowned=scope.allow_unowned
        ),
    }


def _logs_section() -> Dict[str, Any]:
    from .log_settings import _state

    return _state()


def _usage_section(context: AccountContext) -> Dict[str, Any]:
    from .account_usage import usage_summary

    return usage_summary(
        context.principal,
        include_callers=bool(context.is_root),
        owners=list(context.subtree) if context.is_root else None,
    )


def _account_section(context: AccountContext) -> Dict[str, Any]:
    return {
        "principal": context.principal,
        "is_root": bool(context.is_root),
        "standalone": bool(context.standalone),
        "subtree_size": len(context.subtree),
    }


@router.get("/settings")
def get_system_settings(
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """一次调用返回模型 Key、日志、用量、账号四项（只读聚合）。"""
    sections: Dict[str, Any] = {}
    builders = (
        ("models", lambda: _models_section(context.principal)),
        ("logs", _logs_section),
        ("usage", lambda: _usage_section(context)),
        ("account", lambda: _account_section(context)),
    )
    for name, build in builders:
        try:
            sections[name] = build()
        except Exception as exc:  # noqa: BLE001 - 单项失败不拖垮聚合
            logger.warning("system settings section %s failed: %s", name, exc)
            sections[name] = {"error": str(exc)}
    sections["ok"] = all(
        isinstance(value, dict) and "error" not in value
        for value in sections.values()
    )
    return sections
