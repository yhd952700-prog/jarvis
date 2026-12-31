"""登录判定唯一权威（login-check 20261227）。

桌面登录桥残留面：JS 桥 remember_login、auth 事件、托盘令牌、
免密 bootstrap 会话、localStorage 会话注入。此前容器
principal/secret/token 经 ``str()`` repr（含 secret）进事件队列
与托盘令牌、evil str 子类钩子崩桥、超长字段静默截断（截断的
口令会被当真保存）、非 dict 载荷/会话崩、注入 JS 把 extra
密钥字段带进 localStorage 并产出 NaN。判定委托 credential_value
（主体/口令/会话文本/权限/旗标）与 expiry_value（有限 epoch），
不另立副本。
"""
from __future__ import annotations

from typing import Any, Optional

from src.common.credential_value import (
    permissions_or_empty,
    plain_body_or_empty,
    principal_or_empty,
    secret_or_empty,
    session_flag,
    session_text_or_empty,
)
from src.common.expiry_value import epoch_or_none

__all__ = [
    "login_event_or_empty", "login_token_or_empty",
    "login_expires_or_zero", "clean_login_session",
]

#: 令牌上限与 session_from_login 同口径（8192）。
_MAX_TOKEN = 8192


def login_token_or_empty(value: Any) -> str:
    """令牌：只认 exact str 单行有界，容器 repr 不骑行、不截断。"""
    return session_text_or_empty(value, _MAX_TOKEN)


def login_expires_or_zero(value: Any) -> float:
    """过期 epoch：只认有限可渲染数，inf/NaN/字符串/容器读 0。"""
    number = epoch_or_none(value)
    return float(number) if number is not None and number > 0 else 0.0


def login_event_or_empty(principal: Any, secret: Any,
                         token: Any) -> dict:
    """登录事件载荷：三字段全判定，任一垃圾整单读空字段。

    主体/口令是保存凭据的前提：主体垃圾或口令垃圾时令牌也不
    单独采纳，避免半截登录态；纯令牌回传（无主体口令）保留。
    """
    judged_principal = principal_or_empty(principal)
    judged_secret = secret_or_empty(secret)
    judged_token = login_token_or_empty(token)
    principal_present = principal is not None and not (
        type(principal) is str and principal == "")
    secret_present = secret is not None and not (
        type(secret) is str and secret == "")
    if (principal_present and not judged_principal) or (
            secret_present and not judged_secret):
        return {"action": "login", "principal": "", "secret": "",
                "token": ""}
    if judged_principal and not judged_secret and secret_present:
        return {"action": "login", "principal": "", "secret": "",
                "token": ""}
    return {"action": "login", "principal": judged_principal,
            "secret": judged_secret, "token": judged_token}


def clean_login_session(session: Any) -> Optional[dict]:
    """会话清洗：只认 exact dict，只回 Session 已知字段。

    字段形状与 session_from_login 一致；extra 密钥字段
    （password/api_key 等）绝不进 localStorage/托盘。令牌与
    主体都空读 None（无会话）。
    """
    body = plain_body_or_empty(session)
    if not body:
        return None
    token = login_token_or_empty(body.get("token"))
    principal = principal_or_empty(body.get("principal"))
    if not token and not principal:
        return None
    return {
        "token": token,
        "principal": principal,
        "displayName": session_text_or_empty(
            body.get("displayName")) or principal,
        "scope": session_text_or_empty(body.get("scope")),
        "permissions": permissions_or_empty(body.get("permissions")),
        "expiresAt": login_expires_or_zero(body.get("expiresAt")),
        "client": session_text_or_empty(body.get("client"), 64)
        or "desktop",
        "isRoot": session_flag(body.get("isRoot")),
        "canRotateRecovery": session_flag(body.get("canRotateRecovery")),
    }
