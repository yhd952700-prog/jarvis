"""Space 成员角色词表——唯一真相（治理 B-04，2026-12-19）。

权威源是 ``space_memberships.role`` 列；本模块是代码侧唯一定义处。
此前同一组角色元组散在 store / member_policy / spaces adapter /
gateway / integrations 各自手写（member_policy 注释自认「独立定义
避免循环依赖，测试锁定一致」），改一处漏一处即口径漂移。本模块
只依赖影子折叠唯一权威 ``common.principal_names``（其本身零
src 依赖），任何层都可直接引用，不存在循环依赖理由；负断言
测试扫描全树，禁止在别处再手写由 Space 角色组成的元组/集合
字面量。

口径不变（与收敛前逐值相同）：
- ``SPACE_ROLES``：全部合法成员角色，顺序即权限高→低。
- ``SPACE_ADMIN_ROLES``：可管理成员（增删改）的 actor 角色。
- ``SPACE_WRITE_ROLES``：可写（viewer 只读）的角色。
- ``LEGACY_SPACE_ASSIGNABLE_ROLES``：旧协作空间兼容面
  （/v1/spaces）可授予的角色——不含 owner/viewer，顺序保持
  历史写法 (member, admin)，错误文案与之对应。

注意：store 建表 SQL 里的 ``CHECK(role IN (...))`` 是落盘 schema
字面量（旧库已按此建表），与本词表的一致性由测试锁定，不在
运行时拼 SQL。账号级 admin claim（administrator 等）、团队/
计划/协作角色是不同词表，不在此合并。
"""
from __future__ import annotations

from ..common.principal_names import (
    shadow_fold_text, strip_shadow_glyphs)
from ..common.protocol_value import decoded_identity_text

ROLE_OWNER = "owner"
ROLE_ADMIN = "admin"
ROLE_MEMBER = "member"
ROLE_VIEWER = "viewer"

#: Space 成员角色（权威源 space_memberships.role）。同一 principal
#: 在不同 Space 可持不同角色；角色只在该 Space 内有效，不跨 Space。
SPACE_ROLES = (ROLE_OWNER, ROLE_ADMIN, ROLE_MEMBER, ROLE_VIEWER)
#: 可管理成员（增删改）的角色。
SPACE_ADMIN_ROLES = (ROLE_OWNER, ROLE_ADMIN)
#: 可写角色（viewer 只读）。
SPACE_WRITE_ROLES = (ROLE_OWNER, ROLE_ADMIN, ROLE_MEMBER)
#: 旧协作空间兼容面可授予的角色（历史顺序 member 在前）。
LEGACY_SPACE_ASSIGNABLE_ROLES = (ROLE_MEMBER, ROLE_ADMIN)


#: Raw role text past this is garbage, not padding.
MAX_SPACE_ROLE_RAW_CHARS = 4096


def parse_space_role(value):
    """Normalized Space role, or None when invalid.

    Strip + casefold; non-strings and unknown words are
    invalid, never str()-ified into a role (role-sweep
    2026-12-26: writes rejected " Owner " instead of
    normalizing, unlike every other role surface).

    Shadow spellings (ZWSP/fullwidth/homoglyph/combining)
    are the same role, never a second identity beside it
    (role-check-b 2026-12-27: a shadow owner in
    required_roles denied the owner, and a shadow existing
    owner reached the member-policy core as a non-owner).
    Exact ``str`` only -- evil subclass hooks never run --
    and raw text is bounded before any fold/scan.
    PUA/unassigned glyphs are shadow spellings too
    (role-check-c: a PUA owner denied the owner).
    Encoded spellings are the same role too (role-check-e:
    an entity/percent/escape owner read invalid beside the
    shadow spelling that folded true, so required_roles and
    invite denied the owner; decoding delegates to
    ``protocol_value.decoded_identity_text``).
    """
    if type(value) is not str or len(value) > MAX_SPACE_ROLE_RAW_CHARS:
        return None
    # Invite-check-g: a QP/variant-tail owner read invalid
    # beside the entity/percent spelling that folded true.
    import re as _re
    decoded = _re.sub(
        r"=([0-9a-fA-F]{2})",
        lambda m: chr(int(m.group(1), 16)),
        decoded_identity_text(value))
    word = strip_shadow_glyphs(
        shadow_fold_text(decoded)).strip().strip("。｡")
    if word in SPACE_ROLES:
        return word
    # Invite-check-i: wrapped/leet/dot-slash owner
    # (【owner】/own3r/o.wner) read unknown beside the
    # QP/variant-tail spelling that folded true; shadow-word
    # judgement delegates to the retention authority.
    if any(ch.isspace() for ch in decoded.strip()) \
            or any(ch in "%&" for ch in decoded):
        return None
    from ..common.retention_value import shadow_word
    # Role-check-h: 1-as-i leet (adm1n/v13wer) read unknown
    # beside own3r; shadow_word folds 1 to l, i beside it.
    for shadow in (shadow_word(decoded),
                   shadow_word(decoded.replace("1", "i"))):
        if shadow in SPACE_ROLES:
            return shadow
    return None


__all__ = [
    "parse_space_role",
    "MAX_SPACE_ROLE_RAW_CHARS",
    "ROLE_OWNER",
    "ROLE_ADMIN",
    "ROLE_MEMBER",
    "ROLE_VIEWER",
    "SPACE_ROLES",
    "SPACE_ADMIN_ROLES",
    "SPACE_WRITE_ROLES",
    "LEGACY_SPACE_ASSIGNABLE_ROLES",
]
