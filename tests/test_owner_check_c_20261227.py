"""owner-check-c guards: owner gateway residual shapes fail-closed."""
from types import SimpleNamespace as NS

import pytest
from fastapi import HTTPException

SECRET = {"secret": "sk-live-owner-c"}


def _ctx(**kw):
    base = dict(principal="root", subtree=("root", "alice"),
                standalone=False, is_root=True)
    base.update(kw)
    return NS(**base)


def test_require_owner_only_true_flag(monkeypatch):
    from src.gateway import owner
    monkeypatch.setattr(owner, "get_identity_manager",
                        lambda: NS(record_event=lambda **kw: True))
    assert owner.require_owner(_ctx()).principal == "root"
    for bad in ("false", 1, SECRET, None):
        with pytest.raises(HTTPException) as exc:
            owner.require_owner(_ctx(is_root=bad, principal=SECRET))
        assert exc.value.status_code == 403


def test_origin_judged_no_ride_no_crash():
    from src.gateway.owner import describe_owner_origin
    mgr = NS(account_nodes=lambda: {"x": 1},
             account_root=lambda: NS(principal=SECRET, source=SECRET,
                                     created_at=SECRET),
             describe_identity_namespaces=lambda: {
                 "account_warnings": "warn-secret"})
    out = describe_owner_origin(mgr)
    assert "sk-live" not in repr(out)
    assert out["migration_notes"] == []
    mgr2 = NS(account_nodes=lambda: "abc",
              account_root=lambda: NS(principal="root", source="migration",
                                      created_at="2026-01-01"),
              describe_identity_namespaces=lambda: {
                  "account_warnings": [SECRET, "ok"] * 3000})
    out2 = describe_owner_origin(mgr2)
    assert out2["origin"] == "legacy_migration"
    assert len(out2["migration_notes"]) <= 50
    assert "sk-live" not in repr(out2)
    mgr3 = NS(account_nodes=lambda: None, account_root=lambda: "rootstr",
              describe_identity_namespaces=lambda: "x")
    assert describe_owner_origin(mgr3)["origin"] == "none"


def test_member_entry_judged():
    from src.gateway.owner import _member_entry
    from src.kernels.identity._accounts import public_member
    node = NS(principal=SECRET, permissions="admin", status=SECRET,
              created_at=SECRET, is_root="false")
    out = _member_entry(node)
    assert out["is_owner"] is False
    assert out["permissions"] == []
    assert "sk-live" not in repr(out)
    out2 = public_member(NS(principal="alice", permissions=[SECRET, "read:x"],
                            status="active", created_at="2026"))
    assert out2["permissions"] == ["read:x"]


def test_overview_and_me_judged(monkeypatch):
    from src.gateway import owner
    import src.gateway.account_usage as usage_mod
    nodes = {"a": NS(principal=SECRET, permissions=frozenset(), status=SECRET,
                     created_at="", is_root=False),
             "b": NS(principal="bob", permissions=frozenset(),
                     status="active", created_at="", is_root=False)}
    monkeypatch.setattr(owner, "get_identity_manager", lambda: NS(
        account_nodes=lambda: nodes, account_root=lambda: nodes["b"],
        describe_identity_namespaces=lambda: {}))
    monkeypatch.setattr(owner, "_goals_snapshot", lambda c: [])
    monkeypatch.setattr(owner, "_audit_count", lambda p: 0)
    monkeypatch.setattr(owner, "_audit_owner", lambda *a: True)
    monkeypatch.setattr(usage_mod, "usage_summary",
                        lambda *a, **kw: {"api_key": "sk-live-owner-c",
                                           "total": 3})
    out = owner.owner_overview(_ctx())
    assert out["members"]["total"] == 2
    assert "sk-live" not in repr(out)
    me = owner.owner_me(_ctx(principal=SECRET, subtree="alicebob",
                             standalone="false"))
    assert me["standalone"] is False
    assert me["member_count"] == 0
    assert "sk-live" not in repr(me)


def test_audit_subtree_not_substring_and_rows_judged(monkeypatch):
    from src.gateway import owner
    import src.gateway.audit as audit_mod
    monkeypatch.setattr(audit_mod, "_read_events", lambda **kw: [
        {"principal_id": SECRET, "api_key": "sk-live-owner-c"},
        "badrow", {"principal_id": "alice"}])
    with pytest.raises(HTTPException) as exc:
        owner.owner_audit(principal="alice", action=None, outcome=None,
                          limit=100, reverse=True,
                          context=_ctx(subtree="alicebob"))
    assert exc.value.status_code == 404
    out = owner.owner_audit(principal="alice", action=SECRET, outcome=None,
                            limit="bad", reverse="false", context=_ctx())
    assert out["count"] == 2
    assert "sk-live" not in repr(out)
    assert out["read_scope"]["principals"] == ["alice"]


def test_audit_owner_no_fake_success_no_ride(monkeypatch):
    from src.gateway import owner
    seen = {}
    def record(**kw):
        seen.update(kw)
        return "false"
    monkeypatch.setattr(owner, "get_identity_manager",
                        lambda: NS(record_event=record))
    assert owner._audit_owner("owner.x", SECRET, SECRET, "allowed",
                              {"api_key": "sk-live-owner-c"}) is False
    assert "sk-live" not in repr(seen)
    assert owner._audit_count("alice") == 0
    assert owner._audit_count([SECRET]) == 0
