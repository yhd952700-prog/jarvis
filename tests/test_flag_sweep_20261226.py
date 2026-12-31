"""Flag sweep: env switches fail to their default, never garbage-ON."""


def test_env_flag_disabled_and_garbage(monkeypatch):
    from src.common.env_parse import env_flag
    monkeypatch.setenv("JARVIS_TEST_FLAG_SWEEP", "disabled")
    assert env_flag("JARVIS_TEST_FLAG_SWEEP") is False
    assert env_flag("JARVIS_TEST_FLAG_SWEEP", default=False) is False
    monkeypatch.setenv("JARVIS_TEST_FLAG_SWEEP", "garbage")
    # invalid falls to caller default, not ON
    assert env_flag("JARVIS_TEST_FLAG_SWEEP", default=False) is False
    assert env_flag("JARVIS_TEST_FLAG_SWEEP", default=True) is True
    monkeypatch.setenv("JARVIS_TEST_FLAG_SWEEP", "enabled")
    assert env_flag("JARVIS_TEST_FLAG_SWEEP", default=False) is True


def test_default_on_switches_recognize_disabled(monkeypatch):
    from src.gateway.skill_draft_chain import chain_enabled
    from src.integrations.paperclip.account_handle import (
        account_handle_enabled)
    from src.integrations.paperclip.budget_policy import budget_enabled
    from src.integrations.paperclip.task_dispatch import dispatch_enabled
    from src.integrations.openmausbot.creation_draft import (
        creation_draft_enabled)
    for env, fn in [
        ("JARVIS_SKILL_DRAFT_CHAIN_ENABLED", chain_enabled),
        ("JARVIS_PAPERCLIP_ACCOUNT_HANDLE_ENABLED",
         account_handle_enabled),
        ("JARVIS_PAPERCLIP_BUDGET_ENABLED", budget_enabled),
        ("JARVIS_PAPERCLIP_DISPATCH_ENABLED", dispatch_enabled),
        ("JARVIS_OPENMAUSBOT_CREATION_DRAFT_ENABLED",
         creation_draft_enabled),
    ]:
        monkeypatch.delenv(env, raising=False)
        assert fn() is True, env
        monkeypatch.setenv(env, "disabled")
        assert fn() is False, env
        monkeypatch.setenv(env, "garbage")
        assert fn() is True, env  # default-on, invalid -> default


def test_host_confirm_stored_false_string(monkeypatch, tmp_path):
    import json
    from src.ai.host_command import confirm
    path = tmp_path / "confirm.json"
    # Only a real JSON false disables confirmation; a stored
    # string "false" is tampered/garbage shape and fails strict
    # (confirm-check 2026-12-27), never silently disarms it.
    path.write_text(json.dumps({"confirmation_enabled": "false"}))
    monkeypatch.setenv(confirm.SETTINGS_FILE_ENV, str(path))
    monkeypatch.delenv(confirm.ENV_VAR, raising=False)
    assert confirm.stored_enabled() is True
    path.write_text(json.dumps({"confirmation_enabled": False}))
    assert confirm.stored_enabled() is False
    path.write_text(json.dumps({"confirmation_enabled": "garbage"}))
    assert confirm.stored_enabled() is True  # fail strict
