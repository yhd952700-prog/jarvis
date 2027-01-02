"""Graphiti single exit (Hughes 2027-01-01 batch 12, memory faces).

Memory division ruling (mem0 face already checked): mem0 owns
knowledge-layer extraction/recall, graphiti-core[relate] 1.0.1
(Apache-2.0, LICENSE read verbatim from the official wheel;
relate-db 1.0.1 Apache-2.0 likewise) owns the temporal fact graph
under kernels/memory, the sole memory authority, and hindsight
stays client-only (see hindsight_status). No second memory truth:
facts enter only through MemoryKernel.store_fact/recall_facts,
telemetry is forced off before import, the falkordblite extra
(SSPL/AGPL) is never taken, and no Neo4j/FalkorDB server is
contacted -- the relate embedded driver runs in-process.

This exit reports status and, on explicit request, runs the
official package whole on an isolated temporary graph through the
same TemporalFactGraph facade production uses (store / recall /
space isolation / invalidate, no LLM, no network). A missing
package is honest unavailable, never a fake pass. LLM episode
extraction (add_episode) needs a real model: NOT_VERIFIED here.
"""
from __future__ import annotations

import importlib.util
import os
import tempfile
from typing import Any

__all__ = ["PINNED_VERSION", "graphiti_status",
           "run_graphiti_fixture"]

PINNED_VERSION = "1.0.1"
PACKAGE = "graphiti-core[relate]"


def _installed() -> bool:
    try:
        return (
            importlib.util.find_spec("graphiti_core") is not None
            and importlib.util.find_spec("relate") is not None)
    except (ImportError, ValueError):
        return False


def graphiti_status() -> dict[str, Any]:
    return {
        "provider": "graphiti",
        "package": PACKAGE,
        "pinned_version": PINNED_VERSION,
        "licence": "Apache-2.0",
        "installed": _installed(),
        "backend": "relate-embedded",
        "server_contacted": False,
        "telemetry_env": os.environ.get(
            "GRAPHITI_TELEMETRY_ENABLED", ""),
        "division": "temporal fact graph under kernels/memory "
                    "sole authority; mem0 extraction/recall; "
                    "hindsight client-only",
        "note": "status exit; input run in graphiti-check runs "
                "the official package on an isolated temporary "
                "graph (store/recall/isolation/invalidate, no "
                "LLM, no network); LLM episode extraction is "
                "NOT_VERIFIED without a real model",
    }


def run_graphiti_fixture() -> dict[str, Any]:
    """Whole-package fixture through the production facade."""
    base: dict[str, Any] = {
        "provider": "graphiti",
        "package": PACKAGE,
        "pinned_version": PINNED_VERSION,
        "llm_used": False,
        "network_used": False,
    }
    if not _installed():
        return {**base, "available": False, "passed": False,
                "reason": "graphiti-core[relate] not installed "
                          "in this environment"}
    from src.kernels.memory.graph import TemporalFactGraph

    with tempfile.TemporaryDirectory() as tmp:
        graph = TemporalFactGraph(os.path.join(tmp, "graph.db"))
        try:
            fact = graph.store_fact(
                "Hughes", "works_on", "Jarvis",
                resolved_space="fixture-a",
                fact="Hughes works on Jarvis")
            recalled = graph.recall_facts(
                resolved_space="fixture-a", subject="Hughes")
            other_space = graph.recall_facts(
                resolved_space="fixture-b", subject="Hughes")
            invalidated = graph.invalidate_fact(
                fact.id, resolved_space="fixture-a")
            after = graph.recall_facts(
                resolved_space="fixture-a", subject="Hughes")
        finally:
            graph.close()
    passed = (
        len(recalled) == 1
        and recalled[0].relation == "works_on"
        and recalled[0].object == "Jarvis"
        and other_space == []
        and invalidated is not None
        and invalidated.valid_to is not None
        and after == [])
    return {**base, "available": True, "passed": passed,
            "stored": 1, "recalled": len(recalled),
            "other_space_recalled": len(other_space),
            "invalidated": invalidated is not None,
            "recalled_after_invalidate": len(after)}
