"""Shared fixtures for kernel-level unit tests.

Ensures the project root is on sys.path so that kernel modules using
absolute imports (``from src.kernels... import ...``) resolve correctly.
"""
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))



@pytest.fixture(autouse=True)
def _retention_policy_ts_core(monkeypatch):
    """Retention judgement sole authority is the TS cores (dual42 A
    policy + dual43 A planning): inject the explicit one-shot test
    transports so kernel tests judge through
    sidecar/src/retention-policy.ts + retention-planning.ts,
    never a Python copy."""
    import os
    import shutil

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        yield
        return
    import src.dual_engine.retention_planning as planning
    import src.dual_engine.retention_policy as contract

    client = contract.oneshot_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    planning_client = planning.oneshot_client()
    monkeypatch.setattr(
        planning, "default_client", lambda: planning_client)
    yield
