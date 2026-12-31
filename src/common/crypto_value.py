"""加密输入判定唯一权威（crypto-check 20261227）。

age 身份/收件人、明文/密文、种子、恢复口令与恢复钥匙头部
形状只此一处判定：垃圾中性 ValueError、不回吐原文；KDF 迭代
判定委托 backup_value 既有口径，不另立第二套。
"""
from __future__ import annotations

from typing import Any, Optional

from src.common.backup_value import judged_kdf_iterations
from src.common.policy_value import int_in_range_or_default

__all__ = [
    "judged_age_text", "judged_crypto_bytes", "judged_seed",
    "judged_passphrase_text", "judged_derive_iterations",
    "judged_recovery_payload", "judged_kdf_iterations",
]

_RECOVERY_FIELDS = frozenset({"format", "kdf", "iterations", "salt", "blob"})


def judged_age_text(value: Any) -> Optional[str]:
    """age 身份/收件人只认无控制符文本（strip 后非空有界）。"""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > 512:
        return None
    if any(ord(c) < 32 or ord(c) == 127 for c in text):
        return None
    return text


def judged_crypto_bytes(value: Any) -> Optional[bytes]:
    """明文/密文只认 bytes-like；str/容器不强转。"""
    if isinstance(value, (bytes, bytearray, memoryview)):
        return bytes(value)
    return None


def judged_seed(value: Any) -> Optional[bytes]:
    data = judged_crypto_bytes(value)
    return data if data is not None and len(data) == 32 else None


def judged_passphrase_text(value: Any, *, min_len: int = 1) -> Optional[str]:
    """口令只认文本；容器/bytes 不按 len 冒充。"""
    if type(min_len) is not int or not isinstance(value, str) \
            or len(value) < min_len:
        return None
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return value


def judged_derive_iterations(value: Any) -> Optional[int]:
    """派生入口迭代只认真 int 有界（防 bool 冒充与 DoS）。"""
    return int_in_range_or_default(value, 1, 2_000_000, None)


def judged_recovery_payload(payload: Any) -> Optional[dict]:
    """恢复钥匙头部白名单：字段恰五、kdf 写死、迭代走既有判定。"""
    if not isinstance(payload, dict) or set(payload) != _RECOVERY_FIELDS:
        return None
    if payload.get("kdf") != "pbkdf2-hmac-sha256":
        return None
    if judged_kdf_iterations(payload.get("iterations")) is None:
        return None
    if not isinstance(payload.get("salt"), str) or not isinstance(payload.get("blob"), str):
        return None
    return payload
