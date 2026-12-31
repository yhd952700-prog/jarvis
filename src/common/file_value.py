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
from src.common.sanitize_value import only_true
from src.common.policy_value import WINDOWS_RESERVED_STEMS_LOWER
from src.common.policy_value import PRIVATE_SHARED_AREAS

SPACE_ID_RE = re.compile(r"^[a-z0-9](?:[a-z0-9_-]{0,62}[a-z0-9])?$")

_MAX_PRINCIPAL = 200
_MAX_MANIFEST = 10000
_MAX_MANIFEST_TEXT = 1024 * 1024
# Layout segment / Windows device names are never a space identity:
# ``spaces/shared/...`` and ``spaces/con/...`` alias other areas.
_RESERVED_SPACE_IDS = WINDOWS_RESERVED_STEMS_LOWER | frozenset(
    {"shared", "accounts", "spaces", "private"})
_ENCODED = re.compile(r"%[0-9a-fA-F]{2}")


def judged_space_id(value: Any) -> Optional[str]:
    # Exact str only: an evil subclass rode as the id itself
    # (file-check-c).  Case folds to one identity -- ``SP-1`` and
    # ``sp-1`` are one directory on Windows, never two spaces.
    if type(value) is not str:
        return None
    folded = value.lower()
    if folded in _RESERVED_SPACE_IDS \
            or not SPACE_ID_RE.match(folded):
        return None
    return folded


def judged_principal(value: Any) -> Optional[str]:
    """账号/owner 单分量：principal 权威 + 路径组件权威。

    ADS（``alice:ads``）、百分号编码、Windows 保留名、尾点、
    命名空间（``agent:alice``）、PUA/行首标记、secret 与拆分
    secret 此前照骑为第二个 owner 身份（file-check-c）；判定
    委托 principal_names 与 path_value，不另立副本。café/中文/
    邮箱保留。"""
    if type(value) is not str or len(value) > _MAX_PRINCIPAL:
        return None
    from src.common.path_value import component_or_none
    from src.common.principal_names import principal_or_none

    canonical = principal_or_none(value)
    if canonical is None or _ENCODED.search(canonical):
        return None
    if component_or_none(canonical) != canonical:
        return None
    return canonical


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
    # Exact dict copy: an evil subclass get() hook crashed /
    # fabricated row fields (file-check-c).
    return dict(value) if type(value) is dict else None


def judged_manifest(value: Any) -> list:
    """存量 manifest：JSON 文本或 list，只留真文本相对路径。

    非 list（裸串逐字拆/容器）读空，绝不把字符/键当文件名落盘。"""
    raw = value
    if type(raw) is str:
        if len(raw) > _MAX_MANIFEST_TEXT:
            return []
        try:
            raw = json.loads(raw or "[]")
        except (ValueError, RecursionError):
            return []
    if type(raw) is not list:
        return []
    out = []
    seen = set()
    for item in raw[:_MAX_MANIFEST]:
        text = judged_relpath(item)
        if text is not None and text not in seen:
            seen.add(text)
            out.append(text)
    return out


def judged_relpath(value: Any) -> Optional[str]:
    """相对文件路径：逐组件判定，穿越/绝对/ADS/编码/保留/secret 拒。

    manifest 与 parse inner 共用（file-check-c：``../etc``、
    ``%2e%2e/x``、``CON``、secret 名此前照骑）。组件判定委托
    path_value；百分号编码段是第二拼写，一律拒。"""
    if type(value) is not str or not value or len(value) > 1024:
        return None
    if "\\" in value or value.startswith("/") \
            or _ENCODED.search(value):
        return None
    from src.common.path_value import component_or_none

    parts = value.split("/")
    judged = [component_or_none(part) for part in parts]
    if any(part is None for part in judged):
        return None
    return "/".join(judged)


def judged_area(value: Any) -> Optional[str]:
    # Exact str: an evil __eq__ subclass read as any area.
    if type(value) is str and value in PRIVATE_SHARED_AREAS:
        return value
    return None
