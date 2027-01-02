"""Batch 13 guard: altair + cdp-use division, no second authority.

altair 6.4.0 (BSD-3-Clause, wheel LICENSE verbatim, Copyright
(c) 2015-2025 Vega-Altair Developers) is the declarative
Vega-Lite chart-spec authority only: ECharts remains the
tool-chart SSR renderer (face 6), uPlot the settings usage
island, chart.js lost face 6 and stays uninstalled.
cdp-use 1.4.5 (MIT, wheel LICENSE verbatim, Copyright (c)
2024 Browser Use) is the offline CDP protocol-knowledge
authority only: Playwright remains the sole browser engine,
chrome-devtools-mcp the MCP preset (face 4), the full
browser-use stealth stack is not taken, and the product exit
never connects to a browser.  The Actions POC drives the
official CDPClient whole against a local CDP wire-format
stub; a real Chrome endpoint stays NOT_VERIFIED.
Zero deletion is honest: neither face has a hand-written
chart-spec table or CDP method table left to delete -- the
single exits already delegate to the official packages.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_altair_single_exit_and_entry():
    src = (ROOT / "src/common/chart_spec.py").read_text(
        encoding="utf-8")
    assert "import altair as alt" in src
    assert "BSD-3-Clause" in src
    gw = (ROOT / "src/gateway/text_tools_api.py").read_text(
        encoding="utf-8")
    assert '"chart-spec": _run_chart_spec' in gw
    assert '"altair", "BSD-3-Clause"' in gw


def test_cdp_single_exit_offline_and_entry():
    src = (ROOT / "src/common/cdp_protocol.py").read_text(
        encoding="utf-8")
    assert "cdp_use.cdp." in src
    assert '"connects_to_browser": False' in src
    # The product exit never opens a client/websocket.
    assert "CDPClient" not in src
    assert "websockets" not in src
    gw = (ROOT / "src/gateway/text_tools_api.py").read_text(
        encoding="utf-8")
    assert '"cdp-method-check": _run_cdp_method_check' in gw
    assert '"cdp-use", "MIT"' in gw


def test_poc_exercises_whole_official_sets():
    poc = (ROOT / "scripts/chart_cdp_poc.py").read_text(
        encoding="utf-8")
    assert "chart_spec" in poc
    assert "alt.layer" in poc
    assert "transform_filter" in poc
    assert "check_cdp_method" in poc
    assert "CDPClient" in poc
    assert "client.send.Browser.getVersion" in poc
    assert "client.send.Page.navigate" in poc
    assert "client.register.Page.loadEventFired" in poc
    assert "NOT_VERIFIED" in poc
    req = (ROOT / "packaging/ci-chart-cdp-poc-requirements.txt"
           ).read_text(encoding="utf-8")
    assert "altair==6.4.0" in req
    assert "cdp-use==1.4.5" in req
    assert req.count("==") == 19
    wf = (ROOT / ".github/workflows/tools-verify.yml").read_text(
        encoding="utf-8")
    assert "chart_cdp_poc.py" in wf
    assert "ci-chart-cdp-poc-requirements.txt" in wf


def test_division_queue_and_notices():
    queue = (ROOT / "docs/OSS-298-FOUR-CLASS-QUEUE-20261231.md"
             ).read_text(encoding="utf-8")
    class1 = queue.split("## 2 ")[0]
    assert "altair" in class1
    assert "cdp-use" in class1
    assert "batch13" in queue or "批次13" in queue
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    assert "Vega-Altair" in notice
    assert "Copyright (c) 2024 Browser Use" in notice
    registry = (ROOT / "oss-registry.yaml").read_text(
        encoding="utf-8")
    assert "batch 13" in registry or "批次13" in registry
