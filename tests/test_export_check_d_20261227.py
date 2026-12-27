"""export-check-d guards: CSV formula injection + audit secret ride."""
from __future__ import annotations

import csv
import io
import json

import pytest

from src.ai import ops_console as ops
from src.security import audit_policy
from src.security.audit_policy import AuditKernel, AuditPolicyEventType, export_report


def test_ops_csv_formula_cells_neutralised():
    rows = [{"actor": "bot-a", "model": "=2+5", "key_id": "@SUM(1)",
             "session_id": "+x", "correlation_id": "-x",
             "route_grade": "\t=x", "created_at": "2026-01-01",
             "tokens_in": 1, "tokens_out": 2, "total_tokens": 3,
             "cost": 0.1, "pricing_status": "priced"}]
    out = ops.export_drilldown("csv", usage_rows=rows)
    data = list(csv.DictReader(io.StringIO(out["content"])))[0]
    assert data["model"] == "'=2+5"
    assert data["key_id"] == "'@SUM(1)"
    assert data["session_id"] == "'+x"
    assert data["correlation_id"] == "'-x"
    assert data["route_grade"] == "'\t=x"
    assert data["actor"] == "bot-a"


@pytest.fixture()
def fresh_kernel(monkeypatch):
    kernel = AuditKernel()
    monkeypatch.setattr(audit_policy, "_global_audit_kernel", kernel)
    kernel.log(
        AuditPolicyEventType.ACCESS_DECISION,
        principal_id="=alice", permission="@x", scope="+L1",
        result="-allow", reason="=cmd",
        metadata={"api_key": "SECRET123", "note": "ok"},
    )
    return kernel


def test_audit_csv_formula_cells_neutralised(fresh_kernel):
    rows = list(csv.DictReader(io.StringIO(export_report("csv"))))
    assert rows[0]["principal_id"] == "'=alice"
    assert rows[0]["permission"] == "'@x"
    assert rows[0]["scope"] == "'+L1"
    assert rows[0]["result"] == "'-allow"
    assert rows[0]["reason"] == "'=cmd"


def test_audit_json_metadata_secret_stripped(fresh_kernel):
    payload = json.loads(export_report("json"))
    assert "SECRET123" not in json.dumps(payload)
    assert payload[0]["metadata"] == {"note": "ok"}
