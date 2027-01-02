"""飞书CLI面守卫：官方整套钉版、重活Actions、无真账号不假绿。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_status_honest():
    from src.common.feishu_cli_status import feishu_cli_status
    st = feishu_cli_status()
    assert st["licence"] == "MIT"
    assert st["pinned_version"] == "1.0.102"
    assert st["runs_feishu_cli"] is False
    assert st["approval_required"] is True
    assert "zero self-built" in st["note"]
    assert "NOT_VERIFIED" in st["note"]
    assert "no real account" in st["note"]


def test_heavy_poc_on_actions_only():
    wf = (ROOT / ".github/workflows/feishu-cli-verify.yml").read_text()
    assert "npm ci --ignore-scripts --prefix packaging/ci-npm-feishu-cli" in wf
    manifest = (ROOT / "packaging/ci-npm-feishu-cli/package.json").read_text()
    assert '"@larksuite/cli": "1.0.102"' in manifest
    assert "24.24.0" in wf
    poc = (ROOT / "scripts/feishu_cli_poc.py").read_text()
    assert "auth" in poc
    assert "NOT_VERIFIED" in poc
    assert "fail closed" in poc


def test_registered_not_runtime():
    doc = (ROOT / "docs/OSS-FACE-REPLACEMENT-20261231.md").read_text()
    assert "飞书官方 CLI" in doc
    notice = (ROOT / "NOTICE.md").read_text()
    assert "@larksuite/cli 1.0.102" in notice
    registry = (ROOT / "oss-registry.yaml").read_text()
    assert "name: lark-cli" in registry
