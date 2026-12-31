"""Meta 适配判定唯一权威（meta-check 20261226）。

Meta 发布适配器（meta_social_adapter）的凭据回退链、
vault 路径形状、厂商错误体存在判定与 token 回显脱敏
同走本模块；通用文本/id/token 形状仍委托 social_value
唯一权威，本模块只判 Meta 面残留：空白 extra id 绝不
挡 vault id、vault_path 容器绝不 repr 成路径、error
假值串绝不读厂商错误、响应体回显 token 绝不进日志
与报错。续批（meta-check-b）：决策门开关只认缺省/真
True、base_url 只认官方 Graph 主机或回环（token 绝不
发给任意主机）、transport 形状委托 http_value、状态码
只认真整数且 3xx 不读成功。
"""
from __future__ import annotations

from src.common.policy_value import HTTP_SCHEMES

import re
from typing import Any, Mapping
from urllib.parse import urlsplit

from src.common.http_value import http_transport_or_raise
from src.common.loopback import is_loopback_host
from src.common.social_value import soc_id_value, soc_token_value
from src.common.policy_value import int_in_range_or_default

__all__ = [
    "meta_base_url_ok", "meta_decision_enabled",
    "meta_error_present", "meta_first_id", "meta_first_token",
    "meta_redact", "meta_status_code", "meta_transport_ok",
    "meta_vault_path_value",
]

_GRAPH_HOST = "graph.facebook.com"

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
    return type(body) is dict \
        and type(body.get("error")) is dict \
        and bool(body["error"])


def meta_redact(text: Any, token: str) -> str:
    """响应体/报错里回显的 token 脱敏后再进日志与异常。"""
    if not isinstance(text, str):
        return ""
    if type(token) is str and token and token in text:
        return text.replace(token, "***REDACTED***")
    return text


def meta_decision_enabled(extra: Any) -> bool:
    """决策审批门只认缺省或真 True（meta-check-b）。

    此前 ``not extra.get(..., True)`` 真值判定：
    ``"false"``/``1`` 照开决策门，与显式 False 的
    全拒口径相反——写面反而可被批准。垃圾一律落
    全拒门，fail-closed。
    """
    if not isinstance(extra, Mapping):
        return True
    if "use_decision_approval" not in extra:
        return True
    return extra.get("use_decision_approval") is True


def meta_base_url_ok(value: Any) -> bool:
    """base_url 只认官方 Graph 主机或回环（meta-check-b）。

    token 走 access_token 参数发送；此前任意 https
    主机照收，配置被改/写错即把 Meta 令牌发给任意
    主机。官方只认 https://graph.facebook.com（尾点
    同主机），本地 stub 只认回环主机（委托 loopback
    唯一权威）；子域/后缀仿冒/http 官方一律拒绝。
    """
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        parts = urlsplit(value.strip())
        host = parts.hostname
        port = parts.port
    except ValueError:
        return False
    if not host or parts.username or parts.password:
        return False
    host = host.rstrip(".").lower()
    if host == _GRAPH_HOST:
        return parts.scheme == "https" and port in (None, 443)
    return parts.scheme in HTTP_SCHEMES \
        and is_loopback_host(host)


def meta_transport_ok(value: Any) -> bool:
    """transport 形状委托 http_value 唯一权威；垃圾读
    False（此前审批消费后才 TypeError 迟崩）。"""
    try:
        http_transport_or_raise(value)
    except Exception:
        return False
    return True


def meta_status_code(value: Any) -> int:
    """响应状态码只认真整数；垃圾读 0（不读成功）。"""
    return int_in_range_or_default(value, 100, 599, 0)
