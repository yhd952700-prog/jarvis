"""后端融合第二十五批分片 D：global_legacy /v1/export 认领面负测。

HOLD2（POST /v1/accounts/unassigned/assign、GET .../items）保留不删；
新面 GET /v1/export/unassigned/items + POST /v1/export/unassigned/claim
为替代认领面：查无主目标/员工、认领给账号。门控：真 root（活树判定，
admin 声称/树外 legacy/非成员/被移出成员一律中性 404）、条目所属
Space 的目标账号须为现成员（非成员/被移出一律拒且零副作用）、审计
只走 identity record_event 单账本、幂等重放不重复审计、并发认领
只成一笔、清单白名单字段不带凭证、30 天口径不变（逾期条目仍在
认领清单可认领回，legacy_visible 规则不改）。
真实身份树/CompanySpaceStore，AIStateManager 为边界替身（行形状与
list_goals/list_all_employees 摘要一致，含 owner_explicit/owner_account_id）。
"""
from __future__ import annotations

import threading
import time

import pytest
from fastapi import HTTPException

import src.kernels.identity as identity_module
from src.company_space import _reset_company_space_store, get_company_space_store
from src.gateway.account_context import AccountContext
from src.kernels.identity import get_identity_manager
from src.kernels.identity._accounts import AccountNode


class FakeManager:
    """无归属目标/员工替身：assign 只认无显式归属，与真实实现同口径。"""

    def __init__(self):
        self.goals = [
            {"goal_id": "g-legacy", "state": "completed",
             "created_at": "2020-01-01T00:00:00+00:00",
             "owner_account_id": "boss", "owner_explicit": False,
             "assigned_employee_id": "bot-a", "assigned_employee": "emp-a",
             "api_key": "SECRET-GOAL-KEY"},
            {"goal_id": "g-plain", "state": "active",
             "created_at": "2026-12-01T00:00:00+00:00",
             "owner_account_id": "boss", "owner_explicit": False},
            {"goal_id": "g-own", "state": "active",
             "owner_account_id": "alice", "owner_explicit": True},
        ]
        self.employees = [
            {"name": "emp-a", "display_name": "甲员工",
             "employee_id": "bot-a", "owner_account_id": "boss",
             "owner_explicit": False, "model": "m1",
             "api_key": "SECRET-EMP-KEY", "token": "SECRET-EMP-TOKEN"},
            {"name": "emp-plain", "display_name": "乙员工",
             "employee_id": "bot-p", "owner_account_id": "boss",
             "owner_explicit": False},
            {"name": "jarvis-default", "display_name": "贾维斯",
             "employee_id": "jarvis", "owner_account_id": "boss",
             "owner_explicit": False},
        ]
        self.assign_calls = []

    def list_goals(self, viewer):
        return [dict(r) for r in self.goals]

    def list_all_employees(self, viewer):
        return [dict(r) for r in self.employees]

    def assign_goal_owner(self, goal_id, owner):
        time.sleep(0.02)  # 放大竞态窗：无锁实现会在此双写
        for row in self.goals:
            if row["goal_id"] == goal_id and not row["owner_explicit"]:
                row["owner_account_id"] = owner
                row["owner_explicit"] = True
                self.assign_calls.append(("goal", goal_id, owner))
                return True
        return False

    def assign_employee_owner(self, name, owner):
        time.sleep(0.02)
        for row in self.employees:
            if row["name"] == name and not row["owner_explicit"]:
                row["owner_account_id"] = owner
                row["owner_explicit"] = True
                self.assign_calls.append(("employee", name, owner))
                return True
        return False


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB", str(tmp_path / "cs.db"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "wb.db"))
    monkeypatch.setattr(identity_module, "_global_manager", None)
    _reset_company_space_store()
    manager = get_identity_manager()
    manager.register_root_account("boss", permissions={"*"})
    for name in ("alice", "dave", "eve"):
        manager.create_member_account(actor="boss", principal=name,
                                      role="operator")
    # 树外 legacy 身份带 admin 声称：不是真 root。
    manager.create_human_identity("mallory", permissions={"admin"})
    store = get_company_space_store()
    company = store.create_company("公司A", owner="alice")
    space_id = company["space_id"]
    store.add_member(space_id, "dave", "member", actor="alice")
    store.bind_bot("bot-a", company["company_id"])
    fake = FakeManager()
    monkeypatch.setattr("src.gateway.ai_management.AIStateManager",
                        lambda: fake)
    audit = []
    real_record = manager.record_event

    def record(**kwargs):
        audit.append(kwargs)
        return real_record(**kwargs)

    monkeypatch.setattr(manager, "record_event", record)

    def ctx(principal, subtree=None, *, root=None, standalone=False,
            viewed_as_by=None):
        node = manager.get_account(principal)
        if node is None:  # 树外主体合成节点（与 account_context 同形）
            node = AccountNode(principal=principal, parent_id="", depth=1,
                               root_id="", permissions=frozenset({"admin"}),
                               source="outside_tree")
        if root is not None:  # 伪造声称：节点自称 root，活树不是
            node = AccountNode(
                principal=principal,
                parent_id=None if root else "boss",
                depth=0 if root else 1,
                root_id=principal if root else "boss",
                permissions=frozenset({"admin"}))
        return AccountContext(
            principal=principal, node=node,
            subtree=tuple(subtree or (principal,)),
            standalone=standalone, viewed_as_by=viewed_as_by)

    boss = ctx("boss", ("boss", "alice", "dave", "eve"))
    return {"manager": manager, "store": store, "space_id": space_id,
            "company": company, "fake": fake, "audit": audit, "ctx": ctx,
            "boss": boss}


def _claim(env, context, kind, item_id, owner):
    from src.gateway.org_export import (
        ExportClaimRequest, claim_export_unassigned)
    return claim_export_unassigned(
        ExportClaimRequest(kind=kind, item_id=item_id, owner=owner),
        context=context)


def test_export_claim_list_root_only_no_credentials(env):
    from src.gateway.org_export import list_export_claim_items

    listing = list_export_claim_items(env["boss"])
    assert listing["counts"] == {"goals": 2, "employees": 2}
    assert listing["claim_window_days"] == 30
    assert {a["principal"] for a in listing["accounts"]} == {
        "boss", "alice", "dave", "eve"}
    blob = repr(listing)
    assert "SECRET" not in blob and "api_key" not in blob
    # 逾期（2020 年）条目仍在认领清单：30 天默认不可见、可认领回不变。
    assert "g-legacy" in {g["goal_id"] for g in listing["goals"]}
    goal = next(g for g in listing["goals"] if g["goal_id"] == "g-legacy")
    assert goal["space_id"] == env["space_id"]
    # 非成员/被移出成员/admin 声称非真 root/伪造 root 节点/ViewAs：
    # 一律中性 404，不泄露待归属区存在。
    env["store"].add_member(env["space_id"], "eve", "member", actor="alice")
    env["store"].remove_member(env["space_id"], "eve", actor="alice")
    for bad in (env["ctx"]("alice", ("alice",)),
                env["ctx"]("eve", ("eve",)),
                env["ctx"]("mallory"),
                env["ctx"]("alice", ("alice", "dave"), root=True),
                env["ctx"]("boss", ("boss",), viewed_as_by="boss")):
        with pytest.raises(HTTPException) as exc:
            list_export_claim_items(bad)
        assert exc.value.status_code == 404


def test_export_claim_space_gate_and_admin_claim(env):
    # 条目属甲 Space：认领给非成员 eve / 被移出的 dave 一律拒、零副作用。
    env["store"].remove_member(env["space_id"], "dave", actor="alice")
    for owner in ("eve", "dave"):
        with pytest.raises(HTTPException) as exc:
            _claim(env, env["boss"], "employee", "emp-a", owner)
        assert exc.value.status_code == 403
    assert env["fake"].assign_calls == []
    assert not [a for a in env["audit"]
                if a["action"] == "account.unassigned.assign"]
    # admin 声称非真 root 操作者：404 且零副作用。
    with pytest.raises(HTTPException) as exc:
        _claim(env, env["ctx"]("mallory"), "goal", "g-plain", "mallory")
    assert exc.value.status_code == 404
    assert env["fake"].assign_calls == []
    # 现成员 alice 可认领甲 Space 条目；审计单账本一笔。
    result = _claim(env, env["boss"], "employee", "emp-a", "alice")
    assert result == {"ok": True, "kind": "employee", "item_id": "emp-a",
                      "owner": "alice", "space_id": env["space_id"],
                      "idempotent": False}
    events = [a for a in env["audit"]
              if a["action"] == "account.unassigned.assign"]
    assert len(events) == 1
    assert events[0]["actor"] == "boss" and events[0]["target"] == "alice"
    assert events[0]["details"]["surface"] == "export_claim"
    # 幂等重放：同条目同 owner 返回成功、不重复写、不重复审计。
    replay = _claim(env, env["boss"], "employee", "emp-a", "alice")
    assert replay["idempotent"] is True
    assert len(env["fake"].assign_calls) == 1
    assert len([a for a in env["audit"]
                if a["action"] == "account.unassigned.assign"]) == 1
    # 已认领给他人后再认领给第三人：409，不改归属。
    with pytest.raises(HTTPException) as exc:
        _claim(env, env["boss"], "employee", "emp-a", "eve")
    assert exc.value.status_code == 409


def test_export_claim_concurrent_single_winner(env):
    results, errors = [], []

    def run(owner):
        try:
            results.append(_claim(env, env["boss"], "goal", "g-plain", owner))
        except HTTPException as exc:
            errors.append(exc.status_code)

    threads = [threading.Thread(target=run, args=(owner,))
               for owner in ("alice", "dave", "eve", "alice")]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    winners = [r for r in results if not r["idempotent"]]
    assert len(winners) == 1
    assert len(env["fake"].assign_calls) == 1
    assert len([a for a in env["audit"]
                if a["action"] == "account.unassigned.assign"]) == 1
    # 输家要么同 owner 幂等成功，要么 409；绝无第二笔写入。
    assert all(code == 409 for code in errors)
    assert len(results) + len(errors) == 4


def test_export_claim_routes_registered_and_legacy_kept(env):
    from src.gateway.org_export import export_router, router

    new_paths = {(r.path, tuple(sorted(r.methods or ())))
                 for r in export_router.routes}
    assert ("/v1/export/unassigned/items", ("GET",)) in new_paths
    assert ("/v1/export/unassigned/claim", ("POST",)) in new_paths
    old_paths = {(r.path, tuple(sorted(r.methods or ())))
                 for r in router.routes}
    # HOLD2 保留不删，待 Hughes 批准后另行删除。
    assert ("/v1/accounts/unassigned/items", ("GET",)) in old_paths
    assert ("/v1/accounts/unassigned/assign", ("POST",)) in old_paths
    # 30 天规则本体不变。
    from src.common.global_legacy import LEGACY_CLAIM_WINDOW_DAYS, legacy_visible
    assert LEGACY_CLAIM_WINDOW_DAYS == 30
    assert legacy_visible("", "2020-01-01T00:00:00+00:00") is False
    assert legacy_visible("space-x", "2020-01-01T00:00:00+00:00") is True
