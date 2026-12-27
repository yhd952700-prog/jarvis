"""链形状判定唯一权威（chain-check 20261226）。

哈希链与委派链的声明字段来自盘上/调用方可改坏的输入：
算法名/版本标签容器绝不让判定崩（unhashable）、数据非
bytes 绝不进哈希、期望摘要容器绝不骑行、记录字典含
NaN/Infinity 绝不建出非法 JSON 的链、链本体裸串绝不逐字
拆、委派链裸串是一个 id 不是逐字链、容器 id 绝不 str()
repr 落盘、暂停旗标 ``"false"`` 绝不真值读成已暂停。
通用文本/旗标判定委托 upgrade_value，不另立副本。
"""
from __future__ import annotations

import json
import math
import re
from typing import Any, Optional, Tuple

from src.common.upgrade_value import judged_flag, judged_required_text

__all__ = [
    "judged_alg", "judged_bytes", "judged_chain_ids", "judged_digest",
    "judged_id", "judged_paused", "judged_record_dict", "judged_text",
    "judged_version", "record_canonical", "canonical_dict_text",
]

_DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")


def judged_alg(value: Any, known: Any) -> Optional[str]:
    text = judged_required_text(value)
    if text is None:
        return None
    text = text.strip()
    return text if text in known else None


def judged_version(value: Any, known: Any) -> Optional[str]:
    return judged_alg(value, known)


def judged_bytes(value: Any) -> Optional[bytes]:
    if isinstance(value, (bytes, bytearray, memoryview)):
        return bytes(value)
    return None


def judged_digest(value: Any) -> Optional[str]:
    text = judged_required_text(value)
    if text is None:
        return None
    return text if _DIGEST_RE.match(text) else None


def _finite_json(value: Any, depth: int = 0) -> bool:
    if depth > 32:
        return False
    if value is None or isinstance(value, (str, bool, int)):
        return True
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, (list, tuple)):
        return all(_finite_json(v, depth + 1) for v in value)
    if isinstance(value, dict):
        return all(isinstance(k, str) and _finite_json(v, depth + 1)
                   for k, v in value.items())
    return False


def judged_record_dict(value: Any) -> Optional[dict]:
    if not isinstance(value, dict) or not _finite_json(value):
        return None
    return value


def record_canonical(record_dict: dict, prev_hash: str) -> Optional[bytes]:
    judged = judged_record_dict(record_dict)
    if judged is None or judged_digest(prev_hash) is None \
            and prev_hash != "genesis":
        return None
    payload = dict(judged)
    payload["prev_hash"] = prev_hash
    try:
        return json.dumps(payload, sort_keys=True,
                          separators=(",", ":"),
                          allow_nan=False).encode("utf-8")
    except (TypeError, ValueError):
        return None


def judged_id(value: Any) -> str:
    text = judged_required_text(value)
    return text.strip()[:200] if text else ""


def judged_text(value: Any, cap: int = 500) -> str:
    text = judged_required_text(value)
    return text[:cap] if text else ""


def judged_chain_ids(value: Any) -> Tuple[str, ...]:
    """裸串是一个 id；序列逐项判定，容器/空白项丢弃。"""
    if value is None:
        return ()
    if isinstance(value, str):
        one = judged_id(value)
        return (one,) if one else ()
    if isinstance(value, (list, tuple)):
        return tuple(i for i in (judged_id(v) for v in value) if i)
    return ()


def judged_paused(value: Any) -> bool:
    return judged_flag(value)


def canonical_dict_text(value: Any) -> Optional[str]:
    """审计链 canonical JSON：只认有限 JSON dict（字符串键）。

    NaN/Infinity 会写出非法 JSON、int 键会被 json 强制成字符串
    与真字符串键碰撞、非 dict 不是链记录——全读 None 由调用方
    fail-closed。合法输入字节与旧 dumps 口径逐字一致。
    """
    judged = judged_record_dict(value)
    if judged is None:
        return None
    try:
        return json.dumps(judged, sort_keys=True,
                          separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        return None
