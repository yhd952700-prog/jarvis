"""observe-check guards: boot/production/death residual shapes fail-closed."""
from src.observability import boot_report as b
from src.observability import death_report as d
from src.observability import production as p


def test_boot_path_and_key_garbage():
    assert "SECRET" not in b.display_path({"token": "SECRET"})
    assert b.display_path("/a/b/c", tail="x").endswith("/c")
    assert b.key_fingerprint({"k": "SECRET"}) == "none"
    assert b.key_fingerprint(12345678) == "none"
    assert b.key_fingerprint("real-key-123").startswith("sha256:")
    assert "SECRET" not in b.fold_local_paths({"token": "SECRET"})
    assert b.path_kind({"token": "SECRET"}) == "missing"
    assert "SECRET" not in b.exc_text("SECRET error")
    assert b.free_bytes({"token": "SECRET"}) is None


def test_boot_port_garbage():
    assert b.port_bindable("127.0.0.1", "9999") is False
    assert b.port_bindable("127.0.0.1", True) is False
    assert b.port_bindable("127.0.0.1", 99999) is False
    assert b.port_state({"token": "SECRET"}, 9999) == (False, "occupied")
    assert b.port_bindable("127.0.0.1", 0) is False


def test_boot_degraded_garbage_no_secret():
    b.reset_degraded()
    b.add_degraded({"token": "SECRET"}, {"p": 1}, {"m": 2}, {"a": 3})
    rows = b.degraded_components()
    assert rows and "SECRET" not in str(rows)
    b.clear_degraded({"token": "SECRET"})
    b.reset_degraded()


def test_production_garbage():
    assert p.prometheus_enabled("SECRET") is True
    assert p.prometheus_enabled({"JARVIS_PROMETHEUS_METRICS": "false"}) is False
    rep = p.validate_production_config(
        {"SECRET_KEY": {"token": "LEAKME"}, "APP_ENV": 123})
    assert rep.critical_count >= 1
    assert "LEAKME" not in str(rep.to_dict())
    # strict only real True
    p.validate_production_config({}, strict="false")
    sub = p.check_subsystems("abc")
    assert sub.to_dict()["total"] == 0
    sub = p.check_subsystems(
        [("a",), ({"token": "SECRET"}, "os", "getcwd"), ("b", "os", 123)])
    assert "SECRET" not in str(sub.to_dict())


def test_death_garbage():
    assert "SECRET" not in d.render_summary("SECRET")
    assert "SECRET" not in d.render_summary(
        {"name": {"token": "SECRET"}, "death": "x", "command": "rm",
         "log_tail": [{"token": "SECRET"}], "diagnosis": {"evidence": "x"}})
    assert d.tail_log("/etc/hosts", lines={"x": 1}) == []
    assert d.read_sample_file({"token": "SECRET"}) is None
    assert d.latest_report("/tmp", "../../etc/passwd") is None
    assert d.latest_report({"token": "SECRET"}, "x") is None
