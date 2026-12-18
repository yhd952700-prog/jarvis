"""PyCasbin 对比记录（正式判定见 test_casbin_enforce.py）：
默认正式判定下两路一致性与差异记录；标注回滚的用例验证
JARVIS_CASBIN_ENFORCE=0 时旧影子语义逐字保留。"""
import itertools
import logging

import pytest

from src.company_space import (CompanySpaceStore, IsolationError,
                               casbin_shadow_divergences,
                               casbin_shadow_stats)
from src.company_space import casbin_shadow


@pytest.fixture()
def store(tmp_path, monkeypatch):
    monkeypatch.delenv("JARVIS_CASBIN_SHADOW", raising=False)
    monkeypatch.delenv("JARVIS_CASBIN_ENFORCE", raising=False)
    casbin_shadow.reset_shadow_state()
    s = CompanySpaceStore(tmp_path / "cs.db")
    a = s.create_company("公司A", "boss")
    b = s.create_company("公司B", "other")
    s.add_member(a["space_id"], "alice", "admin", actor="boss")
    s.add_member(b["space_id"], "alice", "viewer", actor="other")
    s.add_member(a["space_id"], "carol", "viewer", actor="boss")
    yield s, a, b
    s.close()
    casbin_shadow.reset_shadow_state()


def test_same_space_allow_shadow_agrees(store):
    s, a, _b = store
    assert s.resolve_space_context(a["space_id"], "alice").role == "admin"
    assert s.resolve_space_context(
        a["space_id"], "alice", ("owner", "admin")).role == "admin"
    stats = casbin_shadow_stats()
    assert stats["total"] == 2 and stats["match"] == 2
    assert stats["mismatch"] == 0 and stats["agreement_rate"] == 1.0


def test_cross_space_and_no_membership_deny_shadow_agrees(store):
    s, a, b = store
    # alice 是 A 的 admin，进 B 只有 viewer；carol 无 B membership；
    # mallory 无任何 membership；假 Space 同样拒绝。
    with pytest.raises(IsolationError):
        s.resolve_space_context(b["space_id"], "alice", ("owner", "admin"))
    with pytest.raises(IsolationError):
        s.resolve_space_context(b["space_id"], "carol")
    with pytest.raises(IsolationError):
        s.resolve_space_context(a["space_id"], "mallory")
    with pytest.raises(IsolationError):
        s.resolve_space_context("sp-nope", "boss")
    stats = casbin_shadow_stats()
    assert stats["total"] == 4 and stats["match"] == 4
    assert stats["mismatch"] == 0


def test_role_difference_per_space(store):
    s, a, b = store
    # 同一人：A 内 admin 放行管理角色，B 内 viewer 拒绝管理角色、
    # 放行 viewer——domain=space_id 隔离角色，影子须一致。
    assert s.resolve_space_context(
        a["space_id"], "alice", ("admin",)).role == "admin"
    assert s.resolve_space_context(
        b["space_id"], "alice", ("viewer",)).role == "viewer"
    with pytest.raises(IsolationError):
        s.resolve_space_context(b["space_id"], "alice", ("admin",))
    with pytest.raises(IsolationError):
        s.resolve_space_context(a["space_id"], "carol", ("member",))
    stats = casbin_shadow_stats()
    assert stats["total"] == 4 and stats["match"] == 4


def test_full_matrix_agreement_rate(store):
    """全矩阵实测一致率：principal x space x required_roles。"""
    s, a, b = store
    principals = ["boss", "other", "alice", "carol", "mallory", ""]
    spaces = [a["space_id"], b["space_id"], "sp-nope", ""]
    required_options = [None, ("owner",), ("owner", "admin"),
                        ("member",), ("viewer",),
                        ("owner", "admin", "member", "viewer")]
    cases = 0
    for principal, space_id, required in itertools.product(
            principals, spaces, required_options):
        cases += 1
        try:
            s.resolve_space_context(space_id, principal, required)
        except IsolationError:
            pass
    stats = casbin_shadow_stats()
    assert cases == 144
    assert stats["total"] == cases
    assert stats["mismatch"] == 0 and stats["error"] == 0
    assert stats["agreement_rate"] == 1.0
    assert casbin_shadow_divergences() == []


def test_shadow_never_changes_authoritative_result(store, monkeypatch,
                                                   caplog):
    """回滚模式注入影子反判：旧直判结果不变，差异进日志与
    可查记录（正式判定下反判治理见 test_casbin_enforce）。"""
    s, a, _b = store
    monkeypatch.setenv("JARVIS_CASBIN_ENFORCE", "0")
    real_decide = casbin_shadow.casbin_decide
    monkeypatch.setattr(
        casbin_shadow, "casbin_decide",
        lambda *args, **kwargs: not real_decide(*args, **kwargs))
    with caplog.at_level(logging.WARNING, logger="jarvis.casbin_shadow"):
        # 现行放行仍放行、现行拒绝仍拒绝。
        assert s.resolve_space_context(
            a["space_id"], "alice").role == "admin"
        with pytest.raises(IsolationError):
            s.resolve_space_context(a["space_id"], "mallory")
    stats = casbin_shadow_stats()
    assert stats["total"] == 2 and stats["mismatch"] == 2
    assert stats["agreement_rate"] == 0.0
    divergences = casbin_shadow_divergences()
    assert len(divergences) == 2
    assert divergences[0]["authoritative"] is True
    assert divergences[0]["shadow"] is False
    assert "casbin shadow divergence" in caplog.text


def test_shadow_error_is_swallowed_and_counted(store, monkeypatch):
    """回滚模式影子异常只计数不传播（正式判定下 fail-closed）。"""
    s, a, _b = store
    monkeypatch.setenv("JARVIS_CASBIN_ENFORCE", "0")

    def boom(*args, **kwargs):
        raise RuntimeError("shadow exploded")

    monkeypatch.setattr(casbin_shadow, "casbin_decide", boom)
    assert s.resolve_space_context(a["space_id"], "alice").role == "admin"
    stats = casbin_shadow_stats()
    assert stats["error"] == 1 and stats["total"] == 0


def test_shadow_switch_off(store, monkeypatch):
    s, a, _b = store
    monkeypatch.setenv("JARVIS_CASBIN_SHADOW", "0")
    assert s.resolve_space_context(a["space_id"], "alice").role == "admin"
    with pytest.raises(IsolationError):
        s.resolve_space_context(a["space_id"], "mallory")
    stats = casbin_shadow_stats()
    assert stats["disabled"] == 2 and stats["total"] == 0


def test_membership_change_rebuilds_policy(store):
    """成员增删/改角色后影子 policy 随 membership 派生更新。"""
    s, a, _b = store
    with pytest.raises(IsolationError):
        s.resolve_space_context(a["space_id"], "dave")
    s.add_member(a["space_id"], "dave", "member", actor="boss")
    assert s.resolve_space_context(a["space_id"], "dave").role == "member"
    s.set_member_role(a["space_id"], "dave", "viewer", actor="boss")
    with pytest.raises(IsolationError):
        s.resolve_space_context(a["space_id"], "dave", ("member",))
    s.remove_member(a["space_id"], "dave", actor="boss")
    with pytest.raises(IsolationError):
        s.resolve_space_context(a["space_id"], "dave")
    stats = casbin_shadow_stats()
    assert stats["total"] == 4 and stats["match"] == 4
    assert stats["mismatch"] == 0
