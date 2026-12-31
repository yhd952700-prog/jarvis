"""health159 guards: alert wiring deferred under lazy; routes failure honest."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / "src/gateway/main.py").read_text(encoding="utf-8")
HEALTH = (ROOT / "src/gateway/health.py").read_text(encoding="utf-8")


def test_alert_wiring_deferred_when_lazy():
    assert "def _install_alert_wiring" in MAIN
    assert 'name="jarvis-lazy-alerts"' in MAIN
    # marks live inside deferred function, not blocking lifespan yield
    fn = MAIN.split("def _install_alert_wiring", 1)[1].split("if _lazy_routes_enabled():", 1)[0]
    assert "install_execution_alert_binding" in fn
    assert "install_production_rules" in fn


def test_routes_failure_exposed_not_silent():
    assert "app.state.routes_failed = True" in MAIN
    assert '"routes_failed": routes_failed' in HEALTH
    assert "or routes_failed" in HEALTH
