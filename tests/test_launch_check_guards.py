import importlib.util

import scripts.start_jarvis as sj


def _li():
    spec = importlib.util.spec_from_file_location(
        "li_guard", "scripts/launch_installed.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_arg_api_port_garbage_falls_back():
    li = _li()
    for bad in ("0", "-1", "99999", "abc", "8080.0"):
        assert li._arg_api_port(["--api-port", bad]) == 8080
        assert li._arg_api_port([f"--api-port={bad}"]) == 8080
    assert li._arg_api_port(["--api-port", "9090"]) == 9090


def test_port_in_use_garbage_no_crash_no_fake():
    assert sj._port_in_use("127.0.0.1", True) is True  # garbage = occupied/fail-closed
    assert sj._port_in_use("127.0.0.1", "x") is True
    assert sj._port_in_use({"secret": 1}, 18080) is True


def test_wait_timeout_garbage_bounded(monkeypatch):
    from src.common.launch_value import judged_wait_timeout
    assert judged_wait_timeout(float("nan")) == 60.0
    assert judged_wait_timeout(float("inf")) == 60.0
    assert judged_wait_timeout(-5) == 60.0
    assert judged_wait_timeout("30") == 60.0
    assert judged_wait_timeout(99999) == 3600.0
    assert judged_wait_timeout(30) == 30.0


def test_spawn_garbage_never_spawns():
    import pytest
    for cmd in ("echo hi", [], [123], [{"secret": 1}], None):
        with pytest.raises((ValueError, TypeError)):
            sj._spawn(cmd, sj.ROOT, "x")
    with pytest.raises((ValueError, TypeError)):
        sj._spawn(["echo"], {"secret": 1}, "x")


def test_write_current_url_garbage_no_write(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    assert sj._write_current_url(True, "http://x") is None
    assert sj._write_current_url(99999, {"secret": 1}) is None
    assert not (tmp_path / "config" / "current_url.txt").exists()


def test_require_available_port_garbage():
    import pytest
    with pytest.raises(sj.PortUnavailable):
        sj._require_available_port("127.0.0.1", "x", "网关", "--api-port")
    assert sj._require_available_port("127.0.0.1", 0, "网关", "--api-port") == 0
