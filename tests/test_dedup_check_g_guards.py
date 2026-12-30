"""dedup-check-g: same-name groups next batch, canonical names unique."""
import pathlib, re
ROOT = pathlib.Path(__file__).resolve().parents[1]
def defs(name):
    out = []
    for p in (ROOT / "src").rglob("*.py"):
        if re.search(rf"^class {name}\b", p.read_text(errors="ignore"), re.M):
            out.append(str(p.relative_to(ROOT)))
    return sorted(out)
def test_canonical_names_unique():
    assert defs("RoutingRule") == ["src/model_gateway/model_router.py"]
    assert defs("MemoryBackend") == ["src/knowledge/memory.py"]
    assert defs("InMemoryBackend") == ["src/knowledge/memory.py"]
    assert defs("Repository") == []  # repay4-next28: storage/backends deleted
    assert defs("BudgetPolicy") == ["src/integrations/paperclip/budget_policy.py"]
    assert defs("ConflictError") == ["src/model_hub/service.py"]
    assert defs("NotFoundError") == ["src/model_hub/service.py"]
    assert defs("ValidationError") == ["src/model_hub/service.py"]
    assert defs("AgentIdentity") == ["src/kernels/identity/__init__.py"]
    assert defs("IdentityScope") == ["src/kernels/identity/__init__.py"]
    assert defs("IdentityStatus") == ["src/kernels/identity/__init__.py"]
    assert defs("Principal") == ["src/ai/runtime_scope.py"]
def test_domain_names_exist():
    assert defs("SmartRoutingRule") == ["src/model_gateway/router.py"]
    assert defs("KernelMemoryBackend") == ["src/kernels/memory/backends.py"]
    assert defs("KernelInMemoryBackend") == ["src/kernels/memory/backends.py"]
    assert defs("StorageInMemoryBackend") == []  # repay4-next28: storage/backends deleted
    assert defs("OrmRepository") == ["src/integrations/storage.py"]
    assert defs("CostBudgetPolicy") == []  # repay4-next28: cost_manager deleted
    assert defs("PermissionConflictError") == ["src/permission_center/service.py"]
    assert defs("PermissionNotFoundError") == ["src/permission_center/service.py"]
    assert defs("PermissionValidationError") == ["src/permission_center/service.py"]
    assert defs("ArchivedAgentIdentity") == []  # repay4-next28: identity deleted
    assert defs("ArchivedIdentityScope") == []  # repay4-next28: identity deleted
    assert defs("ArchivedIdentityStatus") == []  # repay4-next28: identity deleted
    assert defs("ArchivedPrincipal") == []  # repay4-next28: identity deleted
