"""Pi 面守卫：选一证据、钉版、重活 Actions、状态如实。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_status_honest():
    from src.common.pi_harness_status import pi_harness_status
    st = pi_harness_status()
    assert st["licence"] == "MIT"
    assert st["pinned_version"] == "1.11.0"
    assert st["runs_pi"] is False
    assert "cline" in st["note"]
    assert "zero self-built" in st["note"]
    assert "NOT_VERIFIED" in st["note"]


def test_heavy_poc_on_actions_only():
    wf = (ROOT / ".github/workflows/pi-verify.yml").read_text()
    assert "npm ci --ignore-scripts --prefix packaging/ci-npm-pi" in wf
    manifest = (ROOT / "packaging/ci-npm-pi/package.json").read_text()
    assert '"@earendil-works/pi-coding-agent": "1.11.0"' in manifest
    assert "--ignore-scripts" in wf
    assert "24.24.0" in wf
    poc = (ROOT / "scripts/pi_harness_poc.py").read_text()
    assert "get_state" in poc
    assert "NOT_VERIFIED" in poc
    assert "PI_SKIP_VERSION_CHECK" in poc
    # Relative bin path must be resolved before run(cwd=tmp)
    # (run 53307613053 FileNotFoundError).
    assert "Path(pi).resolve()" in poc


def test_registered_not_runtime():
    doc = (ROOT / "docs/OSS-FACE-REPLACEMENT-20261231.md").read_text()
    assert "Pi 编码 harness" in doc
    notice = (ROOT / "NOTICE.md").read_text()
    assert "pi-coding-agent 1.11.0" in notice
    registry = (ROOT / "oss-registry.yaml").read_text()
    assert "name: pi-coding-agent" in registry
