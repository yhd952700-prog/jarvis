"""E11 §5 导出候选：缺失归属的员工不再默认归调用方（collect_employees）。

旧过滤 `str(row.get("owner_account_id") or context.principal)` 把无归属
老员工算作调用方自己的员工，根导出时会作为根"拥有"的资料带出——与
第 6 条"禁止擅自归到根账号名下"同类冲突。现缺失/空归属一律排除，
不进任何账号的导出包（待归属处置，与记忆 __unassigned__、知识库
unassigned_documents 同口径）。
注：管理侧归属解析链（_employee_owner → normalise_owner →
default_account_id）本次不动；加密备份 _collect_employees 亦不动。
"""
from __future__ import annotations

from src.gateway.account_context import AccountContext
from src.kernels.identity._accounts import AccountNode


def _ctx(principal: str, subtree, root: bool) -> AccountContext:
    node = AccountNode(
        principal=principal,
        parent_id=None if root else "root1",
        depth=0 if root else 1,
        root_id=principal if root else "root1",
    )
    return AccountContext(
        principal=principal, node=node, subtree=tuple(subtree), standalone=False
    )


def test_missing_owner_employees_are_excluded_from_export(monkeypatch):
    from src.gateway.data_portability import collect_employees

    class _FakeManager:
        def list_all_employees(self, viewer):
            return [
                {"name": "own-emp", "owner_account_id": "root1", "owner_explicit": True},
                {"name": "member-emp", "owner_account_id": "member1", "owner_explicit": True},
                {"name": "legacy-no-owner", "owner_account_id": None},
                {"name": "legacy-empty-owner", "owner_account_id": ""},
                {"name": "legacy-missing-owner"},
                {"name": "jarvis-default", "owner_account_id": "root1", "owner_explicit": True},
            ]

    monkeypatch.setattr(
        "src.gateway.ai_management.AIStateManager", _FakeManager
    )
    rows = collect_employees(_ctx("root1", ("root1", "member1"), True))
    assert [r["name"] for r in rows] == ["own-emp"]


def test_member_export_excludes_missing_owner_employees(monkeypatch):
    from src.gateway.data_portability import collect_employees

    class _FakeManager:
        def list_all_employees(self, viewer):
            return [
                {"name": "member-emp", "owner_account_id": "member1", "owner_explicit": True},
                {"name": "legacy-no-owner", "owner_account_id": None},
            ]

    monkeypatch.setattr(
        "src.gateway.ai_management.AIStateManager", _FakeManager
    )
    rows = collect_employees(_ctx("member1", ("member1",), False))
    assert [r["name"] for r in rows] == ["member-emp"]
