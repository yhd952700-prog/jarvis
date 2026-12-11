"""W4M-10：无归属目标/员工不进任何账号导出包，擦除不误删无归属行。

两处字面兜底（collect_goals、_erase_employees 的 ``or context.principal``）
已删；更深一层是摘要层把无归属填成默认账号（根），故导出/擦除只认
``owner_explicit is True`` 的显式归属。清单 tripwire 同步：包内出现
无归属行即 other_accounts_data=true。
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


_GOAL_ROWS = [
    {"goal_id": "own", "owner_account_id": "root1", "owner_explicit": True},
    {"goal_id": "member", "owner_account_id": "member1", "owner_explicit": True},
    # 摘要层兜底填充：owner 显示为根，但并非显式归属。
    {"goal_id": "legacy-filled", "owner_account_id": "root1", "owner_explicit": False},
    {"goal_id": "legacy-empty", "owner_account_id": "", "owner_explicit": False},
    {"goal_id": "legacy-missing"},
]

_EMP_ROWS = [
    {"name": "own-emp", "owner_account_id": "root1", "owner_explicit": True},
    {"name": "legacy-filled", "owner_account_id": "root1", "owner_explicit": False},
    {"name": "legacy-empty", "owner_account_id": "", "owner_explicit": False},
    {"name": "jarvis-default", "owner_account_id": "root1", "owner_explicit": True},
]


def test_collect_goals_excludes_unassigned(monkeypatch):
    from src.gateway.data_portability import collect_goals

    class _FakeManager:
        def list_goals(self, viewer):
            return list(_GOAL_ROWS)

    monkeypatch.setattr("src.gateway.ai_management.AIStateManager", _FakeManager)
    rows = collect_goals(_ctx("root1", ("root1", "member1"), True))
    assert [r["goal_id"] for r in rows] == ["own"]


def test_collect_employees_excludes_default_filled_unassigned(monkeypatch):
    from src.gateway.data_portability import collect_employees

    class _FakeManager:
        def list_all_employees(self, viewer):
            return list(_EMP_ROWS)

    monkeypatch.setattr("src.gateway.ai_management.AIStateManager", _FakeManager)
    rows = collect_employees(_ctx("root1", ("root1", "member1"), True))
    assert [r["name"] for r in rows] == ["own-emp"]


def test_erase_employees_never_deletes_unassigned(monkeypatch):
    from src.gateway.account_erasure import _erase_employees

    removed = []

    class _FakeManager:
        def list_all_employees(self, viewer):
            return list(_EMP_ROWS)

        def remove_employee(self, name, viewer):
            removed.append(name)
            return True

    monkeypatch.setattr("src.gateway.ai_management.AIStateManager", _FakeManager)
    ctx = _ctx("root1", ("root1", "member1"), True)
    assert _erase_employees(ctx, dry_run=True) == 1
    assert _erase_employees(ctx, dry_run=False) == 1
    assert removed == ["own-emp"]


def test_tripwire_flags_unassigned_rows_in_package():
    from src.gateway.data_portability import _export_contains_foreign_data

    ctx = _ctx("root1", ("root1", "member1"), True)
    own_goal = [{"owner_account_id": "root1", "owner_explicit": True}]
    assert _export_contains_foreign_data(ctx, [], own_goal, [], []) is False
    unassigned_goal = [{"owner_account_id": "root1", "owner_explicit": False}]
    assert _export_contains_foreign_data(ctx, [], unassigned_goal, [], []) is True
    empty_owner_emp = [{"owner_account_id": "", "owner_explicit": False}]
    assert _export_contains_foreign_data(ctx, [], [], empty_owner_emp, []) is True


def test_explicit_owner_of_entry_never_guesses():
    from src.gateway.ai_management import explicit_owner_of_entry

    assert explicit_owner_of_entry({"owner_account_id": " root1 "}) == "root1"
    assert explicit_owner_of_entry({"owner_account_id": ""}) == ""
    assert explicit_owner_of_entry({}) == ""
    assert explicit_owner_of_entry(None) == ""
