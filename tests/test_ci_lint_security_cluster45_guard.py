"""Phoenix must not phone home when its profile is enabled.

Cluster44 disabled the phone-home defaults of Grafana, Loki, Tempo
and Qdrant, but the census missed Phoenix: self-hosted Phoenix
enables web-analytics telemetry by default and loads external
resources (fonts, analytics scripts) unless both switches are off.
The service is profile-gated and loopback-only on the host side;
enabling it must not silently start egress. Census every shipped
compose file: any Phoenix service must carry both opt-outs. Floors
stop the census from going green by deletion.
"""
import pathlib

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
COMPOSE = sorted(ROOT.glob("docker-compose*.yml")) + sorted(
    ROOT.glob("infra/*/docker-compose.yml"))
PHOENIX_ENV = {
    "PHOENIX_TELEMETRY_ENABLED": "false",
    "PHOENIX_ALLOW_EXTERNAL_RESOURCES": "false",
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


def test_phoenix_services_disable_telemetry_and_external_resources():
    assert len(COMPOSE) >= 11
    phoenix = 0
    for path in COMPOSE:
        doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        for name, service in (doc.get("services") or {}).items():
            service = service or {}
            image = str(service.get("image") or "")
            if not image.startswith("arizephoenix/phoenix"):
                continue
            phoenix += 1
            env = _env_map(service)
            for key, want in PHOENIX_ENV.items():
                assert env.get(key) == want, (
                    f"{path.name}:{name} {key}={env.get(key)!r} "
                    f"want {want!r} (phone-home default)")
    assert phoenix >= 1


def test_no_compose_file_reenables_phoenix_telemetry():
    for path in COMPOSE:
        text = path.read_text(encoding="utf-8")
        assert "PHOENIX_TELEMETRY_ENABLED=true" not in text, path
        assert "PHOENIX_ALLOW_EXTERNAL_RESOURCES=true" not in text, path
