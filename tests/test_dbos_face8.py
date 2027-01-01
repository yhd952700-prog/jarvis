"""Face 8 guard: persistence = DBOS whole package, Temporal not second authority."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_dbos_pinned_and_temporal_not_installed():
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '"dbos==3.9.0"' in pyproject
    assert "temporalio" not in pyproject
    req = (ROOT / "packaging/ci-dbos-poc-requirements.txt").read_text(encoding="utf-8")
    assert "dbos==3.9.0" in req
    assert "--hash=sha256:" in req


def test_poc_and_ci_step_wired():
    poc = (ROOT / "scripts/dbos_durable_poc.py").read_text(encoding="utf-8")
    assert "os._exit(17)" in poc
    assert "step1" in poc
    wf = (ROOT / ".github/workflows/tools-verify.yml").read_text(encoding="utf-8")
    assert "ci-dbos-poc-requirements.txt" in wf
    assert "scripts/dbos_durable_poc.py" in wf


def test_notice_and_frontend_entry():
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    assert "DBOS (dbos 3.9.0, MIT" in notice
    durable = (ROOT / "src/workflow/durable.py").read_text(encoding="utf-8")
    assert "conductor_key=" not in durable
    assert "conductor_url=" not in durable
    gateway = (ROOT / "src/gateway/workflow.py").read_text(encoding="utf-8")
    assert "recovery-status" in gateway
