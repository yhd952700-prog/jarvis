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
        run_command("echo hi", approved=True)


def test_status_never_echoes_domain(monkeypatch):
    monkeypatch.setenv(
        "OPEN_SANDBOX_DOMAIN", "secret-host.internal:8080")
    from src.common.opensandbox_runtime import opensandbox_status
    s = opensandbox_status()
    assert s["configured"] is True
    assert "domain" not in s
    assert "secret-host" not in repr(s)


def test_run_command_requires_egress_approval(monkeypatch):
    monkeypatch.setenv("OPEN_SANDBOX_DOMAIN", "host:8080")
    import pytest

    from src.common.opensandbox_runtime import run_command
    with pytest.raises(PermissionError, match="approval required"):
        run_command("echo hi")
    with pytest.raises(PermissionError, match="approval required"):
        run_command("echo hi", approved="yes")


def test_run_command_image_allowlist(monkeypatch):
    monkeypatch.delenv("OPEN_SANDBOX_ALLOWED_IMAGES", raising=False)
    import pytest

    from src.common.opensandbox_runtime import run_command
    with pytest.raises(PermissionError, match="not allowlisted"):
        run_command("echo hi", image="evil:latest", approved=True)
    monkeypatch.setenv(
        "OPEN_SANDBOX_ALLOWED_IMAGES", "alpine, python:3.12-slim")
    monkeypatch.delenv("OPEN_SANDBOX_DOMAIN", raising=False)
    with pytest.raises(RuntimeError, match="not configured"):
        run_command("echo hi", image="python:3.12-slim",
                    approved=True)


def test_run_command_timeout_validated():
    import pytest

    from src.common.opensandbox_runtime import run_command
    for bad in (0, -1, 301, float("inf"), float("nan"), True):
        with pytest.raises(ValueError, match="timeout_s"):
            run_command("echo hi", approved=True, timeout_s=bad)


def test_run_command_timeout_destroys_sandbox(monkeypatch):
    import sys
    import time
    import types

    import pytest

    import src.common.opensandbox_runtime as rt

    destroyed = []

    class _Commands:
        def run(self, command):
            time.sleep(5)

    class _Sandbox:
        commands = _Commands()

        def destroy(self):
            destroyed.append(True)

    fake = types.ModuleType("opensandbox")
    fake.SandboxSync = types.SimpleNamespace(
        create=lambda image: _Sandbox())
    monkeypatch.setitem(sys.modules, "opensandbox", fake)
    monkeypatch.setattr(
        rt, "opensandbox_status", lambda: {"executes": True})
    start = time.monotonic()
    with pytest.raises(TimeoutError, match="exceeded"):
        rt.run_command("sleep 5", approved=True, timeout_s=0.2)
    assert time.monotonic() - start < 2
    assert destroyed == [True]


def test_poc_install_hash_pinned():
    workflow = (
        ROOT / ".github/workflows/tools-verify.yml").read_text()
    assert ("pip install --require-hashes "
            "-r packaging/ci-opensandbox-poc-requirements.txt"
            in workflow)
    assert "pip install opensandbox==" not in workflow
    pins = (ROOT / "packaging"
            / "ci-opensandbox-poc-requirements.txt").read_text()
    assert "opensandbox==1.3.2" in pins
    assert "opensandbox-server==1.3.2" in pins
    assert pins.count("--hash=sha256:") > 100


def test_single_exit_and_pin():
    src = (ROOT / "src/common/opensandbox_runtime.py").read_text()
    assert "SandboxSync.create" in src
    assert "destroy()" in src
    pyproject = (ROOT / "pyproject.toml").read_text()
    assert '"opensandbox==1.3.2"' in pyproject
    poc = (ROOT / "scripts/opensandbox_poc.py").read_text()
    assert "opensandbox-server" in poc
    assert "jarvis-sandbox-ok" in poc
