"""dedup-check-k: same-name groups next batch, canonical names unique."""
import pathlib, re
ROOT = pathlib.Path(__file__).resolve().parents[1]
def defs(name):
    out = []
    for p in (ROOT / "src").rglob("*.py"):
        if re.search(rf"^class {name}\b", p.read_text(errors="ignore"), re.M):
            out.append(str(p.relative_to(ROOT)))
    return sorted(out)
def test_canonical_names_unique():
    assert defs("ApprovalStatus") == ["src/ai/approval.py"]
    assert defs("AlertLevel") == []  # repay4-next28: cost_tracker deleted
    assert defs("CostCategory") == []  # repay4-next28: cost_tracker deleted
    assert defs("EvidenceError") == ["src/security/evidence/errors.py"]
    assert defs("NotConfiguredError") == ["src/upgrade/errors.py"]
    assert defs("UnknownProviderError") == ["src/model_gateway/provider_normalization.py"]
    assert defs("KeyScope") == ["src/security/api_keys.py"]
    assert defs("Severity") == []  # src/audit deleted earlier, guard lag fixed shard6
    assert defs("GateDecision") == ["src/automation/gate.py"]
    assert defs("ApplyResult") == ["src/upgrade/models.py"]
def test_domain_names_exist():
    assert defs("MlopsApprovalStatus") == []  # shard6: mlops package deleted
    assert defs("MlopsAlertLevel") == []  # shard5: monitoring deleted, guard lag fixed shard6
    assert defs("CliCostCategory") == ["src/cli/cost_commands.py"]
    assert defs("EvidenceChainError") == ["src/ai/evidence_chain.py"]
    assert defs("GoogleWorkspaceNotConfiguredError") == ["src/integrations/google_workspace.py"]
    assert defs("EvidenceUnknownProviderError") == ["src/security/evidence/errors.py"]
    assert defs("AccountKeyScope") == ["src/gateway/account_context.py"]
    assert defs("GovernanceSeverity") == ["src/ai/governance.py"]
    assert defs("DualEngineGateDecision") == ["src/dual_engine/gate.py"]
    assert defs("AvatarApplyResult") == ["src/avatar_state/engine.py"]
