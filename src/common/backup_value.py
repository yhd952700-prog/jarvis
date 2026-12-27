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
    "judged_count", "judged_backup_path", "judged_backup_sources",
    "judged_backup_manifest", "judged_passphrase",
    "judged_json_object", "judged_kdf_iterations",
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


def _clean_path_text(value: Any) -> Optional[str]:
    """真文本路径：容器/bytes/空/控制/代理字符一律 None，不 repr。"""
    if isinstance(value, Path):
        value = str(value)
    text = judged_required_text(value)
    if text is None or "\x00" in text:
        return None
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return text


def judged_backup_path(value: Any) -> Optional[Path]:
    """备份仓/目标/文件路径：只认 str/Path 真文本，其余 None。"""
    text = _clean_path_text(value)
    return Path(text) if text is not None else None


def judged_backup_sources(value: Any) -> Optional[list]:
    """restic 来源：裸串/Path 是一个来源（绝不逐字拆）；表须全为
    真路径且非空，去重保序。"""
    if isinstance(value, (str, Path)):
        items: Any = [value]
    elif isinstance(value, (list, tuple)):
        items = list(value)
    else:
        return None
    out: list = []
    for item in items:
        path = judged_backup_path(item)
        if path is None:
            return None
        if path not in out:
            out.append(path)
    return out or None


def judged_backup_manifest(value: Any) -> Optional[dict]:
    """恢复对账清单：非空 dict，键为相对路径（绝不绝对/穿越/盘符），
    值为真 sha256 十六进制（归一小写）。空清单对账必假过，拒绝。"""
    if not isinstance(value, dict) or not value:
        return None
    out: dict = {}
    for rel, digest in value.items():
        text = _clean_path_text(rel)
        if text is None:
            return None
        normalized = text.replace("\\", "/")
        parts = normalized.split("/")
        if (normalized.startswith("/") or ":" in parts[0]
                or any(part in ("", ".", "..") for part in parts)):
            return None
        hashed = judged_required_text(digest)
        if (hashed is None or len(hashed) != 64
                or any(c not in "0123456789abcdefABCDEF"
                       for c in hashed)):
            return None
        out[normalized] = hashed.lower()
    return out


def judged_passphrase(value: Any) -> Optional[str]:
    """口令只认真 str（容器绝不 repr 成口令）；沿既有 strip 口径。"""
    if not isinstance(value, str):
        return None
    text = value.strip()
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return text or None


def judged_json_object(value: Any, _depth: int = 0) -> Optional[dict]:
    """真 JSON 对象：dict 且键全 str、值递归为 JSON 值（有限数）。

    非 dict payload 恢复时读成 {} 是假成功；object()/NaN 经
    default=str 骑行成 repr 文本是静默损坏，一律拒绝。
    """
    if not isinstance(value, dict) or _depth > 100:
        return None
    for key, item in value.items():
        if not isinstance(key, str) or not _is_json_value(item, _depth + 1):
            return None
    return value


def _is_json_value(value: Any, depth: int) -> bool:
    if depth > 100:
        return False
    if value is None or isinstance(value, (bool, str)):
        if isinstance(value, str):
            try:
                value.encode("utf-8")
            except UnicodeEncodeError:
                return False
        return True
    if isinstance(value, int):
        return True
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, (list, tuple)):
        return all(_is_json_value(item, depth + 1) for item in value)
    if isinstance(value, dict):
        return judged_json_object(value, depth) is not None
    return False


def judged_kdf_iterations(value: Any) -> Optional[int]:
    """KDF 迭代只认真 int（bool/float/字符串不截断冒充），
    100k..1M 有界防篡改降强与 DoS。"""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 100_000 <= value <= 1_000_000 else None
