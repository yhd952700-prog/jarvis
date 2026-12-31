"""permission-check 续批 2026-12-27: runtime gate residual shapes.

Registration: docs/PERMISSION-CHECK-20261227.md. Permission centre
body was judged 2026-12-26; this batch only covers the runtime
tool gate (map_tool/check_tool/claim wrappers) residual shapes.
"""
from src.permission_center import runtime_gate as rg


class _Fake:
    def reconcile_expired_claims(self):
        pass

    def evaluate(self, *a, **k):
        return {"reserved_boundary": True, "agent_exists": True,
                "permission_configured": False,
                "approval_configured": False, "allowed": True,
                "requires_approval": True,
                "approval_reason": "reserved"}

    def list_approval_requests(self, **k):
        return []

    def create_approval_request(self, **k):
        return {"request_id": "r1", "title": k.get("title")}

    def consume_approved_request(self, *a, **k):
        return None


def test_map_tool_judges_name_and_declared_operation():
    # Container tool name: no repr riding into operation, no secret.
    cat, act, op = rg.map_tool(["payment", "SECRETX"])
    assert "SECRETX" not in op and op == "call_tool"
    # Unbounded tool name reads as unknown, not a 100k operation.
    assert rg.map_tool("x" * 100000)[2] == "call_tool"
    # Declared operation hidden in a container still upgrades:
    # self-report may only upgrade, container shape is no downgrade.
    assert rg.map_tool(
        "read_file", args={"operation_type": ["payment"]})[2] == "payment"
    assert rg.map_tool(
        "read_file",
        args={"operation_type": {"op": "payment"}})[2] == "payment"
    # Garbage declared operation upgrades past read, never stays read.
    assert rg.map_tool(
        "read_file", args={"operation_type": 123})[2] != "read"
    assert rg.map_tool("read_file", args="payment")[2] == "payment"


def test_check_tool_flags_and_identity_are_strict():
    # peek="false" is not peek: the approval request is created.
    created = []

    class Fake(_Fake):
        def create_approval_request(self, **k):
            created.append(k)
            return {"request_id": "r1"}

    d = rg.check_tool("alice", "pay_invoice", service=Fake(),
                      peek="false")
    assert d["decision"] == "awaiting_approval" and d["peek"] is False
    assert created, "peek false-string must not suppress creation"
    # Container agent id never evaluates/allows, no repr actor.
    d = rg.check_tool(["alice", "SECRETX"], "read_file", service=_Fake())
    assert d["decision"] == "deny" and "SECRETX" not in str(d["reason"])


def test_check_tool_evaluation_shape_fail_closed():
    class AllowedFalse(_Fake):
        def evaluate(self, *a, **k):
            return {"reserved_boundary": False,
                    "agent_exists": True,
                    "permission_configured": True,
                    "approval_configured": True,
                    "allowed": "false", "requires_approval": False}

    assert rg.check_tool(
        "alice", "read_file", service=AllowedFalse())["decision"] == "deny"

    class Garbage(_Fake):
        def evaluate(self, *a, **k):
            return "garbage"

    assert rg.check_tool(
        "alice", "read_file", service=Garbage())["decision"] == "deny"

    class Boom(_Fake):
        def evaluate(self, *a, **k):
            raise RuntimeError("db SECRETX leak")

    d = rg.check_tool("alice", "read_file", service=Boom())
    assert d["decision"] == "deny" and "SECRETX" not in d["reason"]


def test_claim_wrappers_never_character_split(monkeypatch):
    seen = {}

    class Svc:
        def release_approval_claims(self, ids, agent_id=None, reason=""):
            seen["release"] = (ids, agent_id, reason)
            return ids

        def finalize_approval_claims(self, ids, agent_id=None):
            seen["finalize"] = ids
            return "false"

        def complete_approval_claims(self, ids, agent_id=None):
            seen["complete"] = ids
            return ids

    monkeypatch.setattr(rg, "get_gate_service", lambda: Svc())
    assert rg.release_claims("claim123") == ["claim123"]
    # finalize false-string result is not success.
    assert rg.finalize_claims("claim123") is False
    assert seen["finalize"] == ["claim123"]
    assert rg.complete_claims([["SECRETX"], "ok-1"]) == ["ok-1"]


def test_find_gate_request_skips_garbage_rows(monkeypatch):
    # Sparse tree has no sidecar for the iso-time judge; the gate
    # itself fail-closes on judge failure, so stub only expiry.
    monkeypatch.setattr(
        "src.common.expiry.iso_expired", lambda v: False)
    class Fake(_Fake):
        def list_approval_requests(self, **k):
            return ["garbage", {"category": ["SECRETX"]},
                    {"category": "filesystem", "action": "read",
                     "operation_type": "read", "request_id": "r9",
                     "expires_at": "2999-01-01T00:00:00+00:00"}]

    row = rg._find_gate_request(
        Fake(), "alice", "filesystem", "read", "read", "pending")
    assert row is not None and row["request_id"] == "r9"
