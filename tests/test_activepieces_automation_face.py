"""自动化面守卫：Activepieces CE 选一证据、钉版、重活 Actions、状态如实。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_status_honest():
    from src.common.activepieces_platform_status import (
        activepieces_platform_status)
    st = activepieces_platform_status()
    assert st["licence"] == "MIT"
    assert st["pinned_version"] == "0.95.0"
    assert st["runs_activepieces_platform"] is False
    assert "n8n" in st["note"]
    assert "ee never enabled" in st["note"]
    assert "zero self-built" in st["note"]


def test_heavy_poc_on_actions_only():
    wf = (ROOT / ".github/workflows/automation-verify.yml").read_text()
    assert "ghcr.io/activepieces/activepieces:0.95.0" in wf
    assert ":latest" not in wf
    poc = (ROOT / "scripts/activepieces_poc.py").read_text()
    assert "AP_EDITION" in poc and '"ce"' in poc
    assert "AP_TELEMETRY_ENABLED" in poc
    assert "/api/v1/health" in poc
    assert "NOT_VERIFIED" in poc


def test_not_runtime_dependency_and_doc():
    doc = (ROOT / "docs/OSS-FACE-REPLACEMENT-20261231.md").read_text()
    assert "Activepieces CE" in doc
    assert "n8n" in doc
    notice = (ROOT / "NOTICE.md").read_text()
    assert "Activepieces CE" in notice
