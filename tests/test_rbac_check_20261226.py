"""RBAC check 2026-12-26 guards (docs/RBAC-CHECK-20261226.md)."""
import pytest

from src.common.rbac_value import (
    condition_holds, required_roles_or_none, scope_level_or_none,
    scope_or_none, scope_within_ceiling)
from src.kernels.security import (
    ABATCondition, AccessDecision, RBACRole, RBACRule, SecurityEngine)


def _engine():
    e = SecurityEngine()
    e.initialize()
    e._rbac_rules["research:read"] = RBACRule(
        id="r1", role=RBACRole.ADMIN, permission="research:read")
    e.set_principal_roles("alice", {RBACRole.ADMIN})
    return e


def test_authority_scope_and_condition():
    assert [scope_level_or_none(f"L{i}") for i in range(8)] == list(range(8))
    assert scope_or_none(" L1 ") is None and scope_or_none(["L1"]) is None
    assert scope_within_ceiling("L0", "L1") is True
    assert scope_within_ceiling("L7", "L1") is False
    assert scope_within_ceiling("L7", "bogus") is False
    assert condition_holds(None, "eq", None) is False
    assert condition_holds(None, "ne", "eng") is False
    assert condition_holds(True, "eq", 1) is False
    assert condition_holds(True, "gt", 0) is False
    assert condition_holds([9], "gt", 1) is False
    assert condition_holds("C", "gt", "B") is True
    assert condition_holds(0.9, "gt", 0.5) is True
    assert condition_holds("e", "in_set", "eng") is False
    assert condition_holds("eng", "in_set", ["eng"]) is True
    assert required_roles_or_none(None, ("owner", "member")) == ()
    assert required_roles_or_none("owner", ("owner", "member")) == ("owner",)
    assert required_roles_or_none(("bogus",), ("owner",)) is None
    assert required_roles_or_none({"owner": 1}, ("owner",)) is None


def test_scope_ceiling_ordered():
    e = _engine()
    e.set_principal_scope("alice", "L1")
    assert e.check_rbac("alice", "research:read", "L0") is AccessDecision.ALLOW
    assert e.check_rbac("alice", "research:read", "L1") is AccessDecision.ALLOW
    assert e.check_rbac("alice", "research:read", "L7") is AccessDecision.DENY


def test_abac_lifecycle_and_ceiling():
    e = _engine()
    e.set_principal_scope("alice", "L1")
    e.set_abac_rule("research:read", "dept", ABATCondition.EQUALS, "eng")
    e.set_principal_attributes("alice", {"dept": "eng"})
    assert e.check_abac("alice", "research:read", "L7") is AccessDecision.DENY
    e.pause()
    assert e.check_abac("alice", "research:read", "L1") is AccessDecision.DENY
    assert e.check_access("alice", "research:read", "L1") is AccessDecision.DENY


def test_garbage_inputs_never_crash_or_ride():
    e = _engine()
    assert e.check_access("alice", ["x"]) is AccessDecision.DENY
    got = e.decide_access(["a"], ["x"], scope=["L1"])
    assert got["decision"] == "deny"
    assert isinstance(got["principal_id"], str)
    assert isinstance(got["permission"], str)
    assert isinstance(got["scope"], str)
    assert e.audit_trail(since="2020") == []
    assert e.audit_trail(principal_id=["alice"]) == []
    e._principal_roles["bob"] = "administrator"
    assert e.revoke_rbac_role("bob", RBACRole.ADMIN) is False
    e._rbac_rules["x"] = RBACRule(
        id="r", role=RBACRole.ADMIN, permission="x", enabled="false")
    assert e.stats()["rbac_rules_enabled"] == 1  # only research:read


def test_abac_missing_and_garbage_values():
    e = _engine()
    e.set_abac_rule("research:read", "dept", ABATCondition.NOT_EQUALS, "sales")
    assert e.check_abac("alice", "research:read") is AccessDecision.DENY
    with pytest.raises(ValueError):
        e.set_abac_rule("research:read", "dept", ABATCondition.EQUALS,
                        {"nested": 1})
    e.set_principal_attributes("alice", {"dept": ["eng"]})
    assert e.check_abac("alice", "research:read") is AccessDecision.DENY


def test_casbin_required_and_cache_roles():
    from src.company_space.casbin_decision import (
        casbin_decide, decide_space_access, reset_decision_cache)
    roles = ("owner", "admin", "member", "viewer")
    m = [{"space_id": "s1", "principal_id": "alice", "role": "member"}]
    reset_decision_cache()
    assert casbin_decide(m, "s1", "alice", ("bogus",), roles) is False
    assert casbin_decide(m, "s1", "alice", ("owner",), roles) is False
    assert casbin_decide(m, ["s1"], "alice", None, roles) is False
    reset_decision_cache()
    assert casbin_decide(m, "s1", "alice", None, roles) is True
    # fingerprint must include roles: restricted role set must not
    # reuse the full-role enforcer from cache
    assert casbin_decide(m, "s1", "alice", None, ("owner",)) is False
    reset_decision_cache()

    class Store:
        def list_memberships(self, principal_id):
            return m
    assert decide_space_access(
        Store(), "s1", "alice", None, roles, "false") is False
    assert decide_space_access(
        Store(), "s1", "alice", None, roles, True) is True
    reset_decision_cache()


def test_orm_deleted_or_inactive_rbac_rows_do_not_grant():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from src.integrations.orm_models import (
        Base, RBACPermission, OrmRBACRole as OrmRole, RBACRolePermission,
        RBACUser, RBACUserRole)
    from src.integrations.storage import StorageManager
    eng = create_engine("sqlite://")
    Base.metadata.create_all(eng, tables=[
        RBACUser.__table__, OrmRole.__table__, RBACPermission.__table__,
        RBACUserRole.__table__, RBACRolePermission.__table__])
    s = sessionmaker(bind=eng)()
    s.add_all([
        RBACUser(id="u1", username="alice", email="a@x", is_active=True),
        RBACUser(id="u2", username="bob", email="b@x", is_active=False),
        OrmRole(id="r1", name="member"),
        OrmRole(id="r2", name="gone", is_deleted=True),
        RBACPermission(id="p1", name="read", resource="doc", action="read"),
        RBACUserRole(user_id="u1", role_id="r1"),
        RBACUserRole(user_id="u1", role_id="r2"),
        RBACUserRole(user_id="u2", role_id="r1"),
        RBACRolePermission(role_id="r1", permission_id="p1"),
        RBACRolePermission(role_id="r2", permission_id="p1"),
    ])
    s.commit()
    store = StorageManager(session=s)
    assert [r.name for r in store.get_user_roles("u1")] == ["member"]
    assert store.get_user_roles("u2") == []
    assert store.get_user_roles(["u1"]) == []
    assert [p.name for p in store.get_role_permissions("r1")] == ["read"]
    assert store.get_role_permissions("r2") == []
