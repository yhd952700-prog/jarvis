"""Casbin 正式判定（2026-12-17 切换）：Casbin 定版、回滚 flag、
缺包/异常 fail-closed、root/chief 例外逐字不变、全矩阵负向、性能抽测。

单一权威仍是 space_memberships：policy 由 membership 行派生、
不双写；本文件同时验证成员增删/改角色后判定立即随之变化。
"""
import itertools
import logging
import statistics
import sys
import time

import pytest
from fastapi import HTTPException

from src.company_space import (CompanySpaceStore, IsolationError,
                               _reset_company_space_store,
                               casbin_enforce_enabled,
                               casbin_shadow_divergences,
                               casbin_shadow_stats,
                               get_company_space_store)
from src.company_space import casbin_shadow
from src.gateway.account_context import AccountContext
from src.gateway.space_guard import require_space_context
from src.kernels.identity import _accounts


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


def test_enforce_is_default(store):
    s, a, _b = store
    assert casbin_enforce_enabled() is True
    assert s.resolve_space_context(a["space_id"], "alice").role == "admin"
    stats = casbin_shadow_stats()
    assert stats["enforced"] is True
    assert stats["total"] == 1 and stats["match"] == 1


def test_full_matrix_negative_and_positive(store):
    """全矩阵：principal x space x required_roles，结果逐格等于
    membership 语义期望表（负向格一律 IsolationError），且与旧
    直判零差异（影子差异日志保留并证明一致）。"""
    s, a, b = store
    membership = {(a["space_id"], "boss"): "owner",
                  (b["space_id"], "other"): "owner",
                  (a["space_id"], "alice"): "admin",
                  (b["space_id"], "alice"): "viewer",
                  (a["space_id"], "carol"): "viewer"}
    principals = ["boss", "other", "alice", "carol", "mallory", "",
                  "jarvis", " alice ", "ALICE"]
    spaces = [a["space_id"], b["space_id"], "sp-nope", "",
              " " + a["space_id"] + " "]
    required_options = [None, (), ("owner",), ("owner", "admin"),
                        ("member",), ("viewer",), ("superuser",),
                        ("owner", "admin", "member", "viewer")]
    cases = allows = denies = 0
    for principal, space_id, required in itertools.product(
            principals, spaces, required_options):
        cases += 1
        role = membership.get((space_id.strip(), principal.strip()))
        expect_allow = role is not None and (
            not required or role in required)
        if expect_allow:
            allows += 1
            ctx = s.resolve_space_context(space_id, principal, required)
            assert ctx.role == role
            assert ctx.space_id == space_id.strip()
        else:
            denies += 1
            with pytest.raises(IsolationError):
                s.resolve_space_context(space_id, principal, required)
    assert cases == 9 * 5 * 8 == 360
    assert allows > 0 and denies > allows  # 负向格占多数且全拒
    stats = casbin_shadow_stats()
    assert stats["total"] == cases and stats["mismatch"] == 0
    assert stats["error"] == 0 and stats["agreement_rate"] == 1.0
    assert casbin_shadow_divergences() == []


def test_casbin_result_governs_both_directions(store, monkeypatch, caplog):
    """注入 Casbin 反判：正式判定双判取交集（P1 收紧）——任一路
    拒绝即拒绝，Casbin 放行不得越过 membership 角色上限；
    差异进日志与可查记录。"""
    s, a, _b = store
    real_decide = casbin_shadow.casbin_decide
    monkeypatch.setattr(
        casbin_shadow, "casbin_decide",
        lambda *args, **kwargs: not real_decide(*args, **kwargs))
    with caplog.at_level(logging.WARNING, logger="jarvis.casbin_shadow"):
        # Casbin 拒 -> 成员也被拒（旧直判本会放行）。
        with pytest.raises(IsolationError):
            s.resolve_space_context(a["space_id"], "alice")
        # Casbin 放行但角色不足（旧直判拒）-> 交集仍拒，
        # 绝不借 Casbin 异常放行越过 membership 角色上限。
        with pytest.raises(IsolationError):
            s.resolve_space_context(a["space_id"], "alice", ("owner",))
        # Casbin 放行但无 membership 行 -> fail-closed 仍拒
        # （无 role 可构造上下文，绝不凭空放行）。
        with pytest.raises(IsolationError):
            s.resolve_space_context(a["space_id"], "mallory")
    stats = casbin_shadow_stats()
    assert stats["total"] == 3 and stats["mismatch"] == 3
    divergences = casbin_shadow_divergences()
    assert divergences[0]["authoritative"] is False
    assert divergences[0]["shadow"] is True
    assert divergences[0]["enforced"] is True
    assert divergences[0]["casbin"] is False
    assert divergences[0]["legacy"] is True
    assert "casbin shadow divergence" in caplog.text


def test_enforce_error_fails_closed(store, monkeypatch):
    """判定异常：连 owner 也拒，绝不 fail-open/退回旧判定。"""
    s, a, _b = store

    def boom(*args, **kwargs):
        raise RuntimeError("casbin exploded")

    monkeypatch.setattr(casbin_shadow, "casbin_decide", boom)
    with pytest.raises(IsolationError) as ei:
        s.resolve_space_context(a["space_id"], "boss")
    assert "unavailable" in str(ei.value)
    with pytest.raises(IsolationError):
        s.resolve_space_context(a["space_id"], "mallory")
    stats = casbin_shadow_stats()
    assert stats["error"] == 2 and stats["total"] == 0


def test_missing_package_fails_closed(store, monkeypatch):
    """缺包（pycasbin 未装）：正式判定一律拒绝并计数 unavailable。"""
    s, a, _b = store
    monkeypatch.setitem(sys.modules, "casbin", None)
    with pytest.raises(IsolationError) as ei:
        s.resolve_space_context(a["space_id"], "boss")
    assert "unavailable" in str(ei.value)
    stats = casbin_shadow_stats()
    assert stats["unavailable"] == 1 and stats["total"] == 0


def test_rollback_flag_restores_legacy_and_shadow(store, monkeypatch):
    """JARVIS_CASBIN_ENFORCE=0：旧直判定版，Casbin 退回影子；
    影子反判/异常/缺包都不改变旧结果（旧语义逐字保留）。"""
    s, a, _b = store
    monkeypatch.setenv("JARVIS_CASBIN_ENFORCE", "0")
    assert casbin_enforce_enabled() is False
    real_decide = casbin_shadow.casbin_decide
    monkeypatch.setattr(
        casbin_shadow, "casbin_decide",
        lambda *args, **kwargs: not real_decide(*args, **kwargs))
    assert s.resolve_space_context(a["space_id"], "alice").role == "admin"
    with pytest.raises(IsolationError):
        s.resolve_space_context(a["space_id"], "mallory")

    def boom(*args, **kwargs):
        raise RuntimeError("shadow exploded")

    monkeypatch.setattr(casbin_shadow, "casbin_decide", boom)
    assert s.resolve_space_context(a["space_id"], "alice").role == "admin"
    monkeypatch.setattr(casbin_shadow, "casbin_decide", real_decide)
    casbin_shadow._enforcer_cache.clear()  # 缓存命中不重 import
    monkeypatch.setitem(sys.modules, "casbin", None)
    assert s.resolve_space_context(a["space_id"], "alice").role == "admin"
    stats = casbin_shadow_stats()
    assert stats["enforced"] is False
    assert stats["mismatch"] == 2 and stats["error"] == 1
    assert stats["unavailable"] == 1


def test_unrecognized_enforce_value_stays_enforced(store, monkeypatch):
    """flag 打错字绝不静默回滚：按正式判定处理。"""
    s, a, _b = store
    monkeypatch.setenv("JARVIS_CASBIN_ENFORCE", "flase")
    assert casbin_enforce_enabled() is True
    assert s.resolve_space_context(a["space_id"], "alice").role == "admin"
    with pytest.raises(IsolationError):
        s.resolve_space_context(a["space_id"], "mallory")


def test_shadow_switch_off_keeps_enforcement(store, monkeypatch):
    """JARVIS_CASBIN_SHADOW=0 只关对比记录，正式判定照常。"""
    s, a, _b = store
    monkeypatch.setenv("JARVIS_CASBIN_SHADOW", "0")
    assert s.resolve_space_context(a["space_id"], "alice").role == "admin"
    with pytest.raises(IsolationError):
        s.resolve_space_context(a["space_id"], "mallory")
    stats = casbin_shadow_stats()
    assert stats["disabled"] == 2 and stats["total"] == 0
    assert stats["enforced"] is True


def test_membership_change_updates_decision_immediately(store):
    """policy 由 space_memberships 派生不双写：增删/改角色后
    正式判定立即随之变化，无需同步任何 policy 表。"""
    s, a, _b = store
    with pytest.raises(IsolationError):
        s.resolve_space_context(a["space_id"], "dave")
    s.add_member(a["space_id"], "dave", "member", actor="boss")
    assert s.resolve_space_context(a["space_id"], "dave").role == "member"
    s.set_member_role(a["space_id"], "dave", "viewer", actor="boss")
    with pytest.raises(IsolationError):
        s.resolve_space_context(a["space_id"], "dave", ("member",))
    assert s.resolve_space_context(
        a["space_id"], "dave", ("viewer",)).role == "viewer"
    s.remove_member(a["space_id"], "dave", actor="boss")
    with pytest.raises(IsolationError):
        s.resolve_space_context(a["space_id"], "dave")
    stats = casbin_shadow_stats()
    assert stats["mismatch"] == 0


def test_chief_jarvis_exception_unchanged(store):
    """chief（jarvis 本体）例外逐字不变：本体不因正式判定获得
    membership 放行；归属全部空间、假 Space 仍拒、不可绑单 Space。"""
    s, a, _b = store
    with pytest.raises(IsolationError):
        s.resolve_space_context(a["space_id"], "jarvis")
    assert s.assert_bot_in_space(
        "jarvis", a["space_id"])["space_id"] == a["space_id"]
    with pytest.raises(IsolationError):
        s.assert_bot_in_space("jarvis", "sp-nope")
    with pytest.raises(IsolationError):
        s.bind_bot("jarvis", a["company_id"])


def _ctx(principal, subtree, root=False):
    node = _accounts.AccountNode(
        principal=principal, parent_id=None if root else "boss",
        depth=0 if root else 1, root_id="boss")
    return AccountContext(principal=principal, node=node,
                          subtree=tuple(subtree))


@pytest.fixture()
def gateway_env(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB",
                       str(tmp_path / "company_space.db"))
    monkeypatch.delenv("JARVIS_CASBIN_ENFORCE", raising=False)
    casbin_shadow.reset_shadow_state()
    _reset_company_space_store()
    store = get_company_space_store()
    a = store.create_company("公司A", "alice")
    b = store.create_company("公司B", "bob")
    store.add_member(a["space_id"], "carol", "viewer", actor="alice")
    yield store, a, b
    _reset_company_space_store()
    casbin_shadow.reset_shadow_state()


def test_root_exception_unchanged_under_enforcement(gateway_env):
    """root 例外逐字不变：root 子树可见 Space 得 owner 等效；
    非 root 祖先/跨 Space 仍中性 404；成员角色不足仍 403。"""
    _store, a, b = gateway_env
    boss = _ctx("boss", ["boss", "alice", "bob"], root=True)
    assert require_space_context(boss, a["space_id"]).role == "owner"
    assert require_space_context(
        boss, b["space_id"], ("owner",)).role == "owner"
    mgr = _ctx("manager", ["manager", "alice"])
    with pytest.raises(HTTPException) as ei:
        require_space_context(mgr, a["space_id"])
    assert ei.value.status_code == 404
    carol = _ctx("carol", ["carol"])
    assert require_space_context(carol, a["space_id"]).role == "viewer"
    with pytest.raises(HTTPException) as ei:
        require_space_context(carol, a["space_id"], ("owner", "admin"))
    assert ei.value.status_code == 403
    with pytest.raises(HTTPException) as ei:
        require_space_context(carol, b["space_id"])
    assert ei.value.status_code == 404


def test_root_exception_survives_casbin_outage(gateway_env, monkeypatch):
    """Casbin 故障 fail-closed 后，root 例外仍按现行语义走
    （IsolationError -> root 子树可见 owner 等效）；非 root 成员
    则被拒（403/404），绝不 fail-open。"""
    _store, a, _b = gateway_env

    def boom(*args, **kwargs):
        raise RuntimeError("casbin exploded")

    monkeypatch.setattr(casbin_shadow, "casbin_decide", boom)
    boss = _ctx("boss", ["boss", "alice"], root=True)
    assert require_space_context(boss, a["space_id"]).role == "owner"
    carol = _ctx("carol", ["carol"])
    with pytest.raises(HTTPException) as ei:
        require_space_context(carol, a["space_id"])
    assert ei.value.status_code == 403  # 已知成员、判定不可用 -> 拒


def test_decision_performance_spot_check(store):
    """性能抽测：热缓存下正式判定（含 membership 查询+指纹+
    Casbin enforce+对比记录）均值与 p95 均远低于 5ms。"""
    s, a, _b = store
    for i in range(50):
        s.add_member(a["space_id"], f"user{i}", "member", actor="boss")
    s.resolve_space_context(a["space_id"], "user0")  # 预热缓存
    times = []
    for _ in range(500):
        t0 = time.perf_counter()
        s.resolve_space_context(a["space_id"], "user7",
                                ("member", "admin"))
        times.append((time.perf_counter() - t0) * 1000)
    times.sort()
    mean_ms = statistics.mean(times)
    p95_ms = times[int(len(times) * 0.95)]
    assert mean_ms < 5.0, f"mean {mean_ms:.3f}ms"
    assert p95_ms < 5.0, f"p95 {p95_ms:.3f}ms"


def test_role_prefixed_principal_cannot_bypass_role_gate(store):
    """全量审计 F1:principal_id 字面 "role:owner" 不得与角色主体碰撞。"""
    s, a, _b = store
    # P1 收紧：role: 保留名加成员直接拒绝落库
    with pytest.raises(ValueError):
        s.add_member(a["space_id"], "role:owner", "viewer", actor="boss")
    # 存量直插行（修复前已存在）靠 principal: 前缀+交集兜底不越权
    import sqlite3, time as _time
    conn = sqlite3.connect(s.db_path)
    conn.execute("INSERT INTO space_memberships VALUES(?,?,?,?)",
                 (a["space_id"], "role:owner", "viewer", _time.time()))
    conn.commit(); conn.close()
    with pytest.raises(Exception):
        s.resolve_space_context(a["space_id"], "role:owner", ("owner",))
    # 其 viewer 角色本身仍正常放行
    ctx = s.resolve_space_context(a["space_id"], "role:owner", ("viewer",))
    assert ctx.role == "viewer"
