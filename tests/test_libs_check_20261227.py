"""libs-check guards: jarvis-core residual shapes fail closed."""
import asyncio
import sys
import types
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "libs/jarvis-core/src"))


def _stub(name, **attrs):
    mod = types.ModuleType(name)
    for key, value in attrs.items():
        setattr(mod, key, value)
    sys.modules[name] = mod
    return mod


@pytest.fixture()
def libs(monkeypatch):
    calls = {}

    def retry(**kw):
        calls["retry"] = kw
        return lambda fn: fn

    _stub("tenacity", retry=retry,
          stop_after_attempt=lambda n: ("stop", n),
          wait_exponential=lambda **kw: ("wait", kw),
          wait_random_exponential=lambda **kw: ("wait_random", kw),
          retry_if_exception_type=lambda *a: None)
    started = []

    class _Metric:
        def __init__(self, *a, **k):
            pass

    _stub("prometheus_client", Counter=_Metric, Gauge=_Metric,
          Histogram=_Metric,
          start_http_server=lambda port: started.append(port))
    _stub("structlog",
          processors=types.SimpleNamespace(
              TimeStamper=lambda **k: "ts", add_log_level="lvl",
              JSONRenderer=lambda: "json", format_exc_info="exc"),
          configure=lambda **k: calls.update(structlog=k),
          stdlib=types.SimpleNamespace(LoggerFactory=lambda: "factory"))

    class BaseSettings:
        def __init__(self, **kw):
            for key, value in kw.items():
                setattr(self, key, value)

    _stub("pydantic_settings", BaseSettings=BaseSettings,
          SettingsConfigDict=lambda **kw: kw)
    for name in list(sys.modules):
        if name == "jarvis_core" or name.startswith("jarvis_core."):
            del sys.modules[name]
    import jarvis_core.config as config
    import jarvis_core.health as health
    import jarvis_core.logging as logging_mod
    import jarvis_core.metrics as metrics
    import jarvis_core.retry as retry_mod
    return types.SimpleNamespace(
        calls=calls, started=started, config=config, health=health,
        logging=logging_mod, metrics=metrics, retry=retry_mod)


def test_retry_params_judged_and_jitter_real(libs):
    for kw in (dict(stop_attempt_number=0), dict(stop_attempt_number=-5),
               dict(stop_attempt_number=True),
               dict(stop_attempt_number=10 ** 9),
               dict(wait_min=-1), dict(wait_min=float("nan")),
               dict(wait_max=float("inf")), dict(wait_min=10, wait_max=1),
               dict(exponential_base=0), dict(exponential_base=-2),
               dict(jitter="false")):
        with pytest.raises(ValueError):
            libs.retry.retry_with_backoff(**kw)
    libs.retry.retry_with_backoff(jitter=True)
    assert libs.calls["retry"]["wait"][0] == "wait_random"
    libs.retry.retry_with_backoff(jitter=False)
    assert libs.calls["retry"]["wait"][0] == "wait"


def test_safe_execute_no_async_fake_success(libs):
    async def coro():
        return 42

    with pytest.raises(TypeError):
        libs.retry.safe_execute(coro)
    with pytest.raises(TypeError):
        libs.retry.safe_execute(123)
    assert libs.retry.safe_execute(lambda: 7) == 7


def test_metrics_port_judged_and_double_start(libs):
    for bad in (True, 0, -1, 99999, "8000", None, 80.5):
        with pytest.raises(ValueError):
            libs.metrics.start_metrics_server(bad)
    assert libs.started == []
    assert libs.metrics.start_metrics_server(9100) is True
    assert libs.metrics.start_metrics_server(9100) is False
    assert libs.started == [9100]


def test_health_real_latency_no_error_echo(libs):
    result = asyncio.run(libs.health.health_check(all_checks="false"))
    assert result["status"] == "degraded"  # garbage flag fails closed (all)
    for check in result["checks"]:
        assert "secret" not in str(check)
        if check["ok"]:
            assert isinstance(check["latency_ms"], float)
        else:
            assert check["error"].isidentifier()  # type name only


def test_config_no_hardcoded_credentials_or_open_host(libs):
    settings = libs.config.JarvisSettings()
    assert settings.postgres_dsn == ""
    assert settings.redis_url == ""
    assert settings.secret_key == ""
    assert settings.host == "127.0.0.1"
    for kw in (dict(port=99999), dict(port=True), dict(prometheus_port=0),
               dict(access_token_expire_minutes=-1),
               dict(algorithm="none"), dict(algorithm=["HS256"])):
        with pytest.raises(ValueError):
            libs.config.JarvisSettings(**kw)


def test_logging_level_judged(libs):
    libs.logging.configure_logging(level="warning")
    assert libs.calls["structlog"]
    with pytest.raises(ValueError):
        libs.logging.configure_logging(level=["INFO", "secret"])


def test_package_surface_real(libs):
    import jarvis_core
    from jarvis_core.main import main

    assert callable(jarvis_core.configure_logging)
    assert callable(jarvis_core.start_metrics_server)
    assert main() == 0
