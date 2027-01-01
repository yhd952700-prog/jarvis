"""Guard tests: OpenSandbox face single exit, fail-closed."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_status_fail_closed_without_domain(monkeypatch):
    monkeypatch.delenv("OPEN_SANDBOX_DOMAIN", raising=False)
    from src.common.opensandbox_runtime import opensandbox_status
    s = opensandbox_status()
    assert s["provider"] == "opensandbox"
    assert s["configured"] is False
    assert s["executes"] is False


def test_run_command_refuses_unconfigured(monkeypatch):
    monkeypatch.delenv("OPEN_SANDBOX_DOMAIN", raising=False)
    import pytest

    from src.common.opensandbox_runtime import run_command
    with pytest.raises(RuntimeError, match="not configured"):
        run_command("echo hi")


def test_single_exit_and_pin():
    src = (ROOT / "src/common/opensandbox_runtime.py").read_text()
    assert "SandboxSync.create" in src
    assert "destroy()" in src
    pyproject = (ROOT / "pyproject.toml").read_text()
    assert '"opensandbox==1.3.2"' in pyproject
    poc = (ROOT / "scripts/opensandbox_poc.py").read_text()
    assert "opensandbox-server" in poc
    assert "jarvis-sandbox-ok" in poc
