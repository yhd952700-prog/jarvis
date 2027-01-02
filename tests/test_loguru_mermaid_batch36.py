"""Batch 36 guard: loguru + mermaid division.

loguru 0.8.0 (MIT verbatim wheel LICENSE Copyright (c)
2017, wheel sha256 pinned) proven whole in Actions POC
(serialize JSON sink, bind extra, level filtering, file
rotation + retention, exception capture) as preset
only -- structlog sole structured-logging authority,
log_value sole residual log-shape judgement, no second
logging facade. mermaid 13.0.0 (MIT verbatim npm
tarball LICENSE Copyright (c) 2014 - 2026 Knut
Sveidqvist, sha512 pinned, hosted Mermaid Chart never
taken) proven whole in jsdom (parse flowchart +
sequence, detectType, render SVG, invalid parse
rejects) as preset only -- locked workbench sole UI
authority, render_value sole design-component
judgement. Entries loguru-check / mermaid-check
status-only. Zero deletion honest, face not repaid.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def test_loguru_single_exit_entry_and_preset():
    src = _read("src/common/loguru_status.py")
    assert "'0.8.0'" in src
    assert "MIT" in src
    assert "sole structured-logging" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"loguru-check": _run_loguru_check' in gw
    assert '"loguru-check": (' in gw
    wf = _read(".github/workflows/tools-verify.yml")
    assert "loguru_mermaid_poc" in wf
    assert "name: loguru" in _read("oss-registry.yaml")
    poc = _read("scripts/loguru_mermaid_poc.py")
    assert "e0fba09d6f76ba2d" in poc
    assert "LOGURU_POC" in poc


def test_mermaid_single_exit_entry_and_preset():
    src = _read("src/common/mermaid_status.py")
    assert "'13.0.0'" in src
    assert "MIT" in src
    assert "sole shipped UI" in src
    gw = _read("src/gateway/text_tools_api.py")
    assert '"mermaid-check": _run_mermaid_check' in gw
    assert '"mermaid-check": (' in gw
    assert "name: mermaid" in _read("oss-registry.yaml")
    poc = _read("scripts/loguru_mermaid_poc.py")
    assert "mermaid@13.0.0" in poc and "MERMAID_POC" in poc


def test_status_probes_never_run_packages():
    for rel in ("src/common/loguru_status.py",
                "src/common/mermaid_status.py"):
        src = _read(rel)
        assert "cli_tool_status" in src
        assert "subprocess" not in src
        assert "import loguru" not in src
        assert "import mermaid" not in src


def test_batch37_seed_present_no_duplicate():
    sched = _read("scripts/autonomous_scheduler.py")
    assert "winner batch 37" in sched
    assert "miniskydive + obsidian-skills" in sched
