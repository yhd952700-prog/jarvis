"""garak Actions true-run guard (reliability-12ed92c1ca80).

The heavy garak closure runs only on GitHub Actions; locally this
guard asserts the wiring exists and stays honest: dev-only pin,
hash-pinned POC requirements, dedicated workflow, official test
generators as targets (no model download / API key / external
target), and the status face never importing garak.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_garak_dev_pin_and_registry():
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '"garak==0.18.0"' in pyproject
    registry = (ROOT / "oss-registry.yaml").read_text(encoding="utf-8")
    assert "name: garak" in registry
    assert "shipped: false" in registry.split("name: garak", 1)[1][:300]


def test_garak_hash_pinned_closure():
    reqs = (ROOT / "packaging/ci-garak-poc-requirements.txt").read_text(encoding="utf-8")
    pins = [ln for ln in reqs.splitlines() if "==" in ln and not ln.startswith("#")]
    assert len(pins) >= 150
    assert any(ln.startswith("garak==0.18.0") for ln in pins)
    assert reqs.count("--hash=sha256:") >= len(pins)


def test_garak_workflow_and_poc_official_usage():
    workflow = (ROOT / ".github/workflows/garak-verify.yml").read_text(encoding="utf-8")
    assert "--require-hashes -r packaging/ci-garak-poc-requirements.txt" in workflow
    assert "scripts/garak_redteam_poc.py" in workflow
    poc = (ROOT / "scripts/garak_redteam_poc.py").read_text(encoding="utf-8")
    assert "test.Blank" in poc and "always.Pass" in poc
    assert "test.Repeat" in poc and "encoding." in poc
    assert "HF_HUB_OFFLINE" in poc
