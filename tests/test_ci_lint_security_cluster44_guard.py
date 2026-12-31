"""Shipped observability/infra containers must not phone home.

Grafana, Loki, Tempo and Qdrant all default to sending anonymous
usage statistics upstream (stats.grafana.org / Qdrant), Grafana also
checks for updates every 10 minutes and loads Gravatar avatars. The
stacks are loopback-only on the host side; the containers must not
egress on their own either. Census every shipped compose file: any
Grafana/Qdrant service must carry the opt-out env, and the shipped
Loki/Tempo configs must disable reporting. Floors stop the census
from going green by deletion.
"""
import pathlib

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
COMPOSE = sorted(ROOT.glob("docker-compose*.yml")) + sorted(
    ROOT.glob("infra/*/docker-compose.yml"))
GRAFANA_ENV = {
    "GF_ANALYTICS_REPORTING_ENABLED": "false",
    "GF_ANALYTICS_CHECK_FOR_UPDATES": "false",
    "GF_ANALYTICS_CHECK_FOR_PLUGIN_UPDATES": "false",
    "GF_SECURITY_DISABLE_GRAVATAR": "true",
}


def _env_map(service):
    env = service.get("environment") or []
    if isinstance(env, dict):
        return {str(k): str(v) for k, v in env.items()}
    out = {}
    for item in env:
        key, _, value = str(item).partition("=")
        out[key] = value
    return out


def _services():
    for path in COMPOSE:
        doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        for name, service in (doc.get("services") or {}).items():
            yield path, name, service or {}


def test_grafana_and_qdrant_services_disable_telemetry():
    assert len(COMPOSE) >= 11
    grafana = qdrant = 0
    for path, name, service in _services():
        image = str(service.get("image") or "")
        env = _env_map(service)
        if image.startswith("grafana/grafana"):
            grafana += 1
            for key, want in GRAFANA_ENV.items():
                assert env.get(key) == want, (
                    f"{path.name}:{name} {key}={env.get(key)!r} "
                    f"want {want!r} (phone-home default)")
        if image.startswith("qdrant/qdrant"):
            qdrant += 1
            assert env.get("QDRANT__TELEMETRY_DISABLED") == "true", (
                f"{path.name}:{name} Qdrant telemetry not disabled")
    assert grafana >= 1 and qdrant >= 2


def test_loki_and_tempo_configs_disable_reporting():
    loki = yaml.safe_load(
        (ROOT / "configs/observability/loki.yml").read_text(
            encoding="utf-8"))
    assert (loki.get("analytics") or {}).get(
        "reporting_enabled") is False
    tempo = yaml.safe_load(
        (ROOT / "configs/observability/tempo.yaml").read_text(
            encoding="utf-8"))
    assert (tempo.get("usage_report") or {}).get(
        "reporting_enabled") is False
    # No shipped config may turn reporting back on anywhere.
    configs = [p for p in (ROOT / "configs").rglob("*")
               if p.suffix in (".yml", ".yaml")]
    assert len(configs) >= 8
    for path in configs:
        assert "reporting_enabled: true" not in path.read_text(
            encoding="utf-8"), path
