"""Lint/security cluster13 guard: environment routing must fail closed.

``get_config`` compared the raw environment string, so ``"prod"`` (a
production value in ``src.security.posture``), ``"Production"``,
``" production "`` and any typo silently fell through to the
development config: debug on, TLS off, known hardcoded dev secrets --
and ``get_development_config`` clobbered env-supplied secrets with
those published values, while ``validate()`` accepted them outside
development. Routing now normalizes like the posture resolver and
raises on unknown names; env secrets survive; known dev secrets do
not validate in staging/production.
"""
import pytest

from config.production.config import (
    Environment,
    get_config,
    get_development_config,
    get_production_config,
)


@pytest.mark.parametrize(
    "name", ["prod", "Production", "PRODUCTION", " production ", "production"])
def test_production_spellings_route_to_production(name, monkeypatch):
    monkeypatch.delenv("JWT_SECRET_KEY", raising=False)
    config = get_config(name)
    assert config.environment == Environment.PRODUCTION
    assert config.debug is False
    assert config.security.jwt_secret_key != "dev-secret-key-change-in-production"


@pytest.mark.parametrize("name", ["stagingg", "produciton", "", "test", 123])
def test_unknown_environment_fails_closed(name):
    with pytest.raises(ValueError):
        get_config(name)


def test_dev_spellings_and_staging_preserved():
    assert get_config("dev").environment == Environment.DEVELOPMENT
    assert get_config("Development").environment == Environment.DEVELOPMENT
    assert get_config(" staging ").environment == Environment.STAGING


def test_development_config_keeps_env_secrets(monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "real-env-secret")
    monkeypatch.setenv("ENCRYPTION_MASTER_KEY", "real-env-encryption")
    monkeypatch.setenv("API_KEY_MASTER_KEY", "real-env-api")
    config = get_development_config()
    assert config.security.jwt_secret_key == "real-env-secret"
    assert config.security.encryption_master_key == "real-env-encryption"
    assert config.security.api_key_master_key == "real-env-api"


def test_known_dev_secrets_do_not_validate_outside_development(monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "dev-secret-key-change-in-production")
    monkeypatch.setenv("ENCRYPTION_MASTER_KEY", "dev-encryption-key-32-bytes-long!!")
    monkeypatch.setenv("API_KEY_MASTER_KEY", "dev-api-key-master-32-bytes-long!")
    issues = get_production_config().validate()
    assert sum("known development secret" in issue for issue in issues) == 3
    # The same values remain acceptable in development itself.
    assert not any(
        "known development secret" in issue
        for issue in get_development_config().validate())
