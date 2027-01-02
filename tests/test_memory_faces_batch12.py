"""Batch 12 guard: graphiti + hindsight memory division.

Division ruling (mem0 extraction/recall already checked):
graphiti-core[relate] 1.0.1 (Apache-2.0, wheel LICENSE verbatim)
is the temporal fact graph under kernels/memory, the sole memory
authority -- clickable graphiti-check runs the official package
whole on an isolated temporary graph through the single exit.
hindsight-client 1.4.1 (MIT, Copyright Vectorize AI, wheel
LICENSE verbatim) is client-only and default off: its server is
a full memory system and would be a second memory truth, so
hindsight-check only probes the owner-configured server's
/version, never retains/recalls/reflects. Real Hindsight server
and graphiti LLM episode extraction stay NOT_VERIFIED.
Zero deletion is honest: the hand-written SemanticMemoryNetwork
was already deleted when graphiti landed; nothing self-built
remains on either face to delete this batch.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_graphiti_single_exit_pin_and_status():
    from src.common.graphiti_status import (
        PACKAGE,
        PINNED_VERSION,
        graphiti_status,
        run_graphiti_fixture,
    )
    assert PACKAGE == "graphiti-core[relate]"
    assert PINNED_VERSION == "1.0.1"
    status = graphiti_status()
    assert status["licence"] == "Apache-2.0"
    assert status["backend"] == "relate-embedded"
    assert status["server_contacted"] is False
    assert callable(run_graphiti_fixture)
    src = (ROOT / "src/common/graphiti_status.py").read_text(
        encoding="utf-8")
    assert "TemporalFactGraph" in src
    assert "NOT_VERIFIED" in src


def test_hindsight_single_exit_client_only_default_off():
    from src.common.hindsight_status import (
        PACKAGE,
        PINNED_VERSION,
        hindsight_status,
        probe_hindsight,
    )
    assert PACKAGE == "hindsight-client"
    assert PINNED_VERSION == "1.4.1"
    status = hindsight_status()
    assert status["licence"] == "MIT"
    assert status["client_only"] is True
    assert status["server_bundled"] is False
    assert status["default_enabled"] is False
    assert callable(probe_hindsight)
    src = (ROOT / "src/common/hindsight_status.py").read_text(
        encoding="utf-8")
    assert "get_version" in src
    # probe path never touches memory operations
    assert ".retain(" not in src
    assert ".recall(" not in src
    assert ".reflect(" not in src
    assert "NOT_VERIFIED" in src


def test_hindsight_probe_unconfigured_is_honest(monkeypatch):
    from src.common.hindsight_status import BASE_URL_ENV, probe_hindsight
    monkeypatch.delenv(BASE_URL_ENV, raising=False)
    result = probe_hindsight()
    assert result["passed"] is False
    assert result["configured"] is False
    assert result["memory_operation"] is False


def test_entries_and_poc_share_single_exits():
    gw = (ROOT / "src/gateway/text_tools_api.py").read_text(
        encoding="utf-8")
    assert '"graphiti-check": _run_graphiti_check' in gw
    assert '"hindsight-check": _run_hindsight_check' in gw
    assert "run_graphiti_fixture()" in gw
    assert "probe_hindsight()" in gw
    poc = (ROOT / "scripts/memory_faces_poc.py").read_text(
        encoding="utf-8")
    assert "run_graphiti_fixture" in poc
    assert "probe_hindsight" in poc
    assert "NOT_VERIFIED" in poc


def test_division_no_second_memory_authority():
    # graphiti stays under the kernel; hindsight client is never
    # imported by memory write paths.
    graph = (ROOT / "src/kernels/memory/graph.py").read_text(
        encoding="utf-8")
    assert "GRAPHITI_TELEMETRY_ENABLED" in graph
    for rel in ("src/kernels/memory/__init__.py",
                "src/knowledge/memory.py"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "hindsight_client" not in text
    queue = (ROOT / "docs/OSS-298-FOUR-CLASS-QUEUE-20261231.md"
             ).read_text(encoding="utf-8")
    class1 = queue.split("## 2 ")[0]
    assert "graphiti" in class1
    assert "hindsight" in class1
