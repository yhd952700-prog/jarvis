"""agent-desktop 随包钉版门：清单/精确集/自检/升级根四面同步。"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_manifest_pinned_unsigned_honest():
    manifest = json.loads(
        (ROOT / "packaging/agent-desktop-manifest.json").read_text("utf-8"))
    assert manifest["version"] == "1.4.1"
    assert manifest["license"] == "Apache-2.0"
    # 上游 exe 未签名如实登记，不冒充已签名。
    assert manifest["signed"] is False
    archive = manifest["archives"]["windows_amd64"]
    assert len(archive["sha256"]) == 64
    assert len(archive["exe_sha256"]) == 64
    assert manifest["bundling"]["payload_paths"] == [
        "runtime-agent-desktop/agent-desktop.exe",
        "runtime-agent-desktop/LICENSE",
        "packaging/agent-desktop-manifest.json",
    ]


def test_four_surfaces_in_sync():
    stage = (ROOT / "packaging/stage_payload.py").read_text("utf-8")
    release = (ROOT / "packaging/make_release.py").read_text("utf-8")
    diagnostics = (ROOT / "src/desktop/diagnostics.py").read_text("utf-8")
    manager = (ROOT / "src/upgrade/manager.py").read_text("utf-8")
    for rel in ("runtime-agent-desktop/agent-desktop.exe",
                "runtime-agent-desktop/LICENSE",
                "packaging/agent-desktop-manifest.json"):
        assert rel in stage
        assert rel in release
        assert rel in diagnostics
    assert '"runtime-agent-desktop"' in release
    assert manager.count('"runtime-agent-desktop"') >= 2


def test_backend_prefers_bundled():
    backend = (ROOT / "src/computer/backends/agent_desktop.py").read_text("utf-8")
    assert "runtime-agent-desktop" in backend
    assert "_bundled_candidates" in backend
