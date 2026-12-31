"""Flag residual: garbage defaults/hooks/off-words never read ON."""


def test_parse_bool_garbage_default_never_on(monkeypatch):
    from src.common.bool_value import parse_bool
    from src.common.env_parse import env_flag
    assert parse_bool("garbage", "false") is False
    assert parse_bool(None, 1) is False
    assert parse_bool(None, True) is True
    assert parse_bool("true", "false") is True
    monkeypatch.setenv("JARVIS_FLAG_CHECK_X", "garbage")
    assert env_flag("JARVIS_FLAG_CHECK_X", "false") is False
    assert env_flag("JARVIS_FLAG_CHECK_X", True) is True


def test_bool_fact_bounded_and_surrogate():
    from src.common.bool_value import _fact, parse_bool_or_none
    assert _fact("x" * 100000)["kind"] == "invalid"
    assert _fact(" true ")["kind"] == "word"
    assert parse_bool_or_none("\ud800true") is None


def test_truthy_in_exact_only():
    from src.common.env_parse import truthy_in

    class Evil:
        def __str__(self):
            return "true"

    class EvilSet(set):
        def __contains__(self, item):
            return True

    assert truthy_in("true", {"true"}) is True
    assert truthy_in(Evil(), {"true"}) is False
    assert truthy_in(["true"], {"true"}) is False
    assert truthy_in("anything", EvilSet()) is False
    assert truthy_in("x" * 100000, {"true"}) is False


def test_probe_and_failures_off_words():
    from src.common.checkpoint_value import failures_present
    from src.common.integration_value import probe_value_ok
    for word in ("off", "disabled", "none", "null", "no"):
        assert probe_value_ok(word) is False, word
    assert probe_value_ok("ok") is True
    assert probe_value_ok([]) is True
    assert probe_value_ok(object()) is False
    for word in ("off", "disabled", "no"):
        assert failures_present(word) is False, word
    assert failures_present("disk full") is True
    assert failures_present("x" * 100000) is True


def test_env_optin_switches_use_authority(monkeypatch):
    # Ad-hoc word tables converged: garbage/off never ON,
    # explicit on-words still ON.
    from src.evaluation.golden_gate import (
        ENFORCE_ENV, golden_gate_enforced)
    from src.gateway.account_backup import (
        REMOTE_EXPORT_ENV, remote_export_enabled)
    from src.gateway.local_proof import (
        TRUSTED_LAUNCH_ENV, trusted_launch)
    for env, fn in [
        (ENFORCE_ENV, golden_gate_enforced),
        (REMOTE_EXPORT_ENV, remote_export_enabled),
        (TRUSTED_LAUNCH_ENV, trusted_launch),
    ]:
        monkeypatch.delenv(env, raising=False)
        assert fn() is False, env
        monkeypatch.setenv(env, "disabled")
        assert fn() is False, env
        monkeypatch.setenv(env, "garbage")
        assert fn() is False, env
        monkeypatch.setenv(env, "true")
        assert fn() is True, env
