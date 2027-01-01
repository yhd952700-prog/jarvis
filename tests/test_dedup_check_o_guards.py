"""dedup-check-o: same-name groups next batch, canonical names unique."""
import pathlib, re
ROOT = pathlib.Path(__file__).resolve().parents[1]
def defs(name):
    out = []
    for p in (ROOT / "src").rglob("*.py"):
        if re.search(rf"^class {name}\b", p.read_text(errors="ignore"), re.M):
            out.append(str(p.relative_to(ROOT)))
    return sorted(out)
def test_canonical_names_unique():
    assert defs("ActionResult") == ["src/kernels/execution/__init__.py"]
    assert defs("AuditEvent") == ["src/kernels/audit/__init__.py"]
    assert defs("AuditEventType") == ["src/kernels/audit/__init__.py"]
    assert defs("Budget") == []  # repay4-next57: cost_tracker deleted, metering live
    assert defs("MemoryTier") == ["src/kernels/memory/__init__.py"]
    assert defs("Metric") == []  # OSS face9: OTel SDK sole authority
    assert defs("Span") == []  # OSS face9: OTel SDK sole authority
    assert defs("Task") == ["src/kernels/execution/__init__.py"]
    assert defs("TaskStatus") == ["src/kernels/execution/__init__.py"]
    assert defs("_CheckedRedirectHandler") == ["src/ai/rss_monitor.py"]
def test_domain_names_exist():
    assert defs("AutomationActionResult") == ["src/automation/contracts.py"]
    assert defs("DesktopActionResult") == ["src/ai/desktop_control/models.py"]
    assert defs("AuditLogEvent") == []
    assert defs("AuditTrailEvent") == ["src/security/audit_trail.py"]
    assert defs("AuditTrailEventType") == ["src/security/audit_trail.py"]
    assert defs("AuditPolicyEventType") == []
    assert defs("CliBudget") == ["src/cli/cost_commands.py"]
    assert defs("OrmBudget") == ["src/integrations/orm_models.py"]
    assert defs("OptimizerBudget") == []
    assert defs("KnowledgeMemoryTier") == ["src/knowledge/memory.py"]
    assert defs("OrmMetric") == ["src/integrations/orm_models.py"]
    assert defs("ReliabilityMetric") == ["src/reliability/metrics.py"]
    assert defs("OrmSpan") == ["src/integrations/orm_models.py"]
    assert defs("TracingSpan") == ["src/reliability/tracing.py"]
    assert defs("EmployeeTask") == ["src/ai/employee.py"]
    assert defs("OrmTask") == ["src/integrations/orm_models.py"]
    assert defs("WorkflowTask") == []  # orphan cluster27: src/tasks/models.py deleted, zero consumers
    assert defs("GraphTaskStatus") == ["src/ai/goal_task_graph.py"]
    assert defs("EmployeeTaskStatus") == ["src/ai/employee.py"]
    assert defs("AvatarTaskStatus") == ["src/avatar_state/engine.py"]
    assert defs("WorkflowTaskStatus") == []  # orphan cluster27: same deletion
    assert defs("_WebResearchRedirectHandler") == ["src/ai/web_research.py"]
