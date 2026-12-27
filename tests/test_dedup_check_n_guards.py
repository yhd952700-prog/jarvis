"""dedup-check-n: same-name groups next batch, canonical names unique."""
import pathlib, re
ROOT = pathlib.Path(__file__).resolve().parents[1]
def defs(name):
    out = []
    for p in (ROOT / "src").rglob("*.py"):
        if re.search(rf"^class {name}\b", p.read_text(errors="ignore"), re.M):
            out.append(str(p.relative_to(ROOT)))
    return sorted(out)
def test_canonical_names_unique():
    assert defs("Alert") == ["src/observability/alerts/models.py"]
    assert defs("Goal") == ["src/kernels/execution/__init__.py"]
    assert defs("MemoryScope") == ["src/kernels/memory/__init__.py"]
    assert defs("Experiment") == ["src/mlops/experiment_tracker.py"]
    assert defs("ResourceLimits") == ["src/plugins/sandbox/models.py"]
    assert defs("Observation") == ["src/automation/contracts.py"]
    assert defs("AuditEntry") == ["src/kernels/identity/__init__.py"]
    assert defs("Event") == ["src/kernels/event/__init__.py"]
    assert defs("ActionRequest") == ["src/automation/contracts.py"]
    assert defs("ApprovalRequest") == ["src/ai/approval.py"]
def test_domain_names_exist():
    assert defs("OrmAlert") == ["src/integrations/orm_models.py"]
    assert defs("OrmGoal") == ["src/integrations/orm_models.py"]
    assert defs("HermesMemoryScope") == ["src/integrations/hermes/bounded_memory.py"]
    assert defs("EvolutionExperiment") == ["src/ai/evolution.py"]
    assert defs("MlopsExperiment") == ["src/mlops/experiment.py"]
    assert defs("SandboxBackendResourceLimits") == ["src/plugins/sandbox/backends/base.py"]
    assert defs("SelfModResourceLimits") == ["src/selfmod/models.py"]
    assert defs("PerceptionObservation") == ["src/ai/perception.py"]
    assert defs("DesktopAuditEntry") == ["src/ai/desktop_control/models.py"]
    assert defs("AuditPolicyEntry") == ["src/security/audit_policy.py"]
    assert defs("AvatarEvent") == ["src/avatar_state/engine.py"]
    assert defs("ObservabilityEvent") == ["src/observability/models.py"]
    assert defs("DesktopActionRequest") == ["src/gateway/desktop_control.py"]
    assert defs("HostCommandApprovalRequest") == ["src/ai/host_command/approval.py"]
    assert defs("PolicyApprovalRequest") == ["src/gateway/policy.py"]
    assert defs("MlopsApprovalRequest") == ["src/mlops/model_registry_mlops.py"]
