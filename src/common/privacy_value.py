"""隐私形状判定唯一权威（privacy-check 20261226）。

差分隐私预算/小格抑制、密钥轮换元数据、防篡改审计链、摘要/HMAC
验签的形状判定只此一处：NaN/inf/bool epsilon 绝不让预算无限花，
``min_cell<=0`` 绝不绕过小格抑制，NaN/inf 轮换元数据绝不读成
未到期（fail-open），容器 space/key id 绝不 repr 骑行进计划/链，
审计记录只认严格 JSON（NaN/集合/非文本键拒绝），非 ASCII 摘要
绝不崩 compare_digest。通用单行文本/有限数判定委托
capability_value，不另立副本。坏形状读 None/False 由调用方按
各自口径拒绝（写面 ValueError、读面 fail-closed）。
"""
from __future__ import annotations

import json
import re
from typing import Any, Optional

from src.common.capability_value import finite_epoch_or_none, single_line_or_none

__all__ = [
    "PLAINTEXT_KEY_FIELDS", "has_plaintext_key_field", "judged_count",
    "judged_epoch", "judged_epsilon", "judged_hex64", "judged_hmac_key",
    "judged_key_id", "judged_min_cell", "judged_record", "judged_seed",
    "judged_space_id", "judged_spent", "judged_spent_map",
    "judged_ttl_days",
]

_MAX_EPSILON = 1e6
_MAX_COUNT = 10**12
_MAX_TTL_DAYS = 36500.0
_MAX_RECORD_CHARS = 1_000_000
_HEX64 = re.compile(r"[0-9a-fA-F]{64}\Z")

#: 轮换元数据里出现即拒绝的明文字段（小写比对，含常见别名）。
PLAINTEXT_KEY_FIELDS = frozenset({
    "value", "secret", "plaintext", "api_key", "apikey", "password",
    "token", "access_token", "refresh_token", "private_key",
    "credential", "credentials",
})


def judged_space_id(value: Any) -> Optional[str]:
    return single_line_or_none(value, 200)


def judged_key_id(value: Any) -> Optional[str]:
    return single_line_or_none(value, 200)


def judged_epsilon(value: Any) -> Optional[float]:
    number = finite_epoch_or_none(value)
    if number is None or number <= 0 or number > _MAX_EPSILON:
        return None
    return number


def judged_spent(value: Any) -> Optional[float]:
    number = finite_epoch_or_none(value)
    if number is None or number < 0 or number > _MAX_EPSILON:
        return None
    return number


def judged_count(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 0 <= value <= _MAX_COUNT else None


def judged_min_cell(value: Any) -> Optional[int]:
    """小格抑制阈值须真 int>=1；0/负数/垃圾是绕过抑制，拒绝。"""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= _MAX_COUNT else None


def judged_seed(value: Any) -> tuple:
    """(ok, seed)：None 合法（真随机）；垃圾种子 ok=False。"""
    if value is None:
        return True, None
    if isinstance(value, bool) or not isinstance(value, int) \
            or abs(value) >= 2**63:
        return False, None
    return True, value


def judged_epoch(value: Any) -> Optional[float]:
    number = finite_epoch_or_none(value)
    if number is None or number < 0:
        return None
    return number


def judged_ttl_days(value: Any) -> Optional[float]:
    number = finite_epoch_or_none(value)
    if number is None or number <= 0 or number > _MAX_TTL_DAYS:
        return None
    return number


def judged_hex64(value: Any) -> Optional[str]:
    """64 位十六进制摘要/签名（小写归一）；非 ASCII/垃圾读 None。"""
    if not isinstance(value, str) or not _HEX64.match(value):
        return None
    return value.lower()


def has_plaintext_key_field(row: Any, _depth: int = 0) -> bool:
    """明文字段判定含嵌套 dict/list（有界深度），藏一层也拒。"""
    if _depth > 8:
        return True
    if isinstance(row, dict):
        return any(
            (isinstance(k, str) and k.lower() in PLAINTEXT_KEY_FIELDS)
            or (k not in ("key_id", "space_id")
                and has_plaintext_key_field(v, _depth + 1))
            for k, v in row.items())
    if isinstance(row, (list, tuple)):
        return any(has_plaintext_key_field(v, _depth + 1) for v in row)
    return False


def judged_spent_map(value: Any, total: float) -> Optional[dict]:
    """已花账本判定：须真 dict，垃圾行读全额已花，异形读 None。

    篡改实例/存量快照共用：非 dict、条目无界、evil 子类一律
    None 由调用方 fail-closed，绝不把预算退回去。
    """
    if type(value) is not dict or len(value) > 10000:
        return None
    spent: dict = {}
    for raw_space, raw_amount in value.items():
        space = judged_space_id(raw_space)
        if space is None:
            continue
        amount = judged_spent(raw_amount)
        spent[space] = total if amount is None else min(amount, total)
    return spent


def judged_hmac_key(value: Any) -> Optional[bytes]:
    """HMAC 密钥须真 bytes 且至少 16 字节，弱密钥拒绝。"""
    if type(value) not in (bytes, bytearray) or len(value) < 16:
        return None
    return bytes(value)


def judged_record(value: Any) -> Optional[dict]:
    """审计记录须 dict + 合法 space_id + 严格 JSON 有界可序列化。

    NaN/inf、集合、非文本键、代理字符一律拒绝——哈希链的规范
    形式必须是真 JSON，篡改校验才有意义。
    """
    if not isinstance(value, dict):
        return None
    space = judged_space_id(value.get("space_id"))
    if space is None:
        return None
    if any(not isinstance(k, str) for k in value):
        return None
    if has_plaintext_key_field(value):
        return None
    try:
        canonical = json.dumps(value, sort_keys=True, ensure_ascii=False,
                               separators=(",", ":"), allow_nan=False)
        canonical.encode("utf-8")
    except (TypeError, ValueError, UnicodeEncodeError, RecursionError):
        return None
    if len(canonical) > _MAX_RECORD_CHARS:
        return None
    record = dict(value)
    record["space_id"] = space
    return record
