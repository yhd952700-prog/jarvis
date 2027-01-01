"""apps-connect guards: suitable MCP preset extracted, hosted
source-available platforms not preset as fake entries."""
from pathlib import Path

from src.mcp_client.presets import PRESETS, get_preset

ROOT = Path(__file__).resolve().parents[1]


def test_playwright_preset_extracted_default_shape():
    preset = get_preset("playwright")
    assert preset is not None
    assert preset["command"] == "npx"
    assert "@playwright/mcp@latest" in preset["args"]
    assert preset["requires_credential"] is False


def test_no_composio_or_pipedream_preset():
    ids = {p["id"] for p in PRESETS}
    assert "composio" not in ids
    assert "pipedream" not in ids
    assert len(PRESETS) == 16  # context7 added hot-2026 batch6


def test_audit_doc_and_notice_registered():
    doc = (ROOT / "docs/APPS-CONNECT-20261226.md").read_text(
        encoding="utf-8")
    for word in ("Composio", "Pipedream", "Source Available",
                 "Playwright MCP", "Brave"):
        assert word in doc
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    assert "Playwright MCP" in notice


def test_github_preset_official_docker_not_archived_pkg():
    preset = get_preset("github")
    assert preset is not None
    assert preset["command"] == "docker"
    assert any(a.startswith("ghcr.io/github/github-mcp-server:")
               and "@sha256:" in a for a in preset["args"])
    assert not any("server-github" in a for a in preset["args"])
    # token value never in args: only env name passed to docker
    assert preset["requires_credential"] is True
    assert preset["env"]["GITHUB_PERSONAL_ACCESS_TOKEN"].startswith(
        "vault:")


def test_chrome_devtools_preset_no_usage_statistics():
    preset = get_preset("chrome-devtools")
    assert preset is not None
    assert preset["command"] == "npx"
    assert "chrome-devtools-mcp@1.17.0" in preset["args"]  # pinned, not @latest
    assert "--redactNetworkHeaders" in preset["args"]
    assert "--no-performance-crux" in preset["args"]
    assert "--no-usage-statistics" in preset["args"]
    assert len(PRESETS) == 16  # context7 added hot-2026 batch6
