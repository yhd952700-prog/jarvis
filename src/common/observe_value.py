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
from src.common.policy_value import mapping_or_empty, CONCRETE_PATH_TYPE_NAMES
from src.common.policy_value import int_in_range_or_none

MAX_TEXT = 500


def path_text(value: Any) -> Optional[str]:
    if type(value) is str or (type(value).__module__ == "pathlib" and type(value).__name__ in CONCRETE_PATH_TYPE_NAMES):
        text = os.fspath(value)
        if type(text) is str and text and len(text) <= 4096 \
                and "\x00" not in text:
            return text
    return None


def tail_count(value: Any, default: int = 1) -> int:
    if type(value) is int:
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
    return int_in_range_or_none(value, 1, 65535)


def env_mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def env_text(env: Mapping[str, Any], key: str) -> str:
    if type(env) is not dict or type(key) is not str:
        return ""
    value = dict.get(env, key)
    return value if isinstance(value, str) else ""


def probe_rows(value: Any) -> list:
    if type(value) not in (list, tuple):
        return []
    try:
        rows = list(value)
    except TypeError:
        return []
    out = []
    for row in rows[:128]:
        if type(row) in (tuple, list) and len(row) == 3 and all(
                isinstance(x, str) and x.strip() and len(x) <= 200
                for x in row):
            out.append(tuple(x.strip() for x in row))
        else:
            out.append(None)
    return out


report_mapping = mapping_or_empty


def text_list(value: Any) -> list:
    if type(value) is not list:
        return []
    return [_label(x, "", MAX_TEXT) for x in value[:200]
            if type(x) is str and x]
