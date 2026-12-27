"""Meta 适配判定唯一权威（meta-check 20261226）。

Meta 发布适配器（meta_social_adapter）的凭据回退链、
vault 路径形状、厂商错误体存在判定与 token 回显脱敏
同走本模块；通用文本/id/token 形状仍委托 social_value
唯一权威，本模块只判 Meta 面残留：空白 extra id 绝不
挡 vault id、vault_path 容器绝不 repr 成路径、error
假值串绝不读厂商错误、响应体回显 token 绝不进日志
与报错。
"""
from __future__ import annotations

import re
from typing import Any

from src.common.social_value import soc_id_value, soc_token_value

__all__ = [
    "meta_error_present", "meta_first_id", "meta_first_token",
    "meta_redact", "meta_vault_path_value",
]

_VAULT_PATH_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.\-/]*$")


def meta_first_id(*values: Any) -> str:
    """id 回退链：空白/垃圾候选跳过，不挡后面的 vault id
    （此前 extra page_id 空白串真值挡住 vault，误报缺少）。"""
    for value in values:
        judged = soc_id_value(value)
        if judged:
            return judged
    return ""


def meta_first_token(*values: Any) -> str:
    """token 回退链：空白/垃圾候选跳过（委托 social_value）。"""
    for value in values:
        judged = soc_token_value(value)
        if judged:
            return judged
    return ""


def meta_vault_path_value(value: Any) -> str:
    """vault 路径只认干净相对路径文本；容器/空白/穿越段
    读空（此前 list 路径 str() repr 照进保管箱与报错）。"""
    if not isinstance(value, str):
        return ""
    text = value.strip()
    if not text or len(text) > 256 \
            or not _VAULT_PATH_RE.match(text) \
            or ".." in text.split("/"):
        return ""
    return text


def meta_error_present(body: Any) -> bool:
    """厂商错误体只认非空 dict error（此前 error="false"
    真值串在 HTTP 200 也读请求失败）。"""
    return isinstance(body, dict) \
        and isinstance(body.get("error"), dict) \
        and bool(body["error"])


def meta_redact(text: Any, token: str) -> str:
    """响应体/报错里回显的 token 脱敏后再进日志与异常。"""
    if not isinstance(text, str):
        return ""
    if token and token in text:
        return text.replace(token, "***REDACTED***")
    return text
