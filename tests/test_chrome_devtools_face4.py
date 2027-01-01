"""Face 4 guard: chrome-devtools-mcp whole official package.

Hughes whole-set order: upstream package as-is via official MCP
stdio usage, hardened pinned args single authority, POC script
and CI step consume the same args; no self-built devtools
reimplementation, preset stays default-disabled/approval-gated.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_poc_uses_single_authority_args_and_no_tool_call():
    poc = (ROOT / "scripts/chrome_devtools_mcp_poc.py").read_text(
        encoding="utf-8")
    assert "from src.common.chrome_devtools_mcp import PRESET_ARGS" in poc
    assert '"tools/list"' in poc
    assert '"initialize"' in poc
    assert "tools/call" not in poc


def test_ci_step_runs_official_package_poc():
    wf = (ROOT / ".github/workflows/tools-verify.yml").read_text(
        encoding="utf-8")
    assert "chrome_devtools_mcp_poc.py" in wf
    assert "scripts/chrome_devtools_mcp_poc.py" in wf


def test_hardened_args_still_pinned_no_evaluate():
    from src.common.chrome_devtools_mcp import PINNED_VERSION, PRESET_ARGS, chrome_devtools_status

    assert f"chrome-devtools-mcp@{PINNED_VERSION}" in PRESET_ARGS
    for flag in ("--no-usage-statistics", "--no-performance-crux",
                 "--redactNetworkHeaders",
                 "--no-javascript-evaluation",
                 "--no-file-navigations", "--isolated"):
        assert flag in PRESET_ARGS
    status = chrome_devtools_status()
    assert status["launches_browser"] is False
    assert status["connects_to_browser"] is False
