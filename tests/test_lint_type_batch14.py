"""Batch 14 guard: ruff + ty division, no second authority.

ruff 0.17.4 (MIT, wheel LICENSE verbatim, Copyright (c)
2022 Charles Marsh; uv.lock dev pin, status preset notes
the newer 0.17.8 release tarball) is the Python
lint/format authority with [tool.ruff] as single config.
ty 1.5.0 (MIT, wheel LICENSE verbatim, Copyright (c) 2025
Astral Software Inc.) is proven whole in the Actions POC
but does not become a second repo gate this batch: mypy
stays the tools-verify type probe until a QG/Hughes ruling
switches the gate.  Both product exits stay status-only
behind approval (entries ruff-check / ty-check).
Zero deletion is honest: neither face has a hand-written
linter/type-checker left to delete.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_ruff_single_exit_entry_and_config():
    src = (ROOT / "src/common/ruff_status.py").read_text(
        encoding="utf-8")
    assert "cli_tool_status('ruff', 'MIT'" in src
    gw = (ROOT / "src/gateway/text_tools_api.py").read_text(
        encoding="utf-8")
    assert '"ruff-check": _run_ruff_check' in gw
    pyproject = (ROOT / "pyproject.toml").read_text(
        encoding="utf-8")
    assert "[tool.ruff]" in pyproject
    assert '"ruff>=0.5.0"' in pyproject


def test_ty_single_exit_and_entry_status_only():
    src = (ROOT / "src/common/ty_status.py").read_text(
        encoding="utf-8")
    assert "path_tool_status('ty', 'MIT'" in src
    assert "pinned_version='1.5.0'" in src
    # The product exit never executes ty.
    assert "subprocess" not in src
    gw = (ROOT / "src/gateway/text_tools_api.py").read_text(
        encoding="utf-8")
    assert '"ty-check": _run_ty_check' in gw


def test_poc_exercises_whole_official_sets():
    poc = (ROOT / "scripts/lint_type_poc.py").read_text(
        encoding="utf-8")
    assert "ruff_status" in poc
    assert "ty_status" in poc
    assert '"check", "--isolated"' in poc
    assert '"--output-format", "json"' in poc
    assert '"format", "--isolated"' in poc
    assert '"rule", "F401"' in poc
    assert '"-m", "ty", "check"' in poc
    assert "invalid-assignment" in poc
    assert "Charles Marsh" in poc
    assert "Astral Software" in poc
    req = (ROOT / "packaging/ci-lint-type-poc-requirements.txt"
           ).read_text(encoding="utf-8")
    assert "ruff==0.17.4" in req
    assert "ty==1.5.0" in req
    assert req.count("==") == 2
    wf = (ROOT / ".github/workflows/tools-verify.yml").read_text(
        encoding="utf-8")
    assert "lint_type_poc.py" in wf
    assert "ci-lint-type-poc-requirements.txt" in wf
    # mypy stays the tools-verify type probe this batch.
    assert "mypy --version" in wf


def test_division_queue_and_notices():
    queue = (ROOT / "docs/OSS-298-FOUR-CLASS-QUEUE-20261231.md"
             ).read_text(encoding="utf-8")
    class1 = queue.split("## 2 ")[0]
    assert "ruff" in class1
    assert "ty" in class1
    assert "batch14" in queue or "批次14" in queue
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    assert "Copyright (c) 2022 Charles" in notice
    assert "Copyright (c) 2025 Astral" in notice
    registry = (ROOT / "oss-registry.yaml").read_text(
        encoding="utf-8")
    assert "batch 14" in registry or "批次14" in registry
