"""状态机非法转移扫查：技能运行授权 reject/revoke/consume 守卫。

合法转移：pending --approve--> approved --revoke(always)--> revoked；
pending --reject--> rejected。终态/已批不得被 reject 改写，
未批/终态不得被 revoke 改写，consume 只扣 approved 的次数。
"""
from __future__ import annotations

import pytest

from src.gateway.skill_runtime import SkillApprovalStore, SkillRunRefused


@pytest.fixture(autouse=True)
def _isolate(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))


def _request(store, entrypoint="main"):
    return store.request(
        skill_id="demo", skill_name="demo", entrypoint=entrypoint,
        package_hash="pkg", script_sha256="sha", script="scripts/run.py",
        interpreter="python", limits={}, network=False, requester="bot",
    )


def test_reject_only_from_pending():
    store = SkillApprovalStore()
    row = _request(store)
    store.approve(row["approval_id"], mode="always", approved_by="boss")
    with pytest.raises(SkillRunRefused):
        store.reject(row["approval_id"], rejected_by="boss")
    # 已批的记住授权不被 reject 改写
    assert [r["approval_id"] for r in store.remembered("demo")] == [
        row["approval_id"]]

    row2 = _request(store, entrypoint="other")
    store.reject(row2["approval_id"], rejected_by="boss")
    with pytest.raises(SkillRunRefused):
        store.reject(row2["approval_id"], rejected_by="boss")


def test_revoke_only_remembered_approved():
    store = SkillApprovalStore()
    pending = _request(store)
    with pytest.raises(SkillRunRefused):
        store.revoke(pending["approval_id"], revoked_by="boss")
    # pending 仍可正常批准（未被 revoke 改写成终态）
    store.approve(pending["approval_id"], mode="once", approved_by="boss")
    # once 授权不是记住授权，不走 revoke
    with pytest.raises(SkillRunRefused):
        store.revoke(pending["approval_id"], revoked_by="boss")

    remembered = _request(store, entrypoint="other")
    store.approve(remembered["approval_id"], mode="always",
                  approved_by="boss")
    out = store.revoke(remembered["approval_id"], revoked_by="boss")
    assert out["status"] == "revoked"
    with pytest.raises(SkillRunRefused):
        store.revoke(remembered["approval_id"], revoked_by="boss")
    with pytest.raises(SkillRunRefused):
        store.reject(remembered["approval_id"], rejected_by="boss")


def test_consume_only_approved():
    store = SkillApprovalStore()
    row = _request(store)
    store.consume(row["approval_id"])  # pending: no-op, 不报错不扣
    store.approve(row["approval_id"], mode="once", approved_by="boss")
    store.consume(row["approval_id"])
    assert store.find_approved("demo", "main", "pkg", "sha") is None
