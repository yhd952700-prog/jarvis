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
from typing import Any, Dict, List

from fastapi import APIRouter, Depends

from .account_context import AccountContext, require_account_principal
from ..common.log_value import judged_jsonable
from ..common.open_value import judged_text
from ..common.restart_value import judged_flag
from ..common.settings_value import judged_key_status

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
    for record in (models[:500]
                   if isinstance(models, (list, tuple)) else []):
        if not isinstance(record, dict):
            continue
        model_id = judged_text(record.get("id"), 200)
        if not model_id:
            continue
        # settings-check-d: raw status rode secret/container rows
        status = judged_key_status(key_status_payload(record))
        entries.append(
            {
                "id": model_id,
                "provider": judged_text(record.get("provider"), 200),
                "configured": judged_flag(status.get("key_present")),
                "key_status": status,
            }
        )
    default_id = judged_text(
        store.default_id(
            visible_to=scope.visible_to, allow_unowned=scope.allow_unowned
        ), 200)
    return {
        "models": entries,
        "count": len(entries),
        "default_id": default_id or None,
    }


def _logs_section() -> Dict[str, Any]:
    from .log_settings import _state

    return _state()


def _usage_section(context: AccountContext) -> Dict[str, Any]:
    from .account_usage import usage_summary

    owners = None
    if judged_flag(context.is_root) and type(context.subtree) in (
            list, tuple):
        # bare-string subtree must not split into char owners
        owners = [name for name in (
            judged_text(item, 200) for item in context.subtree)
            if name][:512]
    summary = usage_summary(
        judged_text(context.principal, 200),
        include_callers=judged_flag(context.is_root),
        owners=owners,
    )
    judged = judged_jsonable(summary)
    return judged if isinstance(judged, dict) else {}


def _account_section(context: AccountContext) -> Dict[str, Any]:
    subtree = context.subtree
    return {
        "principal": judged_text(context.principal, 200),
        "is_root": judged_flag(context.is_root),
        "standalone": judged_flag(context.standalone),
        "subtree_size": (len(subtree)
                         if isinstance(subtree, (list, tuple, set))
                         else 0),
    }


@router.get("/settings")
def get_system_settings(
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """一次调用返回模型 Key、日志、用量、账号四项（只读聚合）。"""
    sections: Dict[str, Any] = {}
    builders = (
        ("models", lambda: _models_section(
            judged_text(context.principal, 200))),
        ("logs", _logs_section),
        ("usage", lambda: _usage_section(context)),
        ("account", lambda: _account_section(context)),
    )
    for name, build in builders:
        try:
            sections[name] = build()
        except Exception as exc:  # noqa: BLE001 - 单项失败不拖垮聚合
            logger.warning(
                "system settings section %s failed: %s",
                name, type(exc).__name__)
            sections[name] = {"error": type(exc).__name__}
    sections["ok"] = all(
        isinstance(value, dict) and "error" not in value
        for value in sections.values()
    )
    return sections
