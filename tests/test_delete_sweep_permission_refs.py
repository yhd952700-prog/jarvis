"""删除断引用扫查：被 agent 引用的权限模板/审批策略不可删。

此前 delete_profile/delete_policy 直接删行，agent_permissions /
agent_approvals 里的 profile_id/policy_id 悬空：template 绑定静默
跌落到 binding.grants（通常为空），policy 绑定静默跌落 custom
ask_risky，界面仍显示 template/policy 模式指向不存在的行。
口径同 kb 分类删除：仍被引用先 409 冲突，解绑后才可删。
"""

from __future__ import annotations

import pytest

from src.permission_center.service import (
    PermissionConflictError,
    PermissionNotFoundError,
    PermissionCenterService,
    empty_grants,
)
from src.permission_center.store import PermissionCenterStore


@pytest.fixture()
def svc(tmp_path):
    store = PermissionCenterStore(str(tmp_path / "perm.db"))
    return PermissionCenterService(store=store, agent_exists=lambda _a: True)


def test_delete_referenced_profile_conflicts(svc):
    grants = empty_grants()
    grants["filesystem"]["read"] = "granted"
    profile = svc.create_profile("reader", grants=grants)
    svc.set_agent_permission(
        "agent-1", "template", profile_id=profile["profile_id"])
    with pytest.raises(PermissionConflictError):
        svc.delete_profile(profile["profile_id"])
    # 模板与绑定都还在，授权不静默消失
    assert svc.store.get_profile(profile["profile_id"]) is not None
    assert svc.evaluate("agent-1", "filesystem", "read")["allowed"] is True
    # 解绑后可删
    svc.set_agent_permission("agent-1", "inherit_global")
    assert svc.delete_profile(profile["profile_id"]) is True
    with pytest.raises(PermissionNotFoundError):
        svc.delete_profile(profile["profile_id"])


def test_delete_referenced_policy_conflicts(svc):
    policy = svc.create_policy("strict", mode="ask_all")
    svc.set_agent_approval("agent-1", policy_id=policy["policy_id"])
    with pytest.raises(PermissionConflictError):
        svc.delete_policy(policy["policy_id"])
    assert svc.store.get_policy(policy["policy_id"]) is not None
    view = svc.get_agent_approval("agent-1")
    assert view["mode"] == "ask_all" and view["source"] == "policy"
    svc.set_agent_approval("agent-1", mode="inherit_global")
    assert svc.delete_policy(policy["policy_id"]) is True
    with pytest.raises(PermissionNotFoundError):
        svc.delete_policy(policy["policy_id"])


def test_delete_unreferenced_profile_and_policy(svc):
    profile = svc.create_profile("unused")
    policy = svc.create_policy("unused", mode="ask_risky")
    assert svc.delete_profile(profile["profile_id"]) is True
    assert svc.delete_policy(policy["policy_id"]) is True
