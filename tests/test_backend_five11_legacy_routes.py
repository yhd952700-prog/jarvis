"""Backend-five11 shard A: legacy ``src/api/*_api`` routers retired.

The seven unmounted in-memory scaffolds (admin/agents/cost/health/
knowledge/memory/tasks) were never wired into the gateway, had no
frontend/openapi/196-register surface, and were only exercised by
their own test module.  Each responsibility already has a sole
gateway authority, so the scaffolds are deleted outright rather
than kept as a second, unauthenticated, Space-blind surface:

- admin     -> src/gateway/{settings,accounts,audit}.py
- agents    -> src/gateway/{ai_management,roster}.py
- cost      -> src/gateway/cost_metering_api.py + usage surfaces
- health    -> src/gateway/health.py
- knowledge -> src/api/routes/knowledge.py (/v1/knowledge)
- memory    -> src/gateway/account_memory.py
- tasks     -> src/gateway/tasks_api.py + task_ledger.py (/v1/tasks)

Live neighbours that must NOT be swept up: ``avatar_state_api``
(mounted by the gateway) and ``routes/knowledge`` (canonical).
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

LEGACY_MODULES = [
    "admin_api",
    "agents_api",
    "cost_api",
    "health_api",
    "knowledge_api",
    "memory_api",
    "tasks_api",
]


def test_legacy_api_scaffold_files_are_gone():
    for name in LEGACY_MODULES:
        assert not (REPO_ROOT / "src" / "api" / f"{name}.py").exists(), name


def test_legacy_api_scaffolds_are_not_importable():
    for name in LEGACY_MODULES:
        assert importlib.util.find_spec(f"src.api.{name}") is None, name


def test_no_production_code_references_legacy_scaffolds():
    offenders = []
    for path in (REPO_ROOT / "src").rglob("*.py"):
        text = path.read_text(encoding="utf-8", errors="ignore")
        for name in LEGACY_MODULES:
            if f"src/api/{name}.py" in text or f"src.api.{name}" in text:
                offenders.append((str(path.relative_to(REPO_ROOT)), name))
    assert offenders == []


def test_live_api_neighbours_survive():
    assert (REPO_ROOT / "src" / "api" / "avatar_state_api.py").exists()
    assert (REPO_ROOT / "src" / "api" / "routes" / "knowledge.py").exists()
    main = (REPO_ROOT / "src" / "gateway" / "main.py").read_text(
        encoding="utf-8")
    assert "avatar_state_api" in main
    assert "src.api.routes.knowledge" in main


def test_registries_no_longer_list_deleted_scaffolds():
    from src.gateway.task_ledger import TASK_LEDGER_AUTHORITY
    from src.knowledge.authority import KNOWLEDGE_STORES

    assert "legacy_api_tasks" not in TASK_LEDGER_AUTHORITY
    assert "knowledge_api_scaffold" not in {
        store["id"] for store in KNOWLEDGE_STORES}
