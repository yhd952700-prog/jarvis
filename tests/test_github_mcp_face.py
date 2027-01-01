"""github-mcp face guard: pin/hardening single authority."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_status_pin_and_honesty():
    from src.common.github_mcp_status import (
        IMAGE, PINNED_VERSION, PRESET_ARGS, github_mcp_status)
    assert PINNED_VERSION == "2.4.2"
    assert IMAGE.startswith(
        "ghcr.io/github/github-mcp-server:2.4.2@sha256:")
    assert "GITHUB_READ_ONLY=1" in PRESET_ARGS
    assert IMAGE in PRESET_ARGS
    st = github_mcp_status()
    assert st["pinned_version"] == "2.4.2"
    assert st["runs_github_mcp"] is False
    assert st["approval_required"] is True
    assert "NOT_VERIFIED" in st["note"]


def test_preset_uses_single_authority_args():
    from src.common.github_mcp_status import PRESET_ARGS
    from src.mcp_client.presets import get_preset
    preset = get_preset("github")
    assert preset is not None
    assert tuple(preset["args"]) == PRESET_ARGS
    assert preset["requires_credential"] is True


def test_poc_and_workflow_pinned():
    poc = (ROOT / "scripts/github_mcp_poc.py").read_text()
    wf = (ROOT / ".github/workflows/github-mcp-verify.yml"
          ).read_text()
    assert "@sha256:" in poc and "GITHUB_READ_ONLY=1" in poc
    assert "timeout" in poc
    assert "main" in wf and "recovery/ci-root-cause" in wf
    assert "latest" not in poc
