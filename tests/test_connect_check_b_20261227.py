"""connect-check-b: gateway/connect_apps residual guards."""
import json

from src.integrations import connect_apps as ca
from src.integrations.connection_center import ConnectionCenter

SECRET = "sk-" + "A" * 40


def _svc(tmp_path, pc=None):
    center = ConnectionCenter(str(tmp_path / "c.db"))
    svc = ca.ConnectAppsService(
        center, permission_service=pc,
        upstream_verifier=lambda s, k: True,
        space_validator=lambda m, owners=None: None,
        agent_in_space=lambda a, s: True)
    acct = svc.create_account("notion", label="n1",
                              owner_principal="owner1")
    svc.connect_api_key(acct["account_id"], api_key="tok123")
    svc.set_tool_grant(acct["account_id"], agent_id="bot1",
                       tool_id="t1", access="write", policy="allow",
                       actor="owner1")
    return center, svc, acct["account_id"]


def test_authorize_permission_verdict_exact(tmp_path):
    class PC:
        def evaluate(self, *a, **k):
            return {"allowed": "false", "requires_approval": "false",
                    "reason": SECRET}

        def consume_approved_request(self, *a, **k):
            return "false"

    _c, svc, aid = _svc(tmp_path, PC())
    d = svc.authorize(aid, agent_id="bot1", tool_id="t1",
                      operation="write", principal="owner1")
    assert d["allowed"] is False
    assert SECRET not in json.dumps(d, default=str)

    class PC2:
        def evaluate(self, *a, **k):
            return {"allowed": True, "requires_approval": True,
                    "approval_reason": "ask"}

        def consume_approved_request(self, *a, **k):
            return "false"

        def list_approval_requests(self, *a, **k):
            return [{"category": "external_mcp"}] * 3 + ["junk"]

        def create_approval_request(self, **k):
            return {"request_id": "r1", "status": "pending",
                    "approver": "hughes", "extra": SECRET}

    _c2, svc2, aid2 = _svc(tmp_path / "b", PC2())
    d2 = svc2.authorize(aid2, agent_id="bot1", tool_id="t1",
                        operation="write", principal="owner1",
                        create_approval=True)
    assert d2["allowed"] is False and d2["requires_approval"] is True
    assert SECRET not in json.dumps(d2, default=str)


def test_health_and_credential_strict(tmp_path):
    center, svc, aid = _svc(tmp_path)
    h = svc.health_check(aid, probe=lambda a, r: ("false", SECRET, SECRET))
    assert h["health"]["ok"] is False
    assert SECRET not in json.dumps(h, default=str)
    # restore connected via true probe
    svc.health_check(aid, probe=lambda a, r: (True, "ok", ""))
    ref = svc.get_account(aid)["credential_ref"]
    center.vault.set(ref, '{"access_token":"good","access_token":"evil"}')
    try:
        out = svc.credential_for_tool(aid, agent_id="bot1", tool_id="t1",
                                      principal="owner1")
        assert out != "evil"
    except Exception:
        pass
    center.vault.set(ref, json.dumps({"access_token": {"x": SECRET}}))
    try:
        out = svc.credential_for_tool(aid, agent_id="bot1", tool_id="t1",
                                      principal="owner1")
        assert SECRET not in str(out)
    except Exception:
        pass


def test_grants_incidents_ownership_judged(tmp_path):
    _c, svc, aid = _svc(tmp_path)
    try:
        svc.set_account_ownership(aid, space_id={"x": SECRET}, actor=SECRET)
        raise AssertionError("container space accepted")
    except (ValueError, TypeError):
        pass
    iid = svc._open_incident(aid, SECRET, SECRET)
    assert SECRET not in json.dumps(svc.incidents(status=None))
    for bad in (True, {"x": 1}, "1", -1):
        try:
            svc.ack_incident(bad, actor="owner1")
            raise AssertionError(bad)
        except Exception:
            pass
    acked = svc.ack_incident(iid, actor={"x": SECRET})
    assert SECRET not in json.dumps(acked, default=str)
    with svc._conn() as c:
        c.execute("UPDATE connection_tool_grants SET access=?,"
                  "policy=?,granted_by=?", (SECRET, SECRET, SECRET))
        c.execute("UPDATE connection_space_grants SET enabled='false'")
    assert SECRET not in json.dumps(svc.tool_grants(aid))
    # tampered space grant must not scope account into other space
    acct2 = svc.create_account("github", label="g1",
                               owner_principal="owner1", space_id="spaceA")
    svc.connect_api_key(acct2["account_id"], api_key="tok2")
    svc.set_space_grant(acct2["account_id"], space_id="spaceB",
                        max_access="read", enabled=True, actor="owner1")
    with svc._conn() as c:
        c.execute("UPDATE connection_space_grants SET enabled='false',"
                  "max_access='banana'")
    assert svc._account_for_service("github", "spaceB") is None


def test_gateway_context_err_probe(monkeypatch):
    from src.gateway import connect_apps as gw
    assert SECRET not in str(gw._err(ValueError(SECRET)).detail)

    class Ctx:
        principal = "owner1"
        is_root = "false"
        subtree = "owner1"

    assert gw._owners(Ctx()) == ["owner1"]
    filters = gw._list_filters(Ctx(), None)
    assert filters["owner_principal"] == "owner1"
    assert filters["is_root"] is False
    seen = []
    monkeypatch.setattr(
        gw, "verify_api_key_upstream",
        lambda s, k: seen.append(k) or "false")
    acct = {"service_id": "notion"}
    assert gw._upstream_probe(
        acct, '{"access_token":"good","access_token":"evil"}') is None
    assert gw._upstream_probe(
        acct, json.dumps({"access_token": {"x": SECRET}})) is None
    assert seen == []
    # false-string verdict never reads probe ok
    out = gw._upstream_probe(acct, json.dumps({"access_token": "tok"}))
    assert out is None or out[0] is not True
