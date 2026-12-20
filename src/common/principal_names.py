"""Principal 命名保留前缀（P1 Casbin 命名空间碰撞修复，2026-12-18）。

Casbin policy 里角色主体写作 ``role:<role>``。若账号名本身可以是
``role:admin`` / ``role:owner``，grouping 的 g 自匹配会让一个 viewer
成员借角色主体名过 admin/owner 门（审计后端 P1 第 1 项实测）。

双保险：
1. Casbin 侧 principal 主体一律加 ``principal:`` 前缀（见
   company_space/casbin_decision.py），与 ``role:`` 主体结构性不重叠；
2. 账号创建与加成员入口拒绝 ``role:`` 前缀名（本谓词），存量同名
   账号靠第 1 条与双判取交集兜底，不再能越权。
"""
from __future__ import annotations

#: Casbin 角色主体保留前缀；账号名不得以此开头（大小写不敏感）。
RESERVED_ROLE_PREFIX = "role:"


def is_reserved_role_principal(principal: object) -> bool:
    """True iff ``principal`` 以保留的 ``role:`` 前缀开头。

    前后空白先 strip（与各入口的 principal 规范化同口径），
    大小写不敏感（``Role:Admin`` 同样拒绝，防大小写绕过）。
    """
    value = principal if isinstance(principal, str) else str(principal or "")
    return value.strip().casefold().startswith(RESERVED_ROLE_PREFIX)
