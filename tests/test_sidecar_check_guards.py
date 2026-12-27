"""sidecar-check guards: supervisor config/init/read shapes fail-closed."""
import math

import pytest

from src.dual_engine.supervisor import SidecarConfig, SidecarSupervisor


def test_config_node_executable_identity():
    for bad in ({"token": "x"}, b"node", "", "  ", "node\n--evil",
                "node\x00", 123, True):
        with pytest.raises(ValueError):
            SidecarConfig(node_executable=bad)
    cfg = SidecarConfig(node_executable="/usr/bin/node")
    assert cfg.node_resolution() == ("/usr/bin/node", "explicit")
    assert SidecarConfig().node_resolution()[1] in ("bundled", "system")


def test_config_paths_judged_and_normalized(tmp_path):
    for field in ("program_root", "server_entry"):
        for bad in ({"a": 1}, ["x"], 123, "", "a\nb", b"/tmp"):
            with pytest.raises(ValueError):
                SidecarConfig(**{field: bad})
    cfg = SidecarConfig(program_root=str(tmp_path),
                        server_entry=str(tmp_path / "server.ts"))
    assert cfg.resolved_program_root() == tmp_path
    assert cfg.resolved_entry() == tmp_path / "server.ts"
    cfg2 = SidecarConfig(program_root=tmp_path)
    assert cfg2.resolved_program_root() == tmp_path


def test_config_budgets_capped():
    with pytest.raises(ValueError):
        SidecarConfig(max_restarts=10**18)
    with pytest.raises(ValueError):
        SidecarConfig(health_probe_max_failures=10**18)
    cfg = SidecarConfig(max_restarts=5)
    assert math.isfinite(cfg.effective_restart_window_s())


def test_supervisor_init_shapes():
    for bad in ({"x": 1}, False, "cfg", 123):
        with pytest.raises(TypeError):
            SidecarSupervisor(bad)
    with pytest.raises(TypeError):
        SidecarSupervisor(on_state_change="x")
    with pytest.raises(TypeError):
        SidecarSupervisor(global_estop_check="false")
    sup = SidecarSupervisor(SidecarConfig(),
                            on_state_change=lambda s: None,
                            global_estop_check=lambda: False)
    assert sup.status()["state"] == "not_started"


def test_cold_start_setter_judged():
    sup = SidecarSupervisor()
    for bad in ({"token": "x"}, float("nan"), float("inf"), -1, "5", True):
        with pytest.raises(ValueError):
            sup.cold_start_ms = bad
    sup.cold_start_ms = 12.5
    sup.cold_start_ms = None


def test_diagnostics_and_last_error_read_clean():
    sup = SidecarSupervisor()
    sup._diagnostics.append((0, {"token": "secret"}))
    sup._diagnostics.append((0, "real line"))
    sup._diagnostics.append(("bad", "seq garbage"))
    assert sup.diagnostics() == ["real line", "seq garbage"]
    sup._last_error = {"token": "secret"}
    assert sup.status()["last_error"] is None
    sup._last_error = "boom"
    assert sup.status()["last_error"] == "boom"
