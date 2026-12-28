"""文件面形状判定唯一权威（file-check 20261227）。

filename/trash/restore/hash 已判定面未重做；本模块管文件 Space
残留面共用判定：space_id 只认真文本安全形（int/bool 不 str() 造
假 id）、角色只认词表（容器 role 绝不 repr 骑行、绝不读成可写
member）、裸串 subtree 是一个 principal（绝不逐字拆造假 owner）、
is_root/dry_run/include_public 只有真 True、存量行坏行跳过不毒化
整表、manifest 只认真文本路径 list、迁移/回滚身份穿越拒绝。
文本判定委托 catalog/sanitize，角色词表委托 company_space.roles。
"""
from __future__ import annotations

import json
import re
from typing import Any, Optional

from src.common.catalog_value import label_or_empty, principals_or_empty
from src.common.sanitize_value import judged_text, only_true

SPACE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")

_MAX_PRINCIPAL = 200
_MAX_MANIFEST = 10000


def judged_space_id(value: Any) -> Optional[str]:
    if not isinstance(value, str) or not SPACE_ID_RE.match(value):
        return None
    return value


def judged_principal(value: Any) -> Optional[str]:
    """账号/owner 单分量：真文本、无分隔符、非 ./..、有界。"""
    text = judged_text(value)
    if text is None:
        return None
    text = text.strip()
    if not text or len(text) > _MAX_PRINCIPAL or text in (".", ".."):
        return None
    if "/" in text or "\\" in text:
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        return None
    return text


def judged_role(value: Any) -> Optional[str]:
    """成员角色：缺失/空读历史默认 member；垃圾/未知词 fail-closed。

    容器 role 此前 str() repr 后 != viewer 被当可写 member，
    是真缺陷；现只认词表（parse_space_role 唯一词表）。"""
    # Exact str only (role-check-c): an evil subclass strip
    # hook read a viewer as writable member.
    if value is None or (type(value) is str and not value.strip()):
        return "member"
    from src.company_space.roles import parse_space_role

    return parse_space_role(value)


def judged_label(value: Any) -> str:
    return label_or_empty(value)


def judged_principals(value: Any) -> set:
    return principals_or_empty(value)


def judged_flag(value: Any) -> bool:
    return only_true(value)


def judged_row(value: Any) -> Optional[dict]:
    return value if isinstance(value, dict) else None


def judged_manifest(value: Any) -> list:
    """存量 manifest：JSON 文本或 list，只留真文本相对路径。

    非 list（裸串逐字拆/容器）读空，绝不把字符/键当文件名落盘。"""
    raw = value
    if isinstance(raw, str):
        try:
            raw = json.loads(raw or "[]")
        except ValueError:
            return []
    if not isinstance(raw, list):
        return []
    out = []
    for item in raw[:_MAX_MANIFEST]:
        text = judged_text(item)
        if text and text not in (".", "..") and len(text) <= 1024:
            out.append(text)
    return out


def judged_area(value: Any) -> Optional[str]:
    return value if value in ("private", "shared") else None
