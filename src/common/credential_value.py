"""凭据判定唯一权威（credential-check 20261226）。

网关凭据库（hash/verify/describe/set/get/remove/export/import）与
连接中心内存保险库同走本模块：容器 repr 成主体、iterations=True
读成 1 次弱哈希、巨值 iterations 登录挂死、导入明文 password/token
骑行落盘、裸串 principals 逐字拆，一律判定拒绝/读空。
敏感键剥离委托 memory_value.clean_context，不另造一套。
"""
from __future__ import annotations

from typing import Any, Optional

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
    if not isinstance(value, str):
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
    if not isinstance(value, str) or not value or len(value) > _MAX_SECRET:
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
    if not isinstance(record, dict):
        return None
    try:
        return clean_context(record)
    except ValueError:
        return None
