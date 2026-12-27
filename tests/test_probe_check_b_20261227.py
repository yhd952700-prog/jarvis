"""probe-check-b guards: probe verdict backfill judged fail-closed."""
import os
import pytest
from src.common import dependency_probe, pid_probe
from src.dual_engine import dependency_probe_judgement as dep_j
from src.dual_engine import pid_probe_judgement as pid_j


def seq(monkeypatch, mod, verdicts):
    it = iter(verdicts)
    monkeypatch.setattr(mod, "judge", lambda *a, **k: next(it))


def test_pid_fake_dead_and_garbage_verdict_rejected(monkeypatch):
    seq(monkeypatch, pid_j, [{"action": "dead"}])
    with pytest.raises(TypeError):
        pid_probe.pid_is_alive(424242)
    seq(monkeypatch, pid_j, ["dead"])
    with pytest.raises(TypeError):
        pid_probe.pid_is_alive(424242)
    seq(monkeypatch, pid_j, [{"action": {"api_key": "SECRETX"}}])
    with pytest.raises(TypeError) as e:
        pid_probe.pid_is_alive(424242)
    assert "SECRETX" not in str(e.value)
    seq(monkeypatch, pid_j,
        [{"action": "raise", "source": {"api_key": "SECRETX"}}])
    with pytest.raises(TypeError) as e:
        pid_probe.pid_is_alive(424242)
    assert "SECRETX" not in str(e.value)
    # posix probe ok fact, fake dead with extra secret key
    seq(monkeypatch, pid_j, [{"action": "continue"},
                             {"action": "continue"},
                             {"action": "posix"},
                             {"action": "dead", "api_key": "SECRETX"}])
    with pytest.raises(TypeError):
        pid_probe.pid_is_alive(424242)
    # platform fact posix, fake windows branch
    seq(monkeypatch, pid_j, [{"action": "continue"},
                             {"action": "continue"},
                             {"action": "windows"}])
    if os.name != "nt":
        with pytest.raises(TypeError):
            pid_probe.pid_is_alive(424242)


def test_pid_legit_verdicts_pass(monkeypatch):
    seq(monkeypatch, pid_j, [{"action": "continue"},
                             {"action": "alive"}])
    assert pid_probe.pid_is_alive(os.getpid()) is True
    seq(monkeypatch, pid_j, [{"action": "dead"}])
    assert pid_probe.pid_is_alive(0) is False


def test_dependency_fake_verdicts_rejected(monkeypatch):
    monkeypatch.setattr(dependency_probe.importlib.util, "find_spec",
                        lambda name: object())
    seq(monkeypatch, dep_j, [{"action": "missing"}] * 5)
    with pytest.raises(TypeError):
        dependency_probe.missing_dependencies()
    monkeypatch.setattr(dependency_probe.importlib.util, "find_spec",
                        lambda name: None)
    seq(monkeypatch, dep_j, [{"action": "present"}] * 5)
    with pytest.raises(TypeError):
        dependency_probe.missing_dependencies()
    # nonempty missing, fake healthy
    seq(monkeypatch, dep_j,
        [{"action": "missing"}] * 5 + [{"action": "healthy"}])
    with pytest.raises(TypeError):
        dependency_probe.dependency_health_check()
    # blocking first entry, fake continue/no_block
    monkeypatch.setattr(
        dependency_probe.importlib.util, "find_spec",
        lambda name: None if name == "casbin" else object())
    seq(monkeypatch, dep_j,
        [{"action": "missing"}] + [{"action": "present"}] * 4
        + [{"action": "degraded"}, {"action": "continue"},
           {"action": "continue"}, {"action": "no_block"}])
    with pytest.raises(TypeError):
        dependency_probe.dependency_health_check()
    # extra secret key verdict
    seq(monkeypatch, dep_j,
        [{"action": "missing", "api_key": "SECRETX"}])
    with pytest.raises(TypeError) as e:
        dependency_probe.missing_dependencies()
    assert "SECRETX" not in str(e.value)


def test_dependency_legit_verdicts_pass(monkeypatch):
    monkeypatch.setattr(dependency_probe.importlib.util, "find_spec",
                        lambda name: object())
    seq(monkeypatch, dep_j,
        [{"action": "present"}] * 5 + [{"action": "healthy"}])
    assert dependency_probe.dependency_health_check()["status"] \
        == "healthy"
    monkeypatch.setattr(
        dependency_probe.importlib.util, "find_spec",
        lambda name: None if name == "casbin" else object())
    seq(monkeypatch, dep_j,
        [{"action": "missing"}] + [{"action": "present"}] * 4
        + [{"action": "degraded"}, {"action": "continue"},
           {"action": "blocks"}])
    result = dependency_probe.dependency_health_check()
    assert result["status"] == "degraded"
    assert result["blocks_readiness"] is True
