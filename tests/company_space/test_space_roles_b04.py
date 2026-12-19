"""B-04 角色词表唯一真相守卫（2026-12-19）。

- 词表逐值锁定（收敛前口径不变）；
- 各调用点引用的是同一对象（is），不是同值副本；
- 负断言：全树 src 禁止再手写由 Space 角色组成的元组/集合
  字面量（账号 claim {admin, administrator, owner} 等不同词表
  含非 Space 角色词，不在此列）；
- store 建表 CHECK 字面量与词表一致。
"""
from __future__ import annotations

import ast
from pathlib import Path

from src.company_space import roles
from src.company_space.roles import (
    LEGACY_SPACE_ASSIGNABLE_ROLES,
    SPACE_ADMIN_ROLES,
    SPACE_ROLES,
    SPACE_WRITE_ROLES,
)

SRC = Path(__file__).resolve().parents[2] / "src"
ROLES_PY = SRC / "company_space" / "roles.py"


def test_vocabulary_values_locked():
    assert SPACE_ROLES == ("owner", "admin", "member", "viewer")
    assert SPACE_ADMIN_ROLES == ("owner", "admin")
    assert SPACE_WRITE_ROLES == ("owner", "admin", "member")
    assert LEGACY_SPACE_ASSIGNABLE_ROLES == ("member", "admin")
    assert (roles.ROLE_OWNER, roles.ROLE_ADMIN,
            roles.ROLE_MEMBER, roles.ROLE_VIEWER) == SPACE_ROLES


def test_call_sites_share_the_same_objects():
    from src.company_space import SPACE_ROLES as pkg_roles
    from src.company_space.member_policy import MEMBER_MANAGER_ROLES
    from src.company_space.store import SPACE_ADMIN_ROLES as store_admin
    from src.company_space.store import SPACE_ROLES as store_roles
    from src.integrations.activepieces.adapter import ALLOWED_ROLES

    assert pkg_roles is SPACE_ROLES
    assert store_roles is SPACE_ROLES
    assert store_admin is SPACE_ADMIN_ROLES
    assert MEMBER_MANAGER_ROLES is SPACE_ADMIN_ROLES
    assert ALLOWED_ROLES is SPACE_WRITE_ROLES


def test_no_scattered_role_tuple_literals():
    vocab = set(SPACE_ROLES)
    offenders = []
    for path in sorted(SRC.rglob("*.py")):
        if path == ROLES_PY:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, (ast.Tuple, ast.Set)):
                values = [elt.value for elt in node.elts
                          if isinstance(elt, ast.Constant)
                          and isinstance(elt.value, str)]
                if len(values) >= 2 and len(values) == len(node.elts) \
                        and set(values) <= vocab:
                    offenders.append(
                        f"{path.relative_to(SRC)}:{node.lineno} {values}")
            elif isinstance(node, ast.Call) and isinstance(
                    node.func, ast.Name) and node.func.id == "frozenset" \
                    and node.args and isinstance(node.args[0], (ast.Set, ast.Tuple)):
                values = [elt.value for elt in node.args[0].elts
                          if isinstance(elt, ast.Constant)
                          and isinstance(elt.value, str)]
                if len(values) >= 2 and set(values) <= vocab:
                    offenders.append(
                        f"{path.relative_to(SRC)}:{node.lineno} {values}")
    assert offenders == [], (
        "Space 角色元组只能在 company_space/roles.py 定义，"
        f"别处改引常量：{offenders}")


def test_store_schema_check_matches_vocabulary():
    store_src = (SRC / "company_space" / "store.py").read_text(
        encoding="utf-8")
    check = "CHECK(role IN ('owner','admin','member','viewer'))"
    assert check in store_src
    assert tuple(check.split("'")[1::2]) == SPACE_ROLES
