"""dedup-check-l: same-name groups next batch, canonical names unique."""
import pathlib, re
ROOT = pathlib.Path(__file__).resolve().parents[1]
def defs(name):
    out = []
    for p in (ROOT / "src").rglob("*.py"):
        if re.search(rf"^class {name}\b", p.read_text(errors="ignore"), re.M):
            out.append(str(p.relative_to(ROOT)))
    return sorted(out)
def test_canonical_names_unique():
    assert defs("CheckResult") == ["src/upgrade/models.py"]
    assert defs("ControlStatus") == ["src/compliance/registry.py"]
    assert defs("EvidenceRecord") == ["src/compliance/registry.py"]
    assert defs("Finding") == ["src/selfmod/generator.py"]
    assert defs("GateResult") == ["src/selfmod/gates.py"]
    assert defs("LeaseView") == ["src/distribution/coordination.py"]
    assert defs("ReasoningStep") == ["src/ai/reasoning/chain_of_thought.py"]
    assert defs("SidecarUnavailable") == ["src/dual_engine/client.py"]
    assert defs("Snapshot") == ["src/avatar_state/engine.py"]
    assert defs("VerifyResult") == ["src/kernels/execution/__init__.py"]
def test_domain_names_exist():
    assert defs("HardeningCheckResult") == ["src/ai/hardening.py"]
    assert defs("Soc2ControlStatus") == ["src/compliance/soc2.py"]
    assert defs("Soc2EvidenceRecord") == ["src/compliance/soc2.py"]
    assert defs("SkillsGuardFinding") == ["src/integrations/hermes/skills_guard.py"]
    assert defs("SelfUpgradeGateResult") == ["src/selfupgrade/models.py"]
    assert defs("AuditLeaseView") == ["src/kernels/audit/fencing.py"]
    assert defs("DeductiveReasoningStep") == ["src/ai/reasoning/deductive.py"]
    assert defs("ComputerSidecarUnavailable") == ["src/dual_engine/computer.py"]
    assert defs("IntelSnapshot") == ["src/intel/models.py"]
    assert defs("SelfUpgradeVerifyResult") == ["src/selfupgrade/models.py"]
