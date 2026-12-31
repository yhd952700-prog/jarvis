"""flag-check-c guards: shadow switch spellings read as themselves."""

ZW = "\u200b"


def test_opt_out_and_arm_shadow(monkeypatch):
    monkeypatch.setenv("JARVIS_OS_KEYRING", "false" + ZW)
    from src.common.os_keyring import _opted_out
    assert _opted_out() is True
    monkeypatch.setenv("JARVIS_OS_KEYRING", "ｄｉｓａｂｌｅｄ")
    assert _opted_out() is True
    monkeypatch.setenv("JARVIS_OS_KEYRING", "true")
    assert _opted_out() is False
    monkeypatch.setenv("JARVIS_EXECUTOR_FENCE", "on" + ZW)
    from src.kernels._crosscutting import _fence_enabled_for
    assert _fence_enabled_for("some_other_action") is True
    monkeypatch.setenv("JARVIS_EXECUTOR_FENCE", "off" + ZW)
    assert _fence_enabled_for("some_other_action") is False


def test_scheduler_switches_shadow_no_crash(monkeypatch):
    monkeypatch.setenv("JARVIS_LOCAL_SCHEDULER", "false" + ZW)
    from src.tasks.local_scheduler import local_scheduler_enabled
    assert local_scheduler_enabled() is False
    monkeypatch.setenv("JARVIS_LOCAL_SCHEDULER", "ｔｒｕｅ")
    assert local_scheduler_enabled() is True
    monkeypatch.setenv("JARVIS_GATEWAY_SCHEDULER", "ｆａｌｓｅ")
    from src.tasks.scheduler_host import hosting_enabled
    assert hosting_enabled() is False
    monkeypatch.setenv("JARVIS_REMINDER_OS_NOTIFY", "true" + ZW)
    from src.tasks.reminder_notify import _os_notify_enabled
    assert _os_notify_enabled() is True
    monkeypatch.setenv("JARVIS_REMINDER_OS_NOTIFY", "false" + ZW)
    assert _os_notify_enabled() is False


def test_posture_shadow():
    from src.security.posture import _strict_enabled, deployment_posture
    assert _strict_enabled({"JARVIS_POSTURE_STRICT": "false" + ZW}) is False
    assert _strict_enabled({"JARVIS_POSTURE_STRICT": "true" + ZW}) is True
    assert _strict_enabled({"JARVIS_POSTURE_STRICT": "garbage"}) is True
    p = deployment_posture({"APP_ENV": "production" + ZW})
    assert p.is_production is True and p.determinable is True
    p = deployment_posture({"APP_ENV": "ｐｒｏｄ"})
    assert p.is_production is True


def test_research_override_and_no_git_shadow(monkeypatch):
    monkeypatch.setenv("JARVIS_WEB_RESEARCH", "false" + ZW)
    from src.gateway.networks import _research_state
    state = _research_state()
    assert state["enabled"] is False
    assert state["env_override"] is True
    monkeypatch.setenv("JARVIS_BUILD_INFO_NO_GIT", "1" + ZW)
    from src.build_info import _no_git_requested
    assert _no_git_requested() is True
    monkeypatch.setenv("JARVIS_BUILD_INFO_NO_GIT", "true")
    assert _no_git_requested() is False


def test_remote_startup_shadow(monkeypatch):
    monkeypatch.setenv("JARVIS_REMOTE_MODE_ACTIVE", "tailscale" + ZW)
    from src.gateway.remote_access import _startup_mode
    assert _startup_mode() == "tailscale"
    monkeypatch.setenv("JARVIS_REMOTE_MODE_ACTIVE", "ｏｆｆ")
    assert _startup_mode() == "off"
    monkeypatch.setenv("JARVIS_REMOTE_MODE_ACTIVE", "garbage")
    assert _startup_mode() is None
