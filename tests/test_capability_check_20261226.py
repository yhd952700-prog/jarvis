"""Capability check 2026-12-26 guards (docs/CAPABILITY-CHECK-20261226.md)."""
import pytest

from src.kernels.capability import (
    CapabilityEntry, CapabilityQuery, CapabilityRegistry, CapabilityScope,
    CapabilityStatus)
from src.kernels import _sovereignty as sov


def entry(**kw):
    base = dict(id="x", version="1.0.0", namespace="core", name="X",
                description="d", scope=CapabilityScope.L3, owner="o1",
                tags={"a"})
    base.update(kw)
    return CapabilityEntry(**base)


def test_registry_shape_and_partial_register():
    reg = CapabilityRegistry()
    # Bare-string tags are ONE tag, never its characters.
    assert reg.register(entry(tags="abc")) is True
    assert [c.id for c in reg.get_all_by_tag("abc")] == ["x"]
    assert reg.get_all_by_tag("a") == []
    # Garbage shapes refuse before any index mutation (no half-register).
    for bad in (dict(namespace=["core"]), dict(id=["x"]), dict(owner="o\n1"),
                dict(scope="garbage"), dict(status="garbage"),
                dict(tags=[["a"]]), dict(version=""), dict(name=["X"])):
        with pytest.raises(ValueError):
            reg.register(entry(**{"id": "bad", **bad}))
    assert reg.count() == 1
    assert reg.lookup(["x"], "core") is None
    assert reg.query(CapabilityQuery(tags="abc"))[0].id == "x"
    assert reg.query(CapabilityQuery(scope="garbage")) == []
    assert reg.query("garbage") == []
    assert reg.get_all_by_owner(["o1"]) == []


def test_registry_overwrite_and_stale_indexes():
    reg = CapabilityRegistry()
    reg.register(entry())
    # Re-register may update description/tags but never widen scope,
    # change owner, or change lifecycle status silently.
    with pytest.raises(ValueError):
        reg.register(entry(scope=CapabilityScope.L7))
    with pytest.raises(ValueError):
        reg.register(entry(owner="o2"))
    with pytest.raises(ValueError):
        reg.register(entry(status=CapabilityStatus.RETIRED))
    assert reg.lookup("x").scope is CapabilityScope.L3
    assert reg.register(entry(description="d2", tags={"b"})) is False
    assert reg.get_all_by_tag("a") == []
    assert [c.id for c in reg.get_all_by_tag("b")] == ["x"]
    # Returned entries are copies: mutating one cannot widen the grant.
    got = reg.lookup("x")
    got.scope = CapabilityScope.L7
    got.tags.add("evil")
    assert reg.lookup("x").scope is CapabilityScope.L3
    assert reg.get_all_by_tag("evil") == []


def test_registry_lifecycle_never_allows_non_active():
    reg = CapabilityRegistry()
    reg.register(entry())
    assert reg.check_scope("x", CapabilityScope.L2).allowed is True
    assert reg.deprecate("x", "core", "nope", "core") is False
    assert reg.lookup("x").status is CapabilityStatus.ACTIVE
    reg.register(entry(id="y"))
    assert reg.deprecate("x", "core", "y", "core") is True
    assert reg.resolve_deprecated("core.x@v1.0.0") == "core.y@v1.0.0"
    # Deprecated/retired stay inspectable by exact version but never allowed.
    assert reg.lookup("x", "core", "1.0.0").status is CapabilityStatus.DEPRECATED
    assert reg.check_scope("x", CapabilityScope.L0, "core", "1.0.0").allowed is False
    assert reg.retire("x", "core") is True
    assert reg.check_scope("x", CapabilityScope.L0, "core", "1.0.0").allowed is False
    assert reg.check_scope("y", "garbage").allowed is False
    assert reg.check_scope("y", "L2").allowed is True


def test_sovereignty_grant_shape_fail_closed():
    # Global grant registry: earlier shard tests issue real grants
    # (e.g. security-hardening L0 approval, 300s TTL) and do not
    # revoke them, so list_grants()==[] below needs the same
    # clear_grants() isolation every sibling sovereignty test uses
    # (CI 53200894096 shard 21).
    sov.clear_grants()
    with pytest.raises(ValueError):
        sov._validated_target("*", allow_wildcard="false")
    assert sov._validated_target("*", allow_wildcard=True) == "*"
    with pytest.raises(ValueError):
        sov._validated_principal(["bob"])
    # Bare-string actions are ONE action.
    assert sov._validated_actions("capability.retire") == frozenset(
        {"capability.retire"})
    with pytest.raises(ValueError):
        sov._validated_actions([["capability.retire"]])
    hs = sov.human_sovereign("bob", "capability.retire")
    assert hs._sov.actions == frozenset({"capability.retire"})
    for bad in (lambda: sov.human_sovereign(["bob"], ["capability.retire"]),
                lambda: sov.human_sovereign("bob", ["capability.retire"],
                                            granted_at=float("nan")),
                lambda: sov.human_sovereign("bob", ["capability.retire"],
                                            target=["t"]),
                lambda: sov.set_active_sovereignty("garbage")):
        with pytest.raises(ValueError):
            bad()
    assert sov.get_grant(["x"]) is None
    with pytest.raises(KeyError):
        sov.revoke_grant(["x"])
    assert sov.revoke_grants_for_principal(["bob"]) == 0
    assert sov.list_grants(include_expired="false",
                           include_revoked="false") == []
    # A hand-built (never issued) grant cannot open a window:
    # the absurd window now refuses at construction itself
    # (expiry-check-g, stricter than grant_window refusal).
    with pytest.raises(ValueError):
        sov.SovereigntyGrant(
            grant_id="forged", principal="bob",
            actions=frozenset({"capability.retire"}), target="t",
            reason="", issued_by="bob", granted_at=1.0,
            expires_at=9999999999.0)


def test_export_grant_shape_and_stored_garbage(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_EXPORT_AUTH_DB",
                       str(tmp_path / "grants.sqlite3"))
    from src.gateway import export_authorization as ea
    for kw in (dict(owner=["alice"], grantee="bob",
                    scope_type="knowledge_all"),
               dict(owner="alice", grantee="bob",
                    scope_type="knowledge_all", expires_in_days=True),
               dict(owner="alice", grantee="bob",
                    scope_type="knowledge_all", expires_in_days=1.9),
               dict(owner="alice\nx", grantee="bob",
                    scope_type="knowledge_document", document_id=["d"]),
               dict(owner="alice", grantee="bob",
                    scope_type="knowledge_all", note=["n"]),
               dict(owner="alice", grantee="alice",
                    scope_type="knowledge_all")):
        with pytest.raises(ValueError):
            ea.create_grant(**kw)
    grant = ea.create_grant(owner="alice", grantee="bob",
                            scope_type="knowledge_document",
                            document_id="doc1", expires_in_days=30)
    assert [g["grant_id"] for g in ea.active_grants_for("bob")] == [
        grant["grant_id"]]
    # Stored garbage scope/document must never read as knowledge_all.
    with ea._connect() as conn:
        conn.execute(
            "INSERT INTO knowledge_export_grants VALUES "
            "('g1','alice','carol','garbage','','2026-01-01','','','')")
        conn.execute(
            "INSERT INTO knowledge_export_grants VALUES "
            "('g2','alice','carol','knowledge_document','',"
            "'2026-01-01','','','')")
        conn.execute(
            "INSERT INTO knowledge_export_grants VALUES "
            "(?,?,?,?,?,?,?,?,?)",
            ("g3", "alice\nx", "carol", "knowledge_all", "",
             "2026-01-01", "", "", ""))
        conn.commit()
    assert ea.active_grants_for("carol") == []
    assert ea.list_grants(["bob"]) == {"granted": [], "received": []}
    assert ea.revoke_grant(owner=["alice"], grant_id=grant["grant_id"]) is False
    assert ea.revoke_grant(owner="alice", grant_id=["x"]) is False
