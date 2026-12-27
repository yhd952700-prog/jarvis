"""approval-check 2026-12-27: center/gate presentation residual shapes."""
import json
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway.approvals_center import (
    _load_rules, _match_rule, approval_agent_id, approval_fingerprint,
    approval_space_id, build_router as center_router,
)
from src.gateway.gate_approvals import build_router as gate_router

S = {"api_key": "SECRET"}


def test_scope_identity_never_repr():
    assert "SECRET" not in approval_space_id({"space_id": S})
    assert "SECRET" not in approval_agent_id({"agent_id": S})
    assert approval_space_id({"space_id": "sp1"}) == "sp1"
    assert approval_agent_id({"proposer": "bot1"}) == "bot1"
    # garbage scope must not fingerprint-match a legit empty-scope rule
    legit = {"kind": "k", "operation": "op", "action_text": "a",
             "targets": [], "space_id": "", "agent_id": "", "amount": None}
    rule = dict(legit, rule_id="r1", fingerprint=approval_fingerprint(legit),
                amount_cap=None)
    garbage = dict(legit, space_id=S)
    assert _match_rule([rule], garbage) is None
    garbage2 = dict(legit, targets=[S])
    assert _match_rule([rule], garbage2) is None
    assert _match_rule([rule], legit) is not None


def test_load_rules_whitelist(tmp_path):
    p = tmp_path / "rules.json"
    p.write_text(json.dumps({"rules": [
        {"rule_id": S, "fingerprint": S, "extra": S},
        {"rule_id": "r1", "fingerprint": "f1", "api_key": "SECRET",
         "kind": "k", "space_id": "sp1", "agent_id": "bot1",
         "amount_cap": None, "targets": ["t1", S], "title": S},
        "junk",
    ]}), encoding="utf-8")
    rules = _load_rules(str(p))
    assert len(rules) == 1
    assert "SECRET" not in json.dumps(rules)
    assert rules[0]["targets"] == ["t1"]


def _gate_client(monkeypatch, req):
    import src.ai.probation as probation
    gate = SimpleNamespace(workflow=SimpleNamespace(
        pending=lambda: [req], status=lambda _id: "pending"))
    monkeypatch.setattr(probation, "get_default_gate", lambda: gate)
    store = SimpleNamespace(list_employees=lambda: [], load=lambda n: None)
    manager = SimpleNamespace(_store=lambda: store)
    app = FastAPI()
    app.include_router(gate_router(manager_factory=lambda: manager))
    return TestClient(app, raise_server_exceptions=False)


def test_gate_item_tampered_no_repr_no_crash(monkeypatch):
    req = SimpleNamespace(
        id="apr_1", requester=S, subject=S, action=S, risk_level=S,
        status=S, space_id=S, created_at="not-a-date")
    resp = _gate_client(monkeypatch, req).get("/v1/gate-approvals")
    assert resp.status_code == 200
    assert "SECRET" not in resp.text
    item = resp.json()["approvals"][0]
    assert item["created_at"] is None
    assert item["status"] == "pending"


def test_center_gate_pc_aggregation_tampered():
    req = SimpleNamespace(
        id="apr_1", requester=S, subject=S, action=S, risk_level=S,
        status=S, space_id=S, created_at="junk")
    gate = SimpleNamespace(workflow=SimpleNamespace(pending=lambda: [req]))
    pc = SimpleNamespace(list_approval_requests=lambda status=None: [
        {"request_id": S, "title": S, "action": S, "detail": S,
         "status": S, "agent_id": S, "category": S, "resource": S,
         "reserved": "false", "space_id": S, "expires_at": S,
         "created_at": S},
        "junk-row",
    ])
    app = FastAPI()
    app.include_router(center_router(gate_factory=lambda: gate,
                                     pc_factory=lambda: pc))
    resp = TestClient(app, raise_server_exceptions=False).get(
        "/v1/approvals-center")
    assert resp.status_code == 200
    assert "SECRET" not in resp.text
