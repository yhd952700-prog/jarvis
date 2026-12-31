"""发布记录形状判定唯一权威（release-check 20261226，续批 b）。

upgrade/download/manifest 已覆盖升级模型、下载与清单文件；本模块
管发布记录（RECORD.json）适配层的 typed-fact 提取诚实性：验收
12 项/八件套只有真 ``True`` 算过（``"false"``/1/容器绝不假过），
``baseline_trusted`` 只有真 ``True`` 算可信，文本字段容器绝不
``str()`` repr 骑行成非空，changes 裸串绝不逐字拆、空白/容器
条目绝不计数。commit/sha256/验收计数判定仍归双引擎 TS 核心，
本模块只保证送进核心的事实不造假。通用判定委托 upgrade_value，
不另立副本。

续批 b（20261228）：影子清单键（``【key】``/大写）与 exact 键
双存第二数据集照过、标注/空格 token 文本照骑 changes 与文本
字段（验收第 10 项禁明文凭证）、evil dict/str/list 子类崩校验、
changes 无界、RECORD.json 重复键后值翻转验收、未知敏感键/
影子顶层键照骑——判定委托 mascot（标注/空格 token）、
retention shadow_word（影子拼写）、privacy（敏感键），不另立
副本；散文（token count 5 / bank account explained / password
manager notes）与干净未知键保留。
"""
from __future__ import annotations

import json
from typing import Any, Optional, Sequence

from src.common.upgrade_value import judged_flag, judged_required_text

__all__ = [
    "judged_baseline_trusted", "judged_changes", "judged_checklist",
    "judged_record_field_empty", "judged_record_json",
    "judged_record_keys_ok", "judged_record_text",
]

_MAX_TEXT = 8192
_MAX_CHANGES = 4096
_MAX_KEYS = 512


def _bad_text(text: str) -> bool:
    """标注/空格 token 第二身份（委托 mascot，散文保留）。"""
    from src.common.mascot_value import (
        _labelled_bad_text, _space_token_identity_refused)
    return _labelled_bad_text(text) \
        or _space_token_identity_refused(text)


def _clean_text(value: Any) -> Optional[str]:
    if type(value) is not str or len(value) > _MAX_TEXT:
        return None
    text = judged_required_text(value)
    if text is None or _bad_text(text):
        return None
    return text


def judged_baseline_trusted(value: Any) -> bool:
    """只有真 True 为可信基线；"false"/1/容器一律 False。"""
    return judged_flag(value)


def judged_record_text(value: Any) -> str:
    """文本原样；容器/数字/None/空白/标注读 ""（核心按空拒绝）。"""
    text = _clean_text(value)
    return text if text is not None else ""


def judged_record_field_empty(value: Any) -> bool:
    return _clean_text(value) is None


def judged_changes(value: Any) -> Optional[list[str]]:
    """changes 须为有界非空白字符串列表；坏形状读 None。"""
    if type(value) not in (list, tuple) or len(value) > _MAX_CHANGES:
        return None
    out: list[str] = []
    for entry in value:
        text = _clean_text(entry)
        if text is None:
            return None
        out.append(text)
    return out


def judged_checklist(value: Any, keys: Sequence[str]) -> list[bool]:
    """验收/八件套逐项真值：非 exact dict 全 False，值只有真 True；
    影子拼写键与 exact 键双存即该项冲突读 False，敏感键在场
    全 False（第二数据集绝不静默忽略）。"""
    if type(keys) not in (list, tuple):
        return []
    keys = [key if type(key) is str else None for key in keys]
    if type(value) is not dict or len(value) > _MAX_KEYS:
        return [False] * len(keys)
    from src.common.privacy_value import _is_plaintext_field
    from src.common.retention_value import shadow_word
    expected = {shadow_word(key): key for key in keys if key is not None}
    conflict: set[str] = set()
    for key in value:
        if type(key) is not str:
            return [False] * len(keys)
        if _is_plaintext_field(key):
            return [False] * len(keys)
        exact = expected.get(shadow_word(key))
        if exact is not None and key != exact:
            conflict.add(exact)
    return [key is not None and judged_flag(value.get(key))
            and key not in conflict for key in keys]


def judged_record_json(text: Any) -> Optional[dict]:
    """RECORD.json 解析：重复键（任一层）后值翻转拒绝，读 None。"""
    if type(text) is not str or len(text) > 1024 * 1024:
        return None

    from src.common.json_codec import (
        finite_parse_float, strict_object_pairs as _pairs)

    def _constant(_value):
        raise ValueError("non-finite constant")

    try:
        raw = json.loads(text, object_pairs_hook=_pairs,
                         parse_constant=_constant,
                         parse_float=finite_parse_float)
    except (ValueError, RecursionError):
        return None
    return raw if type(raw) is dict else None


def judged_record_keys_ok(raw: Any, allowed: Sequence[str]) -> bool:
    """顶层键：影子拼写双存、未知敏感键、未知标注值拒绝；
    干净未知键（author 等前向元数据）保留。"""
    if type(raw) is not dict or len(raw) > _MAX_KEYS:
        return False
    from src.common.privacy_value import _is_plaintext_field
    from src.common.retention_value import shadow_word
    allowed_shadow = {shadow_word(key) for key in allowed}
    for key, item in raw.items():
        if type(key) is not str:
            return False
        if key in allowed:
            continue
        if shadow_word(key) in allowed_shadow:
            return False
        if _is_plaintext_field(key):
            return False
        if type(item) is str and _bad_text(item):
            return False
    return True
