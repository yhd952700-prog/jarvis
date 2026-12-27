"""CLI check guards 2026-12-26: entry/audit/status/agent/health shapes."""
import pytest

def test_main_argv_shape():
    from src.cli import main
    for bad in ("health", [["health"]], [123], ["health\x00"], 123):
        with pytest.raises((ValueError, SystemExit)):
            main(bad)

def test_audit_db_readonly_no_uri_injection(tmp_path):
    from src.cli import _run_audit_detect
    target = tmp_path / "nope.db"
    with pytest.raises(Exception):
        _run_audit_detect(str(target) + "?mode=rwc#")
    assert not target.exists()
    for bad in (["x"], "", None, 123):
        with pytest.raises(ValueError):
            _run_audit_detect(bad)

def test_status_shapes():
    from src.cli.status_commands import fetch_status_from_gateway, render_status_text
    for bad in ([], "x", None, {"gateway": "x"}, {"gateway": {"status": "ok"}, "unknown_fields": "abc"}):
        with pytest.raises(ValueError):
            render_status_text(bad)
    for url, token in ((["http://x"], None), ("ftp://x", None), ("http://127.0.0.1:9", "a\r\nInjected: 1"), ("", None)):
        with pytest.raises(ValueError):
            fetch_status_from_gateway(url, token)

def test_agent_shapes_no_secret_repr():
    from src.cli.agent_commands import AgentManager, AgentRecord
    m = AgentManager()
    with pytest.raises(ValueError) as e:
        m.create_agent(name=["x"], role={"token": "SECRET"})
    assert "SECRET" not in str(e.value)
    with pytest.raises(ValueError):
        m.create_agent(name="x", role="r", config=["SECRET"])
    for bad in (["x"], {"token": "SECRET"}, "", None):
        with pytest.raises(ValueError) as e:
            m.get_agent(bad)
        assert "SECRET" not in str(e.value)
    with pytest.raises(ValueError):
        m.list_agents(limit="x")
    with pytest.raises(ValueError):
        AgentRecord(agent_id=["x"], name="x", role="r")

def test_health_shapes():
    from src.cli.health_commands import ComponentHealth, CliHealthStatus, HealthChecker
    h = HealthChecker()
    with pytest.raises(ValueError):
        h.set_component_status(["x"], "healthy")
    with pytest.raises(ValueError) as e:
        h.set_component_status("process", {"token": "SECRET"})
    assert "SECRET" not in str(e.value)
    with pytest.raises(ValueError):
        h.get_history(limit="x")
    with pytest.raises(ValueError):
        h.get_history(hours=-1)
    with pytest.raises(ValueError):
        ComponentHealth(name=["x"], status=CliHealthStatus.HEALTHY)
    with pytest.raises(ValueError):
        ComponentHealth(name="x", status="healthy", response_time_ms=float("nan"))
