"""定义形状判定唯一权威（definition-check 2026-12-27）。

工作流定义适配结果与错误码定义/注册表共用本判定：核心结果只留
白名单键、变量 secret 键丢弃、身份以已判定入参为准；枚举只认
真枚举或其名/值文本；注册表篡改形状读空；消息参数 secret 键
丢弃。通用判定委托 registry_value / error_value / log_value，
不另立副本。垃圾 fail-closed，容器 repr（含 secret）永不骑行。
"""
from __future__ import annotations

from enum import Enum
from typing import Any, Dict, Optional, Type

from src.common.error_value import judged_error_extra
from src.common.log_value import judged_jsonable
from src.common.redaction import redact_text
from src.common.registry_value import (
    error_code_or_none, flag_or_none, http_status_or_none,
    registry_optional_text_or_none, registry_text_or_none)

__all__ = [
    "clean_definition_outcome", "clean_message_params",
    "definition_code_or_none", "definition_details",
    "definition_flag", "definition_http_status", "definition_message",
    "definition_optional_text", "definition_text",
    "judged_enum", "registry_rows",
]

_DEFINITION_KEYS = frozenset({
    "schema_version", "name", "description", "enabled", "variables",
    "nodes", "edges", "triggers", "owner_account_id", "created_by",
})


def clean_definition_outcome(definition: Dict[str, Any],
                             owner: str, creator: str) -> Dict[str, Any]:
    """白名单键 + 变量清洗 + 身份以已判定入参覆盖核心回吐。"""
    out = {k: v for k, v in definition.items() if k in _DEFINITION_KEYS}
    variables = out.get("variables")
    if isinstance(variables, dict):
        cleaned = judged_jsonable(variables, redact=redact_text)
        out["variables"] = cleaned if isinstance(cleaned, dict) else {}
    out["owner_account_id"] = owner
    out["created_by"] = creator
    return out


def judged_enum(value: Any, enum_cls: Type[Enum],
                default: Optional[Enum] = None) -> Optional[Enum]:
    if isinstance(value, enum_cls):
        return value
    if isinstance(value, str):
        text = value.strip()
        for member in enum_cls:
            if text == member.name or text == str(member.value) or \
                    text.casefold() == member.name.casefold() or \
                    text.casefold() == str(member.value).casefold():
                return member
    return default


def definition_code_or_none(value: Any) -> Optional[str]:
    return error_code_or_none(value)


def definition_text(value: Any, default: str) -> str:
    judged = registry_text_or_none(value)
    return judged if judged is not None else default


def definition_optional_text(value: Any) -> str:
    judged = registry_optional_text_or_none(value)
    return judged if judged is not None else ""


def definition_http_status(value: Any) -> int:
    judged = http_status_or_none(value)
    return judged if judged is not None else 500


def definition_flag(value: Any) -> bool:
    judged = flag_or_none(value)
    return judged if judged is not None else False


def definition_details(value: Any) -> Dict[str, Any]:
    return judged_error_extra(value)


def definition_message(value: Any) -> str:
    return definition_text(value, "An error occurred")


def clean_message_params(value: Any) -> Dict[str, Any]:
    if not isinstance(value, dict):
        return {}
    cleaned = judged_jsonable(value, redact=redact_text)
    return cleaned if isinstance(cleaned, dict) else {}


def registry_rows(value: Any) -> Dict[str, Any]:
    return value if isinstance(value, dict) else {}
