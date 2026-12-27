"""保管箱判定唯一权威（vault-check-b 20261226）。

SecretManager / VaultClient 配置 / vault_posture 同走本模块：
路径段穿越、形状垃圾、假值旗标（"false" 读真）、计数垃圾、
明文 http 非回环地址（token 明文外送）一律判定拒绝/读假。
"""
from __future__ import annotations

import copy
import re
from typing import Any
from urllib.parse import urlparse

__all__ = [
    "vault_segment", "vault_path", "vault_text", "vault_flag",
    "vault_count", "vault_max_age", "vault_addr", "vault_kv_version",
    "vault_dict",
]

_SEG = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.\-]*$")
_LOOPBACK = {"127.0.0.1", "localhost", "::1"}


def vault_segment(value: Any) -> str:
    """单路径段：干净文本才收，穿越/斜杠/容器读空。"""
    if not isinstance(value, str):
        return ""
    text = value.strip()
    if not text or len(text) > 128 or text in {".", ".."} \
            or not _SEG.match(text):
        return ""
    return text


def vault_path(value: Any) -> str:
    """相对保管箱路径：逐段判定，穿越段读空。"""
    if not isinstance(value, str):
        return ""
    text = value.strip().strip("/")
    if not text or len(text) > 512:
        return ""
    parts = text.split("/")
    if any(not vault_segment(p) for p in parts):
        return ""
    return "/".join(parts)


def vault_text(value: Any, *, cap: int = 4096) -> str:
    if not isinstance(value, str):
        return ""
    text = value.strip()
    return text if text and len(text) <= cap else ""


def vault_flag(value: Any) -> bool:
    """旗标只有真 True 才真（"false"/1 读假）。"""
    return value is True


def vault_count(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) \
            or value < 0 or value > 10 ** 9:
        return 0
    return value


def vault_max_age(value: Any) -> int:
    """轮换天数垃圾读 0（立即需轮换，fail-closed）。"""
    if isinstance(value, bool) or not isinstance(value, int) \
            or value < 0 or value > 36500:
        return 0
    return value


def vault_addr(value: Any) -> str:
    """Vault 地址：https，或回环 http；明文外送 token 拒绝。"""
    text = vault_text(value, cap=512)
    if not text:
        return ""
    parsed = urlparse(text)
    if parsed.username or parsed.password or not parsed.hostname:
        return ""
    if parsed.scheme == "https":
        return text
    if parsed.scheme == "http" and parsed.hostname in _LOOPBACK:
        return text
    return ""


def vault_kv_version(value: Any) -> int:
    if isinstance(value, bool):
        return 0
    if isinstance(value, int) and value in (1, 2):
        return value
    if isinstance(value, str) and value.strip() in ("1", "2"):
        return int(value.strip())
    return 0


def vault_dict(value: Any) -> dict:
    """dict 深拷贝判定；非 dict 读空 dict。"""
    if not isinstance(value, dict):
        return {}
    try:
        return copy.deepcopy(value)
    except Exception:
        return {}
