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
    assert len(PRESETS) == 8


def test_audit_doc_and_notice_registered():
    doc = (ROOT / "docs/APPS-CONNECT-20261226.md").read_text(
        encoding="utf-8")
    for word in ("Composio", "Pipedream", "Source Available",
                 "Playwright MCP", "Brave"):
        assert word in doc
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    assert "Playwright MCP" in notice
