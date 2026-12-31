"""Provider-check C guards (20261226): residual provider surfaces.

Metrics record/list, metrics app, ProviderConfig/error identity and
voice provider selection shapes judged via provider_value; garbage
never crashes with sqlite/Attribute errors, never rides as repr,
never reads as unlimited, and database URLs never echo secrets.
"""
import math

import pytest


def _repo():
    from src.api.providers_metrics import ProviderMetricsRepository

    return ProviderMetricsRepository("sqlite:///:memory:")


def _metric(**over):
    from src.api.providers_metrics import ProviderMetric

    base = dict(provider="openai", model="m",
                timestamp="2026-01-01T00:00:00Z",
                latency_ms=10.0, success_rate=0.9)
    base.update(over)
    return ProviderMetric(**base)


def test_metrics_record_shapes_rejected():
    repo = _repo()
    for over in (dict(provider=["sk-secret"]), dict(model=["m"]),
                 dict(timestamp=["t"]), dict(provider=""),
                 dict(provider="a\r\nFORGED"),
                 dict(latency_ms=math.nan), dict(latency_ms=math.inf),
                 dict(latency_ms=-5), dict(latency_ms="fast"),
                 dict(latency_ms=True), dict(latency_ms=[1])):
        with pytest.raises(ValueError):
            repo.record(_metric(**over))
    with pytest.raises(ValueError):
        repo.record({"provider": "x"})
    assert repo.count() == 0
    ok = repo.record(_metric())
    assert ok.provider == "openai" and ok.latency_ms == 10.0


def test_metrics_list_limit_and_stored_bad_rows():
    repo = _repo()
    for i in range(3):
        repo.record(_metric(model=f"m{i}"))
    assert len(repo.list_recent(limit=-1)) == 0
    assert len(repo.list_recent(limit=[5])) == 3  # garbage -> default
    assert len(repo.list_recent(limit=10 ** 30)) == 3  # clamped
    assert len(repo.list_recent(limit=2.5)) == 2
    repo._conn.execute(
        "INSERT INTO provider_metric_samples"
        " (provider,model,timestamp,latency_ms,success_rate)"
        " VALUES (?,?,?,?,?)",
        ("['sk-x']", "m", "t", "fast", 7.5))
    repo._conn.execute(
        "INSERT INTO provider_metric_samples"
        " (provider,model,timestamp,latency_ms,success_rate)"
        " VALUES (?,?,?,?,?)",
        ("ok", "m", "t", math.inf, 0.5))
    repo._conn.commit()
    rows = repo.list_recent(limit=10)
    assert [r["model"] for r in rows] == ["m2", "m1", "m0"]
    assert all(isinstance(r["latency_ms"], float) for r in rows)


def test_metrics_database_url_garbage_and_health_redaction():
    from src.api.providers_metrics import ProviderMetricsRepository

    for bad in (["sqlite:///:memory:"], 123):
        with pytest.raises(ValueError):
            ProviderMetricsRepository(bad)
    with pytest.raises(ValueError) as exc:
        ProviderMetricsRepository("postgres://user:hunter2@host/db")
    assert "hunter2" not in str(exc.value)

    from src.api.app import MetricsApplication

    app = MetricsApplication("sqlite:///./x.db?api_key=secret")
    assert "secret" not in app.health()["database_url"]
    assert "secret" not in app.ready()["database_url"]


def test_metrics_app_record_garbage_value_error():
    from src.api.app import MetricsApplication

    app = MetricsApplication("sqlite:///:memory:")
    for args, kw in ((("openai", "m", ["x"], 0.9), {}),
                     (("openai", "m", math.nan, 0.9), {}),
                     ((["sk"], "m", 10, 0.9), {}),
                     (("openai", "m", 10, 0.9), {"timestamp": ["t"]})):
        with pytest.raises(ValueError):
            app.record_metric(*args, **kw)
    assert app.list_metrics(limit=-1)["count"] == 0
    ok = app.record_metric("openai", "m", 10, 0.9)
    assert ok["metric"]["latency_ms"] == 10.0


def test_provider_config_and_error_identity_judged():
    from src.providers.llm_base import (
        ProviderConfig, ProviderNotConfiguredError)

    cfg = ProviderConfig(["n"], api_key=["sk-x"])
    assert cfg.name == "provider"
    assert cfg.api_key == ""
    cfg = ProviderConfig("openai", api_key="sk-real")
    assert cfg.name == "openai" and cfg.api_key == "sk-real"
    err = ProviderNotConfiguredError(["msg"], provider=["p"])
    assert "['" not in str(err)


def test_voice_provider_selection_shapes():
    from src.voice.providers import (
        _normalize_space_id, configured_provider, estimate_tts_cost_usd)

    for kind in (["tts"], 123, None, "bogus"):
        assert configured_provider(kind) == "local"
    assert configured_provider("tts") in {"local", "openai"}
    est = estimate_tts_cost_usd(["m"], 10)
    # Garbage model is unknown, not the cheaper tts-1: conservative
    # fallback price, never under-estimated.
    assert est["model"] == "unknown"
    assert est["price_basis"] == "fallback-highest-known"
    assert estimate_tts_cost_usd(None, 10)["model"] == "tts-1"
    with pytest.raises(ValueError):
        _normalize_space_id(["s"])
    assert _normalize_space_id("") == ""
    assert _normalize_space_id("global") == ""
    assert _normalize_space_id(" space-a ") == "space-a"
