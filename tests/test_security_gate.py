"""Security gate wiring: report shape, honest missing, fake-secret plant."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location(
    "security_gate", ROOT / "scripts" / "security_gate.py")
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


def test_pins_and_config_present():
    assert gate.BANDIT_PIN == "bandit==1.9.4"
    assert gate.PIP_AUDIT_PIN == "pip-audit==2.10.1"
    assert (ROOT / ".gitleaks.toml").exists()
    ci = (ROOT / ".github/workflows/ci.yml").read_text()
    assert "security_gate.py" in ci
    assert "gitleaks" in ci.lower()


def test_missing_tool_is_honest_not_pass(monkeypatch):
    monkeypatch.setattr(gate.shutil, "which", lambda _: None)
    for result in (gate.scan_bandit(ROOT), gate.scan_pip_audit(ROOT),
                   gate.scan_gitleaks(ROOT)):
        assert result["status"] == "missing"
        assert result["findings"] is None


def test_fake_secret_plant_detected_or_tool_missing():
    result = gate.self_test_fake_secret(ROOT)
    assert result["self_test"] == "fake-secret"
    if result["status"] == "ok":
        assert result["findings"] >= 1
        # Locations only -- never the secret value.
        assert "AKIA" not in json.dumps(result)
    else:
        assert result["status"] == "missing"
