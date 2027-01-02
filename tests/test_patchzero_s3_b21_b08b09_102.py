"""Patch-zero shard 3: B21 remainder / B08 / B09 / 102-surface recount.

B21 remainder verdicts (each pinned behaviourally, not just documented):
1. pc approval_requests+approval_claims -- NOT merged into
   workflow_approvals: claim lease state machine + one-shot consume
   must stay atomic in one BEGIN IMMEDIATE transaction in the pc DB
   (split-ledger would break at-most-once). Load-bearing C.
2. pc agent_approvals/approval_policies -- per-agent policy *config*
   (PK upsert), not approval instances. Non-ledger.
3. kernels _sovereignty grants -- in-memory short-TTL capability
   credentials; persisting into the ledger would survive restart
   (fail-open). Non-ledger by design.
4. approvals_center_rules.json -- standing allow-always rules, not
   pending instances; a rule never appears as a decidable row and
   only matches same Space/agent/amount-cap fingerprints. Non-ledger.

B08: Pipecat duplicates the single voice authority -> C, not installed.
B09: age (pyrage) + restic pinned/bundled fail-closed -> A guarded;
formal_package_built stays honestly false until a real package build.

102 recount: docs/GOVERNANCE-102-SURFACE-RECOUNT-20261221.md is the
in-repo registration; this guard parses its table and arithmetic.
"""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NOW = "2026-12-21T00:00:00+00:00"


def _pc_store(tmp_path):
    from src.permission_center.store import PermissionCenterStore
    return PermissionCenterStore(str(tmp_path / "pc.db"))


def _approved_request(store, rid="req-1"):
    store.insert_request({
        "request_id": rid, "agent_id": "bot-1", "category": "fs",
        "action": "delete", "operation_type": "general",
        "title": "delete file", "created_at": NOW})
    assert store.decide_request(rid, "approved", "hughes", "", NOW)


# -- B21-1: pc claim atomic state machine (load-bearing C) -------------
def test_b21_pc_claim_lease_state_machine_atomic(tmp_path):
    store = _pc_store(tmp_path)
    _approved_request(store)
    claimed = store.claim_approved_request(
        "bot-1", "fs", "delete", "general", claim_id="claim-1", now=NOW)
    assert claimed is not None and claimed["claim_id"] == "claim-1"
    # Second claim of the same approval: refused (one-shot占位).
    assert store.claim_approved_request(
        "bot-1", "fs", "delete", "general", claim_id="claim-2",
        now=NOW) is None
    # Release restores the approval for reuse (crash compensation).
    assert store.release_claims(["claim-1"], now=NOW) == ["claim-1"]
    again = store.claim_approved_request(
        "bot-1", "fs", "delete", "general", claim_id="claim-3", now=NOW)
    assert again is not None
    # Finalize = execution started: at-most-once, never releasable,
    # repeat finalize refused, approval never restored.
    assert store.finalize_claims(["claim-3"], now=NOW) is True
    assert store.finalize_claims(["claim-3"], now=NOW) is False
    assert store.release_claims(["claim-3"], now=NOW) == []
    assert store.claim_approved_request(
        "bot-1", "fs", "delete", "general", claim_id="claim-4",
        now=NOW) is None
    # Claim + request live in the SAME pc DB (atomicity precondition);
    # no workflow ledger table is created in this DB.
    with sqlite3.connect(str(tmp_path / "pc.db")) as conn:
        tables = {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"approval_requests", "approval_claims"} <= tables
    assert "workflow_approvals" not in tables


def test_b21_pc_claim_fingerprint_binding(tmp_path):
    """批A不可消费B: fingerprint-bound approval only claims with the
    same fingerprint (semantic that has no workflow_approvals column
    equivalent without schema change)."""
    from src.permission_center.store import args_fingerprint
    store = _pc_store(tmp_path)
    fp = args_fingerprint({"path": "/a.txt"})
    store.insert_request({
        "request_id": "req-fp", "agent_id": "bot-1", "category": "fs",
        "action": "delete", "operation_type": "general",
        "title": "delete a", "created_at": NOW, "args_fingerprint": fp})
    assert store.decide_request("req-fp", "approved", "hughes", "", NOW)
    assert store.claim_approved_request(
        "bot-1", "fs", "delete", "general", claim_id="c-b", now=NOW,
        fingerprint=args_fingerprint({"path": "/b.txt"})) is None
    assert store.claim_approved_request(
        "bot-1", "fs", "delete", "general", claim_id="c-a", now=NOW,
        fingerprint=fp) is not None


# -- B21-2: agent approval policy config, not instances ----------------
def test_b21_agent_approval_policy_is_config_not_ledger(tmp_path):
    store = _pc_store(tmp_path)
    for mode in ("custom", "inherit_global"):
        store.upsert_agent_approval({
            "agent_id": "bot-1", "mode": mode, "policy_id": None,
            "policy_mode": "ask_risky" if mode == "custom" else None,
            "rules": {}, "granted_by": "hughes", "granted_at": NOW,
            "updated_at": NOW})
    # One config row overwritten in place; zero approval instances.
    assert store.get_agent_approval("bot-1")["mode"] == "inherit_global"
    assert store.list_requests() == []


# -- B21-3: sovereignty grants memory TTL, never persisted -------------
def test_b21_sovereignty_grants_memory_only_ttl_capped():
    from src.kernels import _sovereignty as sov
    assert isinstance(sov._grants, dict)
    assert 0 < sov.DEFAULT_GRANT_TTL_SECONDS <= sov.MAX_GRANT_TTL_SECONDS
    assert sov.MAX_GRANT_TTL_SECONDS <= 3600.0
    source = (ROOT / "src/kernels/_sovereignty.py").read_text("utf-8")
    # No persistence surface: a grant must die with the process
    # (restart = fail-closed re-approval), never enter any ledger DB.
    for token in ("sqlite3", "workflow_approvals", "open(", "Path("):
        assert token not in source, token


# -- B21-4: standing rules are not pending instances -------------------
def test_b21_standing_rules_match_scope_only_never_pending(tmp_path):
    from src.gateway.approvals_center import (
        _load_rules, _match_rule, _save_rules, approval_fingerprint)
    approval = {"kind": "workflow", "operation": "send",
                "action_text": "send report", "targets": ["a@x"],
                "space_id": "sp-1", "agent_id": "bot-1", "amount": 10}
    rule = {"rule_id": "rule-1", "space_id": "sp-1",
            "agent_id": "bot-1", "amount_cap": 10,
            "fingerprint": approval_fingerprint(approval)}
    path = str(tmp_path / "approvals_center_rules.json")
    _save_rules(path, [rule])
    loaded = _load_rules(path)
    assert [r["rule_id"] for r in loaded] == ["rule-1"]
    # Same scope matches; cross-Space / over-cap never match.
    assert _match_rule(loaded, approval)["rule_id"] == "rule-1"
    assert _match_rule(loaded, {**approval, "space_id": "sp-2"}) is None
    assert _match_rule(loaded, {**approval, "amount": 11}) is None
    assert _match_rule(loaded, {**approval, "agent_id": "bot-2"}) is None
    # Legacy rule without scope fields: fail-closed, never matches.
    legacy = {"rule_id": "old", "fingerprint": rule["fingerprint"]}
    assert _match_rule([legacy], approval) is None
    # Rules file holds rules only -- no pending/status instance shape.
    payload = json.loads(Path(path).read_text("utf-8"))
    assert set(payload) == {"version", "updated_at", "rules"}
    assert "status" not in payload["rules"][0]


# -- B08 / B09 status ----------------------------------------------------
def test_b08_pipecat_absent_voice_single_authority():
    for name in ("pyproject.toml", "requirements.txt"):
        assert "pipecat" not in (ROOT / name).read_text("utf-8").lower()
    for path in (ROOT / "src/voice").glob("*.py"):
        assert "pipecat" not in path.read_text("utf-8").lower(), path
    registry = (ROOT / "oss-registry.yaml").read_text("utf-8")
    idx = registry.index("name: pipecat-ai")
    assert 'used: "guarded"' in registry[idx:idx + 1200]  # batch21 preset


def test_b09_restic_age_guarded_formal_package_honest():
    import subprocess
    manifest = json.loads(subprocess.run(
        ["git", "show", "HEAD:packaging/restic-manifest.json"],
        cwd=ROOT, capture_output=True, text=True, check=True).stdout)
    assert manifest["version"] == "0.20.0"
    assert manifest["license"] == "BSD-2-Clause"
    assert manifest["bundling"]["status"] == "bundled"
    # Honest: mechanism bundled, formal package NOT yet built/verified.
    assert manifest["bundling"]["formal_package_built"] is False
    assert re.fullmatch(r"[0-9a-f]{64}",
                        manifest["archives"]["windows_amd64"]["sha256"])
    age_src = (ROOT / "src/backup/age_crypto.py").read_text("utf-8")
    assert "from pyrage import" in age_src  # age authority = pyrage


# -- 102-surface recount registration ------------------------------------
def test_102_recount_registration_arithmetic():
    doc = (ROOT / "docs/GOVERNANCE-102-SURFACE-RECOUNT-20261221.md"
           ).read_text("utf-8")
    rows = re.findall(r"^\| (B\d\d) \| ([ABC]) \|", doc, re.M)
    assert len(rows) == 13, rows  # the 13 former-B surfaces, each once
    assert len({r[0] for r in rows}) == 13
    moves = {"A": 0, "B": 0, "C": 0}
    for _, cls in rows:
        moves[cls] += 1
    # Start A55/B13/C34; former-B rows redistribute, total stays 102.
    a, b, c = 55 + moves["A"], moves["B"], 34 + moves["C"]
    assert a + b + c == 102
    assert f"A{a}/B{b}/C{c}=102" in doc
    # No fake zero: remaining B surfaces each carry a clearing condition.
    for surface, cls in rows:
        if cls == "B":
            line = next(l for l in doc.splitlines()
                        if l.startswith(f"| {surface} |"))
            assert "清除条件" in line, line
