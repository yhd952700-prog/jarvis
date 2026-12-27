"""备份形状判定唯一权威（backup-check-b 20261226）。

sidecar/归档头是不可信输入：``encrypted="false"`` 绝不真值读成
已加密（假加密比明文更危险），容器绝不 str() repr 骑行进
backup_id/checksum/description，裸串 sources/exclude_names 绝不
逐字拆（拆了 ``backups`` 就排除不掉备份目录、备份套备份）。
通用旗标/计数/文本判定委托 upgrade_value/sanitize_value，
尺寸委托 size_value，不另立副本。坏形状读 None 由调用方按
各自口径拒绝（直构 ValueError、sidecar 跳过、读面清洗）。
"""
from __future__ import annotations

import math
from enum import Enum
from pathlib import Path
from typing import Any, Optional

from src.common.sanitize_value import judged_text
from src.common.upgrade_value import judged_count, judged_flag, judged_required_text

__all__ = [
    "clean_backup_metadata", "judged_backup_id", "judged_bool",
    "judged_checksum", "judged_enum", "judged_exclude_names",
    "judged_flag", "judged_optional_id", "judged_optional_path_text", "judged_size",
    "judged_sources", "judged_text_or_empty", "judged_timestamp",
    "judged_count",
]

_TIMESTAMP_CAP = 4102444800.0  # 2100-01-01 UTC
_ENCRYPTION_FORMATS = frozenset({"age", "legacy-lhbak", "plain"})
_SENSITIVE_KEYS = frozenset({
    "token", "approval_id", "password", "passphrase", "secret",
    "api_key", "apikey", "access_token", "refresh_token",
    "private_key", "credential", "credentials", "authorization",
})


def judged_backup_id(value: Any) -> Optional[str]:
    text = judged_required_text(value)
    if text is None:
        return None
    text = text.strip()
    # backup_id 进 sidecar 文件名：路径分隔/穿越一律拒绝
    if not text or "/" in text or "\\" in text or text in (".", ".."):
        return None
    return text


def judged_optional_id(value: Any) -> Any:
    """None 原样；合法 id 原样；其余 False 哨兵。"""
    if value is None:
        return None
    judged = judged_backup_id(value)
    return judged if judged is not None else False


def judged_timestamp(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    out = float(value)
    if not math.isfinite(out) or out < 0 or out > _TIMESTAMP_CAP:
        return None
    return out


def judged_size(value: Any) -> Optional[int]:
    """字节/文件计数：非 bool 整数 0..2^63-1（大备份不封 1e9）。"""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 0 <= value <= 2**63 - 1 else None


def judged_checksum(value: Any) -> Optional[str]:
    """空串=未校验；无空白短文本原样（算法不限）；容器/长垃圾 None。"""
    if value is None or value == "":
        return ""
    text = judged_text(value)
    if text is None:
        return None
    text = text.strip()
    if not text or len(text) > 128 or any(c.isspace() for c in text):
        return None
    return text


def judged_bool(value: Any) -> Optional[bool]:
    return value if isinstance(value, bool) else None


def judged_text_or_empty(value: Any) -> str:
    text = judged_text(value)
    return text if text is not None else ""


def judged_optional_path_text(value: Any) -> Any:
    """None 原样；非空文本/Path 转文本；其余 False 哨兵。"""
    if value is None:
        return None
    if isinstance(value, Path):
        return str(value)
    text = judged_required_text(value)
    return text if text is not None else False


def judged_enum(value: Any, enum_cls: type) -> Optional[Enum]:
    if isinstance(value, enum_cls):
        return value
    raw = value.value if isinstance(value, Enum) else value
    text = judged_text(raw)
    if text is None:
        return None
    try:
        return enum_cls(text.strip())
    except ValueError:
        return None


def judged_sources(value: Any, enum_cls: type) -> Optional[list]:
    """裸串不是来源表；须 list/tuple 且全为合法枚举，去重保序。"""
    if not isinstance(value, (list, tuple)):
        return None
    out: list = []
    for item in value:
        judged = judged_enum(item, enum_cls)
        if judged is None:
            return None
        if judged not in out:
            out.append(judged)
    return out


def judged_exclude_names(value: Any) -> Optional[frozenset]:
    """单个名字按单名读（绝不逐字拆）；表须全为顶层名。"""
    if isinstance(value, str):
        items: Any = [value]
    elif isinstance(value, (list, tuple, set, frozenset)):
        items = list(value)
    else:
        return None
    out = set()
    for item in items:
        text = judged_required_text(item)
        if text is None:
            return None
        name = text.strip()
        if not name or "/" in name or "\\" in name or name in (".", ".."):
            return None
        out.add(name)
    return frozenset(out)


def _clean_value(value: Any, depth: int = 0) -> Any:
    if depth > 6:
        return None
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, str):
        return value
    if isinstance(value, (list, tuple)):
        return [_clean_value(v, depth + 1) for v in value]
    if isinstance(value, dict):
        return clean_backup_metadata(value, _depth=depth + 1)
    return None


def clean_backup_metadata(value: Any, _depth: int = 0) -> dict:
    """metadata 清洗：非 dict 读 {}；敏感键递归剥离；非 JSON 值丢弃；
    encryption_format 只认已知格式文本，其余丢弃不骑行。"""
    if not isinstance(value, dict):
        return {}
    out: dict = {}
    for key, item in value.items():
        if not isinstance(key, str) or key.strip().lower() in _SENSITIVE_KEYS:
            continue
        if key == "encryption_format":
            text = judged_text(item)
            if text is not None and text.strip() in _ENCRYPTION_FORMATS:
                out[key] = text.strip()
            continue
        cleaned = _clean_value(item, _depth)
        if cleaned is not None or item is None:
            out[key] = cleaned
    return out
