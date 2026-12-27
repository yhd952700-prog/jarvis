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
    assert defs("Budget") == ["src/cost/cost_tracker.py"]
    assert defs("MemoryTier") == ["src/kernels/memory/__init__.py"]
    assert defs("Metric") == ["src/observability/models.py"]
    assert defs("Span") == ["src/observability/models.py"]
    assert defs("Task") == ["src/kernels/execution/__init__.py"]
    assert defs("TaskStatus") == ["src/kernels/execution/__init__.py"]
    assert defs("_CheckedRedirectHandler") == ["src/ai/rss_monitor.py"]
def test_domain_names_exist():
    assert defs("AutomationActionResult") == ["src/automation/contracts.py"]
    assert defs("DesktopActionResult") == ["src/ai/desktop_control/models.py"]
    assert defs("AuditLogEvent") == ["src/audit/models.py"]
    assert defs("AuditTrailEvent") == ["src/security/audit_trail.py"]
    assert defs("AuditTrailEventType") == ["src/security/audit_trail.py"]
    assert defs("AuditPolicyEventType") == ["src/security/audit_policy.py"]
    assert defs("CliBudget") == ["src/cli/cost_commands.py"]
    assert defs("OrmBudget") == ["src/integrations/orm_models.py"]
    assert defs("OptimizerBudget") == ["src/model_gateway/cost_optimizer.py"]
    assert defs("KnowledgeMemoryTier") == ["src/knowledge/memory.py"]
    assert defs("OrmMetric") == ["src/integrations/orm_models.py"]
    assert defs("ReliabilityMetric") == ["src/reliability/metrics.py"]
    assert defs("OrmSpan") == ["src/integrations/orm_models.py"]
    assert defs("TracingSpan") == ["src/reliability/tracing.py"]
    assert defs("EmployeeTask") == ["src/ai/employee.py"]
    assert defs("OrmTask") == ["src/integrations/orm_models.py"]
    assert defs("WorkflowTask") == ["src/tasks/models.py"]
    assert defs("GraphTaskStatus") == ["src/ai/goal_task_graph.py"]
    assert defs("EmployeeTaskStatus") == ["src/ai/employee.py"]
    assert defs("AvatarTaskStatus") == ["src/avatar_state/engine.py"]
    assert defs("WorkflowTaskStatus") == ["src/tasks/models.py"]
    assert defs("_WebResearchRedirectHandler") == ["src/ai/web_research.py"]
