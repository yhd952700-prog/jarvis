"""dedup-check-m: same-name groups next batch, canonical names unique."""
import pathlib, re
ROOT = pathlib.Path(__file__).resolve().parents[1]
def defs(name):
    out = []
    for p in (ROOT / "src").rglob("*.py"):
        if re.search(rf"^class {name}\b", p.read_text(errors="ignore"), re.M):
            out.append(str(p.relative_to(ROOT)))
    return sorted(out)
def test_canonical_names_unique():
    assert defs("SandboxResult") == ["src/plugins/sandbox/models.py"]
    assert defs("StorageEntry") == []  # repay4 src/storage truly deleted
    assert defs("VerificationResult") == ["src/kernels/execution/__init__.py"]
    assert defs("TimestampToken") == ["src/kernels/audit/trusted_timestamp.py"]
    assert defs("ScanResult") == ["src/security/upload_scan.py"]
    assert defs("AuditUnavailableError") == ["src/kernels/audit/__init__.py"]
    assert defs("MemoryItem") == ["src/knowledge/memory.py"]
    assert defs("RBACRole") == ["src/kernels/security/__init__.py"]
    assert defs("IntelError") == ["src/intelligence/_common.py"]
    assert defs("MessageStatus") == ["src/kernels/network/__init__.py"]
    assert defs("ResourceType") == ["src/kernels/resource/__init__.py"]
    assert defs("RiskTier") == ["src/kernels/_risk_classification.py"]
def test_domain_names_exist():
    assert defs("OrmSandboxResult") == ["src/integrations/orm_models.py"]
    assert defs("OrmStorageEntry") == ["src/integrations/orm_models.py"]
    assert defs("EvidenceVerificationResult") == ["src/security/evidence/interfaces.py"]
    assert defs("EvidenceTimestampToken") == ["src/security/evidence/interfaces.py"]
    assert defs("IntelScanResult") == ["src/intel/scanner.py"]
    assert defs("SkillsGuardScanResult") == ["src/integrations/hermes/skills_guard.py"]
    assert defs("FenceAuditUnavailableError") == ["src/kernels/execution/fence.py"]
    assert defs("OrmMemoryItem") == ["src/integrations/orm_models.py"]
    assert defs("OrmRBACRole") == ["src/integrations/orm_models.py"]
    assert defs("MarketIntelError") == ["src/data_ops/market_intel.py"]
    assert defs("KnowledgeMessageStatus") == ["src/knowledge/models.py"]
    assert defs("ScalingResourceType") == []  # repay4-next2 src/sre truly deleted
    assert defs("EvolutionRiskTier") == ["src/ai/evolution.py"]
