"""Langflow 面守卫：状态如实、钉版整套、权威冲突登记、不假绿。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_status_honest():
    from src.common.langflow_status import langflow_status
    st = langflow_status()
    assert st["licence"] == "MIT" or "MIT" in str(st)
    assert "464" in str(st)
    assert "zero self-built" in str(st)


def test_not_installed_critical_blocker():
    pyproject = (ROOT / "pyproject.toml").read_text()
    assert "langflow==1.14.1" not in pyproject
    assert "CVE-2026-120506" in (
        ROOT / "src/common/langflow_status.py").read_text()
    assert not (ROOT / "packaging/ci-langflow-poc-requirements.txt").exists()


def test_poc_removed_until_upstream_fix():
    assert not (ROOT / "scripts/langflow_poc.py").exists()
    doc = (ROOT / "docs/OSS-FACE-REPLACEMENT-20261231.md").read_text()
    assert "53116331354" in doc and "预检 15 项" in doc
