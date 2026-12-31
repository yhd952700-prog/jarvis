"""正式包门2：Space 唯一权威收尾负向矩阵 + 回填幂等实测。

覆盖：membership 唯一可见性（owner 列不单独放行）、删公司审计
墓碑保留、CONVERGE flag 不复活 legacy 写、legacy 只读、回填
脚本两跑幂等、同用户甲 admin 乙 viewer 跨 Space 矩阵、
无归属员工 delegate fail-closed。
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from src.company_space import CompanySpaceStore, IsolationError
from src.spaces.adapter import ConvergedSpaces, LegacySpaceReadOnly, converge_enabled
from src.spaces.store import SpaceStore

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture()
def store(tmp_path):
    s = CompanySpaceStore(tmp_path / "cs.db")
    yield s
    s.close()


def test_owner_column_alone_no_longer_grants_visibility(store):
    a = store.create_company("公司A", "boss")
    store.add_member(a["space_id"], "alice", "admin", actor="boss")
    store.add_member(a["space_id"], "carol", "owner", actor="boss")
    # 另一 owner 在位时创建者可被移出 membership（移除 owner 仅
    # owner 执行，P1 收敛后 admin alice 不可），owner 列不再放行：
    # 列表/单查/改名/删公司对 boss 全部不可见（membership 权威）。
    assert store.remove_member(a["space_id"], "boss", actor="carol")
    assert store.list_companies("boss") == []
    assert store.list_spaces(["boss"]) == []
    assert store.get_space(a["space_id"], ["boss"]) is None
    assert store.get_company(a["company_id"], ["boss"]) is None
    assert store.rename_company(a["company_id"], "改名", ["boss"]) is None
    assert store.delete_company(a["company_id"], ["boss"]) is False
    # alice 仍可见可管。
    assert [c["company_id"] for c in store.list_companies("alice")] == [a["company_id"]]


def test_delete_company_retains_audit_tombstone(store):
    a = store.create_company("公司A", "boss")
    before = store.audit(a["space_id"])
    assert any(r["action"] == "company.created" for r in before)
    assert store.delete_company(a["company_id"], ["boss"]) is True
    after = store.audit(a["space_id"])
    actions = [r["action"] for r in after]
    assert "company.created" in actions and "company.deleted" in actions
    # 活 Space 已不存在，墓碑审计不解析为可见 Space。
    assert store.get_space(a["space_id"], ["boss"]) is None


def test_converge_flag_cannot_revive_legacy_writes(monkeypatch):
    monkeypatch.setenv("JARVIS_SPACE_CONVERGE", "0")
    assert converge_enabled() is True


def test_cross_space_matrix_admin_vs_viewer(store, tmp_path):
    """同用户 alice：甲 admin、乙 viewer；丙公司非成员。逐面负向。"""
    a = store.create_company("甲公司", "boss")
    b = store.create_company("乙公司", "other")
    c = store.create_company("丙公司", "third")
    store.add_member(a["space_id"], "alice", "admin", actor="boss")
    store.add_member(b["space_id"], "alice", "viewer", actor="other")
    legacy = SpaceStore(str(tmp_path / "spaces.db"))
    old = legacy.create_space("boss", "老空间")
    ad = ConvergedSpaces(store, legacy)
    # 读：甲乙可见、丙不可见；legacy 只读可见给 owner。
    assert ad.get_space(a["space_id"], ["alice"]) is not None
    assert ad.get_space(b["space_id"], ["alice"]) is not None
    assert ad.get_space(c["space_id"], ["alice"]) is None
    listed = {s["space_id"] for s in ad.list_spaces(["alice"])}
    assert listed == {a["space_id"], b["space_id"]}
    # 写角色：甲 admin 可加成员，乙 viewer 不可（服务端验）。
    store.add_member(a["space_id"], "bob", "member", actor="alice")
    with pytest.raises(IsolationError):
        store.add_member(b["space_id"], "bob", "member", actor="alice")
    with pytest.raises(IsolationError):
        store.resolve_space_context(b["space_id"], "alice", ("owner", "admin"))
    with pytest.raises(IsolationError):
        store.resolve_space_context(c["space_id"], "alice")
    # legacy 写恒只读（409 由网关映射 LegacySpaceReadOnly）。
    with pytest.raises(LegacySpaceReadOnly):
        ad.add_task(old["space_id"], "任务", "boss")
    with pytest.raises(LegacySpaceReadOnly):
        ad.delete_space(old["space_id"], ["boss"])
    # 移除甲 membership 后立即失权，乙不受影响。
    assert store.remove_member(a["space_id"], "alice", actor="boss")
    with pytest.raises(IsolationError):
        store.resolve_space_context(a["space_id"], "alice")
    assert store.resolve_space_context(b["space_id"], "alice").role == "viewer"


def test_backfill_script_idempotent_two_runs(tmp_path):
    legacy_db = tmp_path / "spaces.db"
    company_db = tmp_path / "company_space.db"
    legacy = SpaceStore(str(legacy_db))
    sp = legacy.create_space("boss", "老空间", "介绍")
    legacy.add_member(sp["space_id"], "alice", role="admin")
    legacy.add_task(sp["space_id"], "老任务", "boss")
    env = dict(os.environ, TMPDIR="/tmp")
    reports = []
    for _ in range(2):
        out = subprocess.run(
            [sys.executable, str(ROOT / "scripts/backfill_legacy_spaces.py"),
             "--legacy-db", str(legacy_db), "--company-db", str(company_db)],
            capture_output=True, text=True, env=env, timeout=120)
        assert out.returncode == 0, out.stderr
        reports.append(json.loads(out.stdout))
    auth = CompanySpaceStore(company_db)
    try:
        companies = auth.list_companies("boss")
        assert len(companies) == 1  # 两跑只建一家
        sid = companies[0]["space_id"]
        members = {m["principal_id"]: m["role"] for m in auth.list_members(sid)}
        assert members.get("boss") == "owner"
        assert members.get("alice") in ("admin", "member")
        assert len(auth.list_legacy_maps()) == 1
        # legacy 别名解析到权威 Space 且可写（写落权威表）。
        ad = ConvergedSpaces(auth, SpaceStore(str(legacy_db)))
        view = ad.get_space(sp["space_id"], ["boss"])
        assert view["space_id"] == sid and view["source"] == "company_space"
        assert len(view["tasks"]) == 1  # 任务不重复回填
    finally:
        auth.close()


def test_delegate_unassigned_bots_fail_closed(monkeypatch):
    from src.gateway import config_consumption as cc
    bots = {"b1": {"id": "b1", "space_id": "", "advanced_config": {}},
            "b2": {"id": "b2", "space_id": "", "advanced_config": {}}}
    monkeypatch.setattr(cc, "_bot_of", lambda owner, bid: bots.get(bid))
    with pytest.raises(cc.DelegateNotAllowed) as exc:
        cc.assert_delegate_allowed("boss", "b1", "b2")
    assert exc.value.code == "delegate_cross_space"
