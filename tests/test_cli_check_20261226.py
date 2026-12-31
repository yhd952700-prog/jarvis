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

# --- cli-check-b: memory/cost/org/solution/benchmark/backup residual ---

def test_cli_b_dataclass_shapes_no_secret_repr():
    from src.cli.memory_commands import CliMemoryEntry, CliMemoryType
    from src.cli.cost_commands import BudgetAlert, CliBudget
    from src.cli.org_commands import Member, OrgRole, Team
    from src.cli.solution_commands import SolutionDeployment, SolutionTemplate
    from src.cli.benchmark_commands import BenchmarkRun, BenchmarkType
    from src.cli.backup_commands import CliBackupRecord, CliBackupType
    bad = [
        lambda: CliMemoryEntry("i", {"token": "SECRET"}, CliMemoryType.EPISODIC),
        lambda: CliMemoryEntry(["i"], "c", "episodic"),
        lambda: CliMemoryEntry("i", "c", CliMemoryType.EPISODIC, tags="abc"),
        lambda: CliMemoryEntry("i", "c", CliMemoryType.EPISODIC, importance=float("nan")),
        lambda: CliMemoryEntry("i", "c", CliMemoryType.EPISODIC, metadata=[1]),
        lambda: CliBudget({"token": "SECRET"}, 1.0, "monthly"),
        lambda: CliBudget("b", float("inf"), "monthly"),
        lambda: CliBudget("b", 1.0, ["monthly"], alerts="abc"),
        lambda: BudgetAlert(["a"], "80"),
        lambda: BudgetAlert("a", 80.0, triggered="false"),
        lambda: Team(["t"], {"token": "SECRET"}),
        lambda: Team("t", "n", member_ids="abc"),
        lambda: Member("m", ["n"], OrgRole.LEAD),
        lambda: Member("m", "n", "lead"),
        lambda: Member("m", "n", OrgRole.LEAD, capacity_pct=float("inf"), is_agent="false"),
        lambda: SolutionTemplate("s", {"token": "SECRET"}, "d", "c", "1"),
        lambda: SolutionTemplate("s", "n", "d", "c", "1", tags="abc", config_schema=[1]),
        lambda: SolutionDeployment("d", "s", ["n"]),
        lambda: SolutionDeployment("d", "s", "n", status="deployed", config=[1]),
        lambda: BenchmarkRun(["r"], {"token": "SECRET"}, BenchmarkType.PERFORMANCE),
        lambda: BenchmarkRun("r", "n", "performance", duration_ms=float("nan"), baseline="false"),
        lambda: CliBackupRecord(["b"], CliBackupType.FULL, ["config"]),
        lambda: CliBackupRecord("b", "full", "config", size_bytes="x", encrypted="false"),
    ]
    for make in bad:
        with pytest.raises(ValueError) as e:
            make()
        assert "SECRET" not in str(e.value)

def test_cli_b_dataclass_valid_shapes_still_ok():
    from src.cli.memory_commands import CliMemoryEntry, CliMemoryType
    from src.cli.cost_commands import CliBudget
    from src.cli.org_commands import Member, OrgRole, Team
    from src.cli.solution_commands import SolutionDeployment, SolutionTemplate
    from src.cli.benchmark_commands import BenchmarkRun, BenchmarkType
    from src.cli.backup_commands import CliBackupRecord, CliBackupType
    assert CliMemoryEntry("i", "", CliMemoryType.META, category="").content == ""
    assert CliBudget("b", 0, "daily").amount == 0
    assert Team("t", "n").member_ids == []
    assert Member("m", "n", OrgRole.LEAD, email="").is_agent is False
    assert SolutionTemplate("s", "n", "", "c", "1").tags == []
    assert SolutionDeployment("d", "s", "n").config == {}
    assert BenchmarkRun("r", "n", BenchmarkType.COST).baseline is False
    assert CliBackupRecord("b", CliBackupType.FULL, []).size_bytes == 0

def test_cli_b_handle_unknown_and_args_no_secret_repr(capsys):
    import argparse
    from src.cli.memory_commands import MemoryCommandManager, handle_memory_command
    from src.cli.cost_commands import CostReportManager, handle_cost_command
    from src.cli.org_commands import OrgManager, handle_org_command
    from src.cli.solution_commands import SolutionManager, handle_solution_command
    from src.cli.benchmark_commands import BenchmarkManager, handle_benchmark_command
    from src.cli.backup_commands import BackupCommandManager, handle_backup_command
    cases = [
        (handle_memory_command, "memory_command", MemoryCommandManager()),
        (handle_cost_command, "cost_command", CostReportManager()),
        (handle_org_command, "org_command", OrgManager()),
        (handle_solution_command, "solution_command", SolutionManager()),
        (handle_benchmark_command, "benchmark_command", BenchmarkManager()),
        (handle_backup_command, "backup_command", BackupCommandManager()),
    ]
    for handle, attr, manager in cases:
        assert handle({"x": 1}, manager) == 1
        assert handle(argparse.Namespace(**{attr: {"token": "SECRET"}}), manager) == 1
    assert "SECRET" not in capsys.readouterr().out

def test_cli_b_handle_file_and_json_shapes(capsys):
    import argparse
    from src.cli.memory_commands import MemoryCommandManager, handle_memory_command
    from src.cli.solution_commands import SolutionManager, handle_solution_command
    m = MemoryCommandManager()
    assert handle_memory_command(argparse.Namespace(
        memory_command="export", category=None, output={"token": "SECRET"}), m) == 1
    assert handle_memory_command(argparse.Namespace(
        memory_command="import", file={"token": "SECRET"}), m) == 1
    assert handle_memory_command(argparse.Namespace(
        memory_command="add", metadata={"token": "SECRET"}, content="c",
        type="episodic", category="g", tags=None, importance=0.5), m) == 1
    assert handle_solution_command(argparse.Namespace(
        solution_command="deploy", config={"token": "SECRET"},
        solution_id="s", name="n"), SolutionManager()) == 1
    assert "SECRET" not in capsys.readouterr().out

def test_cli_b_backup_manager_init_shapes(tmp_path):
    from src.cli.backup_commands import BackupCommandManager
    for kwargs in (
        {"backup_dir": {"token": "SECRET"}},
        {"data_dir": ["x"]},
        {"source_paths": "abc"},
        {"source_paths": {("token", "SECRET"): tmp_path}},
        {"source_paths": {"config": {"token": "SECRET"}}},
    ):
        with pytest.raises(ValueError) as e:
            BackupCommandManager(**kwargs)
        assert "SECRET" not in str(e.value)
    ok = BackupCommandManager(backup_dir=str(tmp_path / "b"),
                              data_dir=tmp_path / "d",
                              source_paths={"config": tmp_path / "c"})
    assert ok._backup_dir == tmp_path / "b"
