"""观测残留面形状唯一权威（observe-check 20261227）。

boot_report / production / death_report 的垃圾形状判定单出口：
路径/文本只认有界单行文本或 PathLike，容器 repr 绝不骑行；
端口只认真 int [1,65535]；env 只认 Mapping 且值只认文本；
探针行只认三元文本。判定委托既有 metrics_value 标签口径。
"""
from __future__ import annotations

import os
from typing import Any, Mapping, Optional

from .metrics_value import label as _label

MAX_TEXT = 500


def path_text(value: Any) -> Optional[str]:
    if isinstance(value, (str, os.PathLike)):
        text = os.fspath(value)
        if isinstance(text, str) and text and len(text) <= 4096 \
                and "\x00" not in text:
            return text
    return None


def tail_count(value: Any, default: int = 1) -> int:
    if isinstance(value, int) and not isinstance(value, bool):
        return min(max(value, 1), 16)
    return default


def key_text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def bounded_text(value: Any, default: str = "unknown") -> str:
    # ci38: boot/death-report text is prose, not an identity
    # label -- "RuntimeError: file is not a database" and the
    # master-key ACL advisory folded to "-" under the metrics
    # label judgement (colon-space / namespace shadow).  Keep
    # container/secret/invisible refusal, allow prose shape.
    from .catalog_value import label_or_none
    if type(value) is str and len(value) <= MAX_TEXT + 64:
        judged = label_or_none(
            value, MAX_TEXT, allow_reserved=True)
        if judged is not None:
            return judged
    return _label(value, default, MAX_TEXT)


def host_text(value: Any) -> Optional[str]:
    if isinstance(value, str):
        text = value.strip()
        if text and len(text) <= 255 and not any(
                c.isspace() for c in text):
            return text
    return None


def port_or_none(value: Any) -> Optional[int]:
    if isinstance(value, int) and not isinstance(value, bool) \
            and 1 <= value <= 65535:
        return value
    return None


def env_mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def env_text(env: Mapping[str, Any], key: str) -> str:
    value = env.get(key)
    return value if isinstance(value, str) else ""


def probe_rows(value: Any) -> list:
    if isinstance(value, (str, bytes)) or value is None:
        return []
    try:
        rows = list(value)
    except TypeError:
        return []
    out = []
    for row in rows[:128]:
        if isinstance(row, (tuple, list)) and len(row) == 3 and all(
                isinstance(x, str) and x.strip() and len(x) <= 200
                for x in row):
            out.append(tuple(x.strip() for x in row))
        else:
            out.append(None)
    return out


def report_mapping(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def text_list(value: Any) -> list:
    if not isinstance(value, list):
        return []
    return [_label(x, "", MAX_TEXT) for x in value[:200]
            if isinstance(x, str) and x]
