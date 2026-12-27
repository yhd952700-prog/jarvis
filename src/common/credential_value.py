"""凭据判定唯一权威（credential-check 20261226）。

网关凭据库（hash/verify/describe/set/get/remove/export/import）与
连接中心内存保险库同走本模块：容器 repr 成主体、iterations=True
读成 1 次弱哈希、巨值 iterations 登录挂死、导入明文 password/token
骑行落盘、裸串 principals 逐字拆，一律判定拒绝/读空。
敏感键剥离委托 memory_value.clean_context，不另造一套。
"""
from __future__ import annotations

from typing import Any, Optional
import ipaddress as _ipaddress
import json as _json
import math as _math
from urllib.parse import urlsplit as _urlsplit

from src.common.memory_value import clean_context

__all__ = [
    "MAX_ITERATIONS", "principal_or_empty", "secret_or_empty",
    "iterations_or_none", "salt_or_none", "vault_name_or_empty",
    "clean_credential_record",
]

#: PBKDF2 上限：默认 600k，封顶防篡改/导入记录让登录挂死。
MAX_ITERATIONS = 5_000_000
_MAX_PRINCIPAL = 256
_MAX_SECRET = 8192
_MAX_VAULT_NAME = 512


def _single_line(value: Any, cap: int) -> str:
    if type(value) is not str:
        return ""
    text = value.strip()
    if not text or len(text) > cap:
        return ""
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        return ""
    return text


def principal_or_empty(value: Any) -> str:
    """主体 id：单行有界文本（strip 后），容器/换行/超长读空。"""
    return _single_line(value, _MAX_PRINCIPAL)


def vault_name_or_empty(value: Any) -> str:
    """保险库条目名：单行有界文本，容器/换行/超长读空。"""
    return _single_line(value, _MAX_VAULT_NAME)


def secret_or_empty(value: Any) -> str:
    """口令明文：只认非空有界字符串（不 strip，空格也是口令）。"""
    if type(value) is not str or not value or len(value) > _MAX_SECRET:
        return ""
    return value


def iterations_or_none(value: Any) -> Optional[int]:
    """PBKDF2 轮数：只认真整数 1..MAX（bool/字符串/浮点/巨值读 None）。"""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= MAX_ITERATIONS else None


def salt_or_none(value: Any) -> Optional[bytes]:
    """显式盐：只认 8..64 字节 bytes（空/短盐/字符串读 None）。"""
    if isinstance(value, (bytes, bytearray)) and 8 <= len(value) <= 64:
        return bytes(value)
    return None


def clean_credential_record(record: Any) -> Optional[dict]:
    """导入记录清洗：只认 dict，敏感键（password/token 等）递归剥离，
    非 JSON 形状丢弃；algo/ownership 等恢复字段原样保留（迁移不锁死）。"""
    if type(record) is not dict:
        return None
    try:
        return clean_context(record)
    except ValueError:
        return None


# --- credential-check 20261227: desktop auto-login residual shapes ---

__all__ += [
    "session_text_or_empty", "session_flag", "permissions_or_empty",
    "plain_body_or_empty", "json_object_no_dup_or_none",
    "auto_login_payload_or_none", "loopback_base_or_empty",
    "login_timeout_or_none", "data_dir_or_none",
]

_MAX_TOKEN = 8192
_MAX_PERMISSIONS = 256


def session_text_or_empty(value: Any, cap: int = _MAX_PRINCIPAL) -> str:
    """Session 文本字段：只认 exact str 单行有界，容器 repr 不骑行。"""
    return _single_line(value, cap)


def session_flag(value: Any) -> bool:
    """Session 布尔：只认真 True / 真整数 1，``"false"`` 不读真。"""
    return value is True or (type(value) is int and value == 1)


def permissions_or_empty(value: Any) -> list:
    """权限表：只认 exact list，条目单行判定去重封顶。"""
    if type(value) is not list:
        return []
    out: list = []
    seen: set = set()
    for item in value[:_MAX_PERMISSIONS * 4]:
        if type(item) is int and 0 <= item <= 10**18:
            item = str(item)
        text = _single_line(item, _MAX_PRINCIPAL)
        if text and text not in seen:
            seen.add(text)
            out.append(text)
            if len(out) >= _MAX_PERMISSIONS:
                break
    return out


def plain_body_or_empty(value: Any) -> dict:
    """响应体：只认 exact dict，evil 子类钩子不跑。"""
    return value if type(value) is dict else {}


def json_object_no_dup_or_none(text: Any) -> Optional[dict]:
    """JSON 对象：重复键整份拒绝（后者胜可翻同意/令牌），非对象读 None。"""
    if type(text) is not str:
        return None

    def _no_dup(pairs):
        obj = {}
        for key, val in pairs:
            if key in obj:
                raise ValueError("duplicate key")
            obj[key] = val
        return obj

    try:
        parsed = _json.loads(text, object_pairs_hook=_no_dup)
    except (ValueError, RecursionError):
        return None
    return parsed if type(parsed) is dict else None


def auto_login_payload_or_none(payload: Any, version: int) -> Optional[dict]:
    """解密凭据载荷：版本只认真整数，主体/口令/SID 全判定，
    只回已知字段（extra 敏感字段不骑行）。"""
    if type(payload) is not dict:
        return None
    if type(payload.get("version")) is not int or payload["version"] != version:
        return None
    principal = principal_or_empty(payload.get("principal"))
    secret = secret_or_empty(payload.get("secret"))
    if not principal or not secret:
        return None
    sid_raw = payload.get("sid", "")
    sid = "" if sid_raw == "" else _single_line(sid_raw, _MAX_PRINCIPAL)
    if sid_raw not in ("", None) and not sid:
        return None
    return {
        "version": version,
        "sid": sid,
        "principal": principal,
        "secret": secret,
        "client": _single_line(payload.get("client"), 64) or "desktop",
        "saved_at": _single_line(payload.get("saved_at"), 64),
    }


def loopback_base_or_empty(value: Any) -> str:
    """回环 base URL：只认 http(s) 回环主机、无 userinfo/query/fragment、
    路径为空或 ``/``、端口合法；垃圾读空（口令不出本机）。"""
    if type(value) is not str or not value or len(value) > 2048:
        return ""
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        return ""
    try:
        parts = _urlsplit(value)
        host = (parts.hostname or "").lower()
        _ = parts.port
    except ValueError:
        return ""
    if parts.scheme not in ("http", "https"):
        return ""
    if parts.username or parts.password or parts.query or parts.fragment:
        return ""
    if parts.path not in ("", "/"):
        return ""
    if host == "localhost":
        return value.rstrip("/")
    try:
        if _ipaddress.ip_address(host).is_loopback:
            return value.rstrip("/")
    except ValueError:
        return ""
    return ""


def login_timeout_or_none(value: Any) -> Optional[float]:
    """登录超时：只认有限真数 0< t <=30，inf/NaN/字符串读 None。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not _math.isfinite(number) or not 0 < number <= 30:
        return None
    return number


def data_dir_or_none(value: Any) -> Optional[str]:
    """数据目录：只认非空有界 str / PathLike（__fspath__ 回 str），
    容器读 None 且不回吐。"""
    import os as _os

    if type(value) is str:
        text = value
    else:
        try:
            text = _os.fspath(value)
        except (TypeError, ValueError):
            return None
        if type(text) is not str:
            return None
    if not text or len(text) > 4096 or "\x00" in text:
        return None
    return text
