"""双引擎第七批分片A：Space 成员管理授权纯核真移植 TS 唯一权威。

钉住：grant/removal/company_delete 判定只在 TS 核心
（sidecar/src/member-policy.ts，Rakazo Apache-2.0 @1cf4ae3
packages/core/src/account/organizations.ts 形态 + JARVIS P1
两面规则）；Python member_policy 判定删旧只留适配；IPC
member.policy 信封与 params Space 不一致拒、payload 跨 Space
认领拒、无 Space 不设 global 桶直接拒；核心不可用 fail-closed
503、无回落、绝不伪造放行。
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from src.common.principal_names import RESERVED_ROLE_PREFIX
from src.company_space import member_policy as adapter
from src.company_space.member_policy import (
    MEMBER_MANAGER_ROLES,
    MemberPolicyError,
    validate_company_delete,
    validate_member_grant,
    validate_member_removal,
)
from src.company_space.roles import SPACE_ADMIN_ROLES
from src.dual_engine.computer import MissingSpaceError
from src.dual_engine.member_policy import (
    MemberPolicyRefusalError,
    oneshot_client,
)

pytestmark = pytest.mark.skipif(
    shutil.which("node") is None, reason="node required"
)

ROOT = Path(__file__).resolve().parents[1]
GRANT = {
    "actor_role": "owner",
    "target_principal": "alice",
    "target_role": "member",
    "target_exists": True,
}


def test_oneshot_verdict_and_cross_space_refused():
    client = oneshot_client()
    verdict = client.call(
        "validate_member_grant", "sp1", {**GRANT, "space_id": "sp1"})
    assert verdict["allowed"] is True
    verdict = client.call("validate_member_grant", "sp1", {
        **GRANT, "actor_role": "admin", "target_role": "owner"})
    assert verdict["allowed"] is False
    assert verdict["status"] == 403
    assert verdict["code"] == "owner_grant_requires_owner"
    # payload 认领他 Space 拒（Space 最终负测）
    with pytest.raises(MemberPolicyRefusalError) as excinfo:
        client.call(
            "validate_member_grant", "sp2", {**GRANT, "space_id": "sp1"})
    assert excinfo.value.reason == "space_mismatch"
    # 无 Space 不设 global 桶：直接拒
    with pytest.raises(MissingSpaceError):
        client.call("validate_member_grant", "", GRANT)


def test_adapter_matrix_over_real_core(monkeypatch):
    client = oneshot_client()
    monkeypatch.setattr(adapter, "_core_client", lambda: client)
    validate_member_grant(
        "owner", "alice", "owner", space_id="sp1", target_exists=True)
    validate_member_removal(
        "admin", "alice", space_id="sp1", existing_role="member")
    validate_company_delete("owner", space_id="sp1")
    with pytest.raises(MemberPolicyError) as excinfo:
        validate_member_grant(
            "owner", "role:admin", "viewer",
            space_id="sp1", target_exists=True)
    assert (excinfo.value.status, excinfo.value.code) == (
        422, "reserved_principal")
    with pytest.raises(MemberPolicyError) as excinfo:
        validate_company_delete("admin", space_id="sp1")
    assert excinfo.value.status == 403


def test_adapter_fail_closed_when_core_unavailable(monkeypatch):
    class _Down:
        def call(self, *args, **kwargs):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(adapter, "_core_client", lambda: _Down())
    with pytest.raises(MemberPolicyError) as excinfo:
        validate_member_grant(
            "owner", "alice", "member",
            space_id="sp1", target_exists=True)
    assert excinfo.value.status == 503
    assert excinfo.value.code == "member_policy_unavailable"
    # 无 Space 同样 fail-closed，不走 global 桶
    with pytest.raises(MemberPolicyError) as excinfo:
        validate_company_delete("owner", space_id="")
    assert excinfo.value.status == 503


def test_contract_mirrors_pinned():
    # 角色词表与保留前缀：Python 侧唯一真相与 TS 核字面钉等
    assert MEMBER_MANAGER_ROLES == SPACE_ADMIN_ROLES
    ts = (ROOT / "sidecar/src/member-policy.ts").read_text(encoding="utf-8")
    assert 'MEMBER_MANAGER_ROLES = ["owner", "admin"]' in ts
    assert f'RESERVED_ROLE_PREFIX = "{RESERVED_ROLE_PREFIX}"' in ts
    # Python 判定已删：适配器不含判定规则字面
    py = (ROOT / "src/company_space/member_policy.py").read_text(
        encoding="utf-8")
    for rule in ("owner_grant_requires_owner", "space_admin_required",
                 "principal_not_found", "is_reserved_role_principal"):
        assert rule not in py, rule


def test_supervisor_ipc_member_policy_space_guard():
    """真 sidecar IPC：信封≠params 拒、跨 Space payload 拒。"""
    from src.dual_engine.computer import ensure_default_supervisor
    from src.dual_engine.member_policy import (
        MemberPolicyClient,
        sidecar_transport,
    )

    supervisor = ensure_default_supervisor()
    client = MemberPolicyClient(sidecar_transport(supervisor))
    verdict = client.call(
        "validate_company_delete", "sp1",
        {"actor_role": "admin", "space_id": "sp1"})
    assert verdict["allowed"] is False
    assert verdict["code"] == "company_delete_requires_owner"
    with pytest.raises(Exception) as excinfo:
        client.call(
            "validate_company_delete", "sp2",
            {"actor_role": "owner", "space_id": "sp1"})
    assert "space_mismatch" in str(excinfo.value) or (
        getattr(excinfo.value, "reason", "") == "space_mismatch")
