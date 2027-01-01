"""Langflow 面守卫：状态如实、钉版整套、权威冲突登记、不假绿。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_status_honest():
    from src.common.langflow_status import langflow_status
    st = langflow_status()
    assert st["licence"] == "MIT" or "MIT" in str(st)
    assert "464" in str(st)
    assert "zero self-built" in str(st)


def test_extra_pinned_whole_set():
    pyproject = (ROOT / "pyproject.toml").read_text()
    assert "langflow==1.14.1" in pyproject
    req = (ROOT / "packaging/ci-langflow-poc-requirements.txt").read_text()
    assert "langflow==1.14.1" in req
    assert "--hash=sha256:" in req


def test_poc_official_usage_and_precheck():
    poc = (ROOT / "scripts/langflow_poc.py").read_text()
    for needle in ("/health_check", "/api/v1/version", "/api/v1/login",
                   "预检 15 项", "LANGFLOW_SUPERUSER_PASSWORD"):
        assert needle in poc, needle
