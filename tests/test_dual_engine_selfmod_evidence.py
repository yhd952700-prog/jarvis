"""Dual-engine selfmod evidence core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.selfmod_evidence as contract

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def _doc(stage="copy"):
    from src.selfmod import build_evidence, diff_stat

    diff = "--- a/x\n+++ b/x\n@@ -1 +1 @@\n-a\n+b\n"
    return build_evidence(
        proposal_id="p-0001", stage=stage, result="PASS",
        edits=[{"path": "x", "content": "b\n"}], diff=diff,
        diff_stat=diff_stat(diff),
        gate_report={"gates": [
            {"id": f"G{i}", "status": "pass", "reason": "ok"}
            for i in range(15)], "summary": {}},
        test={"exit_code": 0},
        approvals={"test": {"approver": "jarvis"}},
        approver="jarvis",
    )


def test_validate_through_ts_core(ts_core):
    from src.selfmod.evidence import validate_evidence

    assert validate_evidence(_doc()) == {
        "ok": True, "problems": [], "checked_fields": 20}
    assert validate_evidence(None)["problems"] == ["证据件缺失或不是对象"]
    doc = _doc(stage="finalize")
    check = validate_evidence(doc)
    assert not check["ok"]
    assert any("promote" in p for p in check["problems"])
    doc = _doc()
    doc["diff"] += "+tamper\n"
    assert any("diff 哈希不符" in p
               for p in validate_evidence(doc)["problems"])
    doc = _doc()
    doc["approvals"] = "bogus"
    doc["stage"] = "finalize"
    with pytest.raises(AttributeError):
        validate_evidence(doc)


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.selfmod_evidence as contract
    from src.dual_engine.computer import SidecarUnavailableError
    from src.selfmod.evidence import validate_evidence

    class _Down:
        def call(self, *a, **k):
            raise SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    with pytest.raises(RuntimeError):
        validate_evidence(_doc())
