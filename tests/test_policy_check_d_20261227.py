"""policy-check-d guards: retention contract, authority mode,
gateway approval scope and audit-policy entry shapes fail closed."""
import json

import pytest


def test_retention_contract_shapes_fail_closed():
    from src.dual_engine.retention_policy import (
        RetentionPolicyClient,
        RetentionPolicyContractError,
        build_request,
        envelope_space_id,
        sidecar_transport,
        unwrap_response,
    )

    # container space never reprs into the envelope bucket
    assert envelope_space_id({"k": "SECRET"}) == "global_legacy"
    assert envelope_space_id("x" * 5000) == "global_legacy"
    assert envelope_space_id("space-1") == "space-1"
    # unhashable method / bare params / secret params
    with pytest.raises(RetentionPolicyContractError):
        build_request(["decide"], "global_legacy", {})
    with pytest.raises(RetentionPolicyContractError):
        build_request("decide", "global_legacy", "junk")
    req = build_request("decide", {"k": "SECRET"},
                        {"api_key": "SECRET", "mode": "x"})
    assert req["space_id"] == "global_legacy"
    assert "api_key" not in req["params"]
    assert "SECRET" not in json.dumps(req)
    # unwrap garbage never crashes / echoes
    for bad in ("junk", [], {"ok": False, "error": "junk"},
                {"ok": False, "error": {"name": ["x"],
                                        "message": {"k": "SECRET"}}}):
        with pytest.raises(RetentionPolicyContractError) as ei:
            unwrap_response(bad)
        assert "SECRET" not in str(ei.value)
    # transport exception text never echoes
    def boom(request):
        raise RuntimeError("SECRET transport")
    client = RetentionPolicyClient(boom)
    with pytest.raises(Exception) as ei:
        client.call("decide", "global_legacy", {})
    assert "SECRET" not in str(ei.value)
    # sidecar garbage outcome / container request shapes
    class Sidecar:
        def call(self, *a, **k):
            return "junk"
    transport = sidecar_transport(Sidecar())
    with pytest.raises(Exception):
        transport({"method": "decide", "space_id": "global_legacy",
                   "params": {}})
    with pytest.raises(Exception):
        transport({"method": ["decide"], "space_id": {"k": "SECRET"},
                   "params": "junk"})


def test_authority_mode_shapes_fail_closed(tmp_path, monkeypatch):
    path = tmp_path / "authority_mode.json"
    monkeypatch.setenv("JARVIS_AUTHORITY_MODE_FILE", str(path))
    from src.security import authority_mode as am

    assert am.parse_mode({"mode": "full"}) == "standard"
    assert am.parse_mode(["full"]) == "standard"
    assert am.parse_mode(" FULL ") == "full"
    # stored garbage keys / secret do not ride a rewrite
    path.write_text(json.dumps(
        {"mode": "full", "api_key": "SECRET", "junk": "x" * 100000}))
    assert am.stored_mode() == "full"
    am.set_stored_mode("standard", updated_by={"k": "SECRET2"})
    text = path.read_text()
    assert "SECRET" not in text and len(text) < 1000
    assert json.loads(text)["mode"] == "standard"
    # container mode write reads standard, never crashes
    am.set_stored_mode({"mode": "full"}, updated_by="alice\nforged")
    data = json.loads(path.read_text())
    assert data["mode"] == "standard"
    assert "\n" not in str(data.get("updated_by", ""))


def test_gateway_approval_scope_shapes(monkeypatch):
    import src.gateway.policy as gp

    class Ctx:
        is_root = "false"
    scope = gp._approval_read_scope(Ctx(), "alicebob", "subtree")
    assert scope["root_view"] is False
    assert scope["principals"] == ["alicebob"]
    scope = gp._approval_read_scope(None, [{"k": "SECRET"}, "alice"], ["x"])
    assert scope["principals"] == ["alice"]
    assert scope["mode"] == "all"
    assert "SECRET" not in json.dumps(scope)


def test_gateway_authority_owner_flag_only_true(monkeypatch):
    import src.gateway.policy as gp
    import src.gateway.auth as ga

    monkeypatch.setattr(ga, "_account_is_root",
                        lambda p: {"is_root": "false"})
    req = gp.AuthorityModeRequest(mode="full", confirm=True)
    with pytest.raises(Exception) as ei:
        gp.set_authority_mode(req, principal="mallory")
    assert getattr(ei.value, "status_code", None) == 403
    monkeypatch.setattr(ga, "_account_is_root", lambda p: "junk")
    with pytest.raises(Exception) as ei:
        gp.set_authority_mode(req, principal="mallory")
    assert getattr(ei.value, "status_code", None) == 403


def test_audit_policy_entry_hash_shapes():
    from datetime import datetime, timezone

    from src.security.audit_policy import AuditPolicyEntry

    base = dict(id="a1", timestamp=datetime.now(timezone.utc),
                event_type="rbac_check", principal_id="alice",
                scope="L1", result="allow", reason="r",
                correlation_id="c1", permission=None)
    for kw in (dict(hash_alg=["sha256"]),
               dict(hash_alg={"k": "SECRET"}),
               dict(hash_alg="md5"),
               dict(canon_version={"k": "SECRET"}),
               dict(canon_version="x" * 100000)):
        with pytest.raises(ValueError):
            AuditPolicyEntry(**base, **kw)
    entry = AuditPolicyEntry(**base)
    assert len(entry.compute_hash()) == 64
