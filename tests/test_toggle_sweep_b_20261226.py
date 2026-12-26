"""Toggle sweep B: remaining hand-rolled switches recognize disabled."""


def test_audit_default_on_switches_recognize_disabled(monkeypatch):
    from src.kernels.audit import (
        _backup_settings, _retention_settings, _storage_settings)
    for env, fn, key in [
        ("JARVIS_AUDIT_RETENTION_ENABLED", _retention_settings, "enabled"),
        ("JARVIS_AUDIT_AUTO_VACUUM_MIGRATE", _storage_settings, "migrate"),
        ("JARVIS_AUDIT_BACKUP_ENABLED", _backup_settings, "enabled"),
    ]:
        monkeypatch.delenv(env, raising=False)
        assert fn()[key] is True, env
        monkeypatch.setenv(env, "disabled")
        assert fn()[key] is False, env
        monkeypatch.setenv(env, "disable")
        assert fn()[key] is False, env
        monkeypatch.setenv(env, "garbage")
        assert fn()[key] is True, env  # default-on, invalid -> default


def test_other_default_on_switches_recognize_disabled(monkeypatch):
    from src.ai.model_config import _migration_skipped, MODEL_CONFIG_MIGRATE_ENV
    from src.ai.vault_runtime import vault_runtime_enabled, ENV_FLAG
    from src.automation.observe import observation_enabled, OBSERVE_ENV
    monkeypatch.setenv(MODEL_CONFIG_MIGRATE_ENV, "disabled")
    assert _migration_skipped() is True
    monkeypatch.setenv(ENV_FLAG, "disabled")
    assert vault_runtime_enabled() is False
    assert observation_enabled({OBSERVE_ENV: "disabled"}) is False
    assert observation_enabled({OBSERVE_ENV: "disable"}) is False
    assert observation_enabled({}) is True


def test_bool_authority_enable_disable_words():
    from src.common.bool_value import parse_bool
    assert parse_bool("enable", False) is True
    assert parse_bool("disable", True) is False
    assert parse_bool("garbage", True) is True
