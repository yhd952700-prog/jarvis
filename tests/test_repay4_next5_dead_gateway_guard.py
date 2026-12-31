"""Repay item 4 next5: dead model_gateway faces truly deleted.

src/model_gateway/cost_optimizer.py (1002 lines) and
src/model_gateway/load_balancer.py (965 lines): zero production
imports, zero test references, not exported by package __init__,
measured 2026-12-30. Cost authority: src/cost/metering.py +
provider_normalization.estimate_cost (cost_tracker deleted
in repay4-next18). Routing authority:
src/model_gateway/model_router.py + router.py. Legacy
/v1/spaces|team|employees still have live callers, not touched.
"""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEAD = ("cost_optimizer", "load_balancer")


def test_dead_files_gone():
    for name in DEAD:
        assert not (ROOT / f"src/model_gateway/{name}.py").exists(), name


def test_dead_not_importable():
    for name in DEAD:
        assert importlib.util.find_spec(f"src.model_gateway.{name}") is None, name


def test_no_runtime_references():
    hits = []
    for base in ("src", "scripts"):
        for p in (ROOT / base).rglob("*.py"):
            t = p.read_text(encoding="utf-8", errors="ignore")
            for name in DEAD:
                if f"model_gateway.{name}" in t or f"model_gateway import {name}" in t or f"from .{name} import" in t:
                    hits.append(f"{p.relative_to(ROOT)}:{name}")
    assert hits == []


def test_authorities_still_present():
    # cost_tracker truly deleted in repay4-next18; metering kept.
    assert not (ROOT / "src/cost/cost_tracker.py").exists()
    assert "MOCK_ENV" in (ROOT / "src/cost/metering.py").read_text(encoding="utf-8", errors="ignore")
    assert "def estimate_cost" in (ROOT / "src/model_gateway/provider_normalization.py").read_text(encoding="utf-8", errors="ignore")
    assert "class ModelRouter" in (ROOT / "src/model_gateway/model_router.py").read_text(encoding="utf-8", errors="ignore")
