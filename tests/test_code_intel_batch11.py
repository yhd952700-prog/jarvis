"""Batch 11 guard: codegraph + context7 whole official sets.

context7 (@upstash/context7-mcp, MIT) is the sole library-docs
lookup face: preset pinned to the single-exit pin, clickable
context7-check entry probes the pinned official MCP server
locally (initialize + tools/list, no API key, no docs query);
hosted docs lookup is outbound and owner-enabled only.

codegraph (@colbymchenry/codegraph, MIT per package.json, no
LICENSE file in the npm tarball) lost the code-graph choose-one
to graphify, already the sole Space-isolated authority shipped
in the release lock: batch 11 ran its whole official package on
a fixture as choose-one evidence (scripts/code_intel_poc.py),
installed no second authority, added no entry/preset, and moved
it class 1 -> 3 in the four-class queue. Zero deletion is
honest: there was no codegraph preset/entry to delete.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_context7_single_exit_pin_and_status():
    from src.common.context7_status import (
        PACKAGE, PINNED_VERSION, PRESET_ARGS, context7_status,
        probe_context7_mcp)
    assert PACKAGE == "@upstash/context7-mcp"
    assert f"{PACKAGE}@{PINNED_VERSION}" in PRESET_ARGS
    status = context7_status()
    assert status["licence"] == "MIT"
    assert status["runs_docs_query"] is False
    assert status["bundled"] is False
    assert callable(probe_context7_mcp)
    src = (ROOT / "src/common/context7_status.py").read_text(
        encoding="utf-8")
    assert "tools/list" in src
    assert "CONTEXT7_API_KEY" in src  # stripped before probe


def test_context7_preset_pinned_to_single_exit():
    from src.common.context7_status import PRESET_ARGS
    from src.mcp_client.presets import get_preset
    preset = get_preset("context7")
    assert preset is not None
    assert preset["command"] == "npx"
    assert preset["args"] == list(PRESET_ARGS)


def test_context7_entry_and_poc_share_single_probe():
    gw = (ROOT / "src/gateway/text_tools_api.py").read_text(
        encoding="utf-8")
    assert '"context7-check": _run_context7_check' in gw
    assert "probe_context7_mcp()" in gw
    poc = (ROOT / "scripts/code_intel_poc.py").read_text(
        encoding="utf-8")
    assert "probe_context7_mcp" in poc
    assert "@colbymchenry/codegraph@1.6.7" in poc
    assert "CODEGRAPH_TELEMETRY" in poc


def test_codegraph_loser_no_second_authority():
    gw = (ROOT / "src/gateway/text_tools_api.py").read_text(
        encoding="utf-8")
    assert "codegraph-check" not in gw
    presets = (ROOT / "src/mcp_client/presets.py").read_text(
        encoding="utf-8")
    assert "colbymchenry" not in presets
    assert not (ROOT / "src/common/codegraph_status.py").exists()
    # graphify stays the sole code-graph authority
    code_graph = (ROOT / "src/ai/code_graph.py").read_text(
        encoding="utf-8")
    assert "graphify" in code_graph.lower()
    queue = (ROOT / "docs/OSS-298-FOUR-CLASS-QUEUE-20261231.md"
             ).read_text(encoding="utf-8")
    class1 = queue.split("## 2 ")[0]
    assert "codegraph" not in class1.split("：", 1)[-1]
    assert "context7" in class1
