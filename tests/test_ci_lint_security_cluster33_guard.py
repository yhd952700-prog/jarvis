"""Production master keys must fail closed at compose interpolation.

The hardening series bound ports to loopback, removed known
credential defaults and made postgres/redis/grafana/qdrant refuse to
start without a secret from the environment. The prod api service
already refuses to start without JWT_SECRET_KEY (``:?`` interpolation,
with a comment saying compose must reject rather than boot empty) --
but the three master keys right below it used bare ``${VAR}``
interpolation, so an unset variable expanded to empty with only a
warning and production booted anyway: ENCRYPTION_MASTER_KEY and
API_KEY_MASTER_KEY empty (config/production/config.py validate()
says both must be set in production) and the human-identities
integrity key empty, which its own comment says rejects every
identity row so nobody can log in or approve. All three now use the
same ``:?`` fail-closed shape as JWT_SECRET_KEY.

Registered exceptions, each fail-closed downstream or by design:
JARVIS_METRICS_TOKEN empty keeps the metrics endpoint 403, and the
profile-gated infra postgres/redis empty defaults are refused by the
postgres image / redis wrapper command respectively.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROD = ROOT / "docker-compose.prod.yml"
SECRET_ENV = re.compile(
    r"^\s*-\s*\"?([A-Z_]*(?:PASSWORD|SECRET|TOKEN|_KEY)[A-Z_]*)=(\$\{[^}]*\})",
    re.M,
)
EXCEPTIONS = {
    # Empty token keeps /v1/metrics/prometheus fail-closed (403).
    "JARVIS_METRICS_TOKEN",
    # Profile-gated infra services: postgres image refuses empty
    # password init, redis wrapper exits on empty password.
    "POSTGRES_PASSWORD",
    "REDIS_PASSWORD",
}
REQUIRED = {
    "JWT_SECRET_KEY",
    "ENCRYPTION_MASTER_KEY",
    "API_KEY_MASTER_KEY",
    "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY",
}


def test_prod_secret_env_fails_closed():
    text = PROD.read_text()
    found = dict(SECRET_ENV.findall(text))
    # Path-valued settings are not secrets.
    found = {k: v for k, v in found.items()
             if not k.endswith(("_FILE", "_STORE"))}
    assert REQUIRED <= set(found), (
        f"prod secret env missing: {sorted(REQUIRED - set(found))}")
    bad = [f"{name}={value}" for name, value in sorted(found.items())
           if name not in EXCEPTIONS and ":?" not in value]
    assert not bad, "prod secrets not fail-closed: " + "; ".join(bad)
