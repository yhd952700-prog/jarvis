"""Backend-five batch 3 shard B negative tests: ComputerLease
(Rakazo model), sandbox policy (OpenClaw pure algorithms), per-Space
desktop switch default-off, unified guard always-ask registry."""
import shutil
from pathlib import Path

import pytest

from src.computer.guard import (
    ALWAYS_ASK_KINDS, Guard, check_page_state, is_always_ask,
    requires_approval)
from src.computer.lease import (
    ComputerLeaseRegistry, ComputerState, LeaseError, damage_recovery,
    is_abandoned_claim)
from src.computer.sandbox_policy import (
    SandboxPolicyError, plan_mounts, sanitize_env_vars, split_bind_spec,
    validate_sandbox_security)


class Clock:
    def __init__(self):
        self.now = 1_000_000.0

    def __call__(self):
        return self.now


@pytest.fixture()
def registry(tmp_path):
    clock = Clock()
    reg = ComputerLeaseRegistry(str(tmp_path / "leases.db"), clock=clock)
    reg.clock = clock
    yield reg
    reg.close()


def _acquire(reg, **kw):
    kw.setdefault("company_id", "co1")
    kw.setdefault("space_id", "space-a")
    kw.setdefault("bot_id", "bot1")
    kw.setdefault("backend_kind", "sandbox")
    return reg.acquire(**kw)


# ---------------------------------------------------------- lease core
def test_missing_space_fails_closed(registry):
    with pytest.raises(LeaseError) as e:
        _acquire(registry, space_id="")
    assert e.value.reason == "space_missing"
    assert registry.is_space_desktop_enabled("") is False


def test_local_desktop_default_off_then_per_space_on(registry):
    with pytest.raises(LeaseError) as e:
        _acquire(registry, backend_kind="local")
    assert e.value.reason == "space_desktop_disabled"
    # Enabling another Space does not open this one.
    registry.set_space_desktop_enabled("space-b", True, company_id="co1")
    with pytest.raises(LeaseError):
        _acquire(registry, backend_kind="local")
    registry.set_space_desktop_enabled("space-a", True, company_id="co1")
    lease = _acquire(registry, backend_kind="local")
    assert lease.state is ComputerState.RUNNING
    # Turning it back off refuses further actions immediately.
    registry.set_space_desktop_enabled("space-a", False)
    with pytest.raises(LeaseError) as e2:
        registry.assert_action_allowed(
            lease.computer_id, space_id="space-a", bot_id="bot1")
    assert e2.value.reason == "space_desktop_disabled"


def test_cross_space_action_and_acquire_denied(registry):
    lease = _acquire(registry)
    with pytest.raises(LeaseError) as e:
        registry.assert_action_allowed(
            lease.computer_id, space_id="space-b", bot_id="bot1")
    assert e.value.reason == "cross_space"
    with pytest.raises(LeaseError) as e2:
        _acquire(registry, space_id="space-b", bot_id="bot2",
                 computer_id=lease.computer_id, switch=True)
    assert e2.value.reason == "cross_space"


def test_expired_lease_action_and_renew_denied(registry):
    lease = _acquire(registry, ttl_seconds=60)
    registry.clock.now += 61
    with pytest.raises(LeaseError) as e:
        registry.assert_action_allowed(
            lease.computer_id, space_id="space-a", bot_id="bot1")
    assert e.value.reason == "lease_expired"
    with pytest.raises(LeaseError) as e2:
        registry.renew(lease.computer_id, space_id="space-a", bot_id="bot1")
    assert e2.value.reason == "lease_expired"
    # Re-acquire after expiry works and bumps the fence.
    again = _acquire(registry, computer_id=lease.computer_id)
    assert again.fence == lease.fence + 1


def test_one_bot_one_lease_and_explicit_switch(registry):
    first = _acquire(registry)
    with pytest.raises(LeaseError) as e:
        _acquire(registry)  # second computer, same Bot
    assert e.value.reason == "bot_already_leased"
    second = _acquire(registry, switch=True)
    assert second.computer_id != first.computer_id
    assert registry.get(first.computer_id).state is ComputerState.STOPPED


def test_foreign_holder_busy_until_explicit_switch(registry):
    lease = _acquire(registry)
    with pytest.raises(LeaseError) as e:
        _acquire(registry, bot_id="bot2", computer_id=lease.computer_id)
    assert e.value.reason == "computer_busy"
    taken = _acquire(registry, bot_id="bot2",
                     computer_id=lease.computer_id, switch=True)
    assert taken.bot_id == "bot2" and taken.fence == lease.fence + 1


def _idle_client():
    # Real Node -> TS idle core; no mock decision path.
    from src.dual_engine.computer import ComputerIdleClient, node_oneshot_transport

    ts_core = (Path(__file__).resolve().parents[2]
               / "sidecar" / "src" / "computer-idle.ts")
    if shutil.which("node") is None or not ts_core.exists():
        pytest.skip("dual-engine Node runtime / TS idle core not present")
    return ComputerIdleClient(node_oneshot_transport(ts_core))


def test_idle_sweep_wake_and_quarantine_replacement(registry):
    idle_client = _idle_client()
    lease = _acquire(registry, ttl_seconds=3600)
    registry.clock.now += 901
    assert registry.idle_sweep(idle_client=idle_client, env={}) == [lease.computer_id]
    with pytest.raises(LeaseError):
        registry.assert_action_allowed(
            lease.computer_id, space_id="space-a", bot_id="bot1")
    woken = registry.wake(lease.computer_id, space_id="space-a",
                          bot_id="bot1", idle_client=idle_client)
    assert woken.state is ComputerState.RUNNING
    registry.transition(lease.computer_id, ComputerState.QUARANTINED,
                        space_id="space-a", bot_id="bot1")
    with pytest.raises(LeaseError) as e:
        registry.wake(lease.computer_id, space_id="space-a", bot_id="bot1",
                      idle_client=idle_client)
    assert e.value.reason == "cannot_wake"
    fresh = registry.replace(lease.computer_id, space_id="space-a",
                             bot_id="bot1")
    assert fresh.computer_id != lease.computer_id
    assert registry.get(lease.computer_id).state is ComputerState.REPLACED


def test_illegal_transition_and_pure_recovery_rules(registry):
    lease = _acquire(registry)
    with pytest.raises(LeaseError) as e:
        registry.transition(lease.computer_id, ComputerState.BOOTING,
                            space_id="space-a", bot_id="bot1")
    assert e.value.reason == "illegal_transition"
    assert damage_recovery(healthy_save_after_recovery=False,
                           already_auto_recovered=True,
                           fresh=True) == "quarantine"
    assert damage_recovery(healthy_save_after_recovery=True,
                           already_auto_recovered=True,
                           fresh=True) == "destroy"
    assert damage_recovery(healthy_save_after_recovery=True,
                           already_auto_recovered=True,
                           fresh=False) == "stop"
    assert is_abandoned_claim(None, 10**9) is False  # fail closed
    assert is_abandoned_claim(0.0, 301.0) is True


# ------------------------------------------------------- sandbox policy
def test_bind_spec_windows_drive_letter():
    assert split_bind_spec(r"C:\work\space:/data:ro",
                           space_id="space-test",
                           allow_windows_container_path=True) == (
        r"C:\work\space", "/data", "ro")
    assert split_bind_spec("/host/path:/data", space_id="space-test") == ("/host/path", "/data", "")
    assert split_bind_spec("no-separator", space_id="space-test") is None


@pytest.mark.parametrize("bind", [
    "/etc:/data", "/etc/passwd:/data", "/proc:/data",
    "/var/run/docker.sock:/data", "/run/docker.sock:/data",
    "/root:/data", "/:/data", "relative/path:/data",
    "/home/u/.ssh:/data", "/home/u/.aws/credentials:/data",
    "/home/u:/data",
])
def test_dangerous_binds_rejected(bind):
    with pytest.raises(SandboxPolicyError):
        plan_mounts([bind], home_dir="/home/u", space_id="space-test")


def test_bind_outside_space_root_and_reserved_target_rejected(tmp_path):
    inside = tmp_path / "space-a"
    inside.mkdir()
    plan = plan_mounts([f"{inside}:/data:ro"],
                       allowed_roots=[str(inside)], space_id="space-test")
    assert plan[0].read_only is True
    with pytest.raises(SandboxPolicyError) as e:
        plan_mounts(["/tmp/other-space:/data"],
                    allowed_roots=[str(inside)], space_id="space-test")
    assert e.value.reason in ("bind_outside_allowed_roots", "bind_blocked")
    with pytest.raises(SandboxPolicyError) as e2:
        plan_mounts([f"{inside}:/workspace"],
                    allowed_roots=[str(inside)], space_id="space-test")
    assert e2.value.reason == "reserved_container_target"
    with pytest.raises(SandboxPolicyError):
        plan_mounts([f"{inside}:/data", f"{inside}:/data"],
                    allowed_roots=[str(inside)], space_id="space-test")


def test_env_sanitization_strips_secrets():
    result = sanitize_env_vars({
        "PATH": "/usr/bin", "LANG": "en_US.UTF-8",
        "OPENAI_API_KEY": "sk-x", "AWS_SECRET_ACCESS_KEY": "x",
        "MY_TOKEN": "x", "DB_PASSWORD": "x", "PLAIN": "ok",
        "BLOB": "A" * 100, "NUL": "a\x00b",
    }, space_id="space-test")
    assert result.allowed == {"PATH": "/usr/bin",
                              "LANG": "en_US.UTF-8", "PLAIN": "ok"}
    assert {"OPENAI_API_KEY", "AWS_SECRET_ACCESS_KEY", "MY_TOKEN",
            "DB_PASSWORD", "BLOB", "NUL"} <= set(result.blocked)
    strict = sanitize_env_vars({"PATH": "/usr/bin", "PLAIN": "ok"},
                               strict=True, space_id="space-test")
    assert strict.allowed == {"PATH": "/usr/bin"}


def test_validate_sandbox_security_hard_rejections(tmp_path):
    for cfg, reason in [
        ({"privileged": True}, "privileged_forbidden"),
        ({"cap_add": ["SYS_ADMIN"]}, "dangerous_capability"),
        ({"devices": ["/dev/kvm"]}, "device_passthrough_forbidden"),
        ({"seccomp_profile": "unconfined"}, "seccomp_profile_unconfined"),
        ({"network_mode": "host"}, "network_mode_blocked"),
        ({"network_mode": "container:other"}, "network_mode_blocked"),
        ({"binds": ["/etc:/data"]}, "bind_blocked"),
    ]:
        with pytest.raises(SandboxPolicyError) as e:
            validate_sandbox_security(cfg, space_id="space-test")
        assert e.value.reason == reason, cfg
    ok = validate_sandbox_security(
        {"binds": [f"{tmp_path}:/data:ro"],
         "env": {"PATH": "/usr/bin", "SECRET_KEY": "x"},
         "network_mode": "none"},
        allowed_roots=[str(tmp_path)], space_id="space-test")
    assert ok["env"] == {"PATH": "/usr/bin"}
    assert ok["blocked_env"] == ["SECRET_KEY"]


def test_plugin_sandbox_manager_rejects_dangerous_bind_and_env():
    from src.plugins.sandbox.backends.manager import SandboxBackendManager

    manager = SandboxBackendManager(enable_docker=False)
    result = manager.execute(
        "exec-test-1", ["true"], volumes={"/etc": "/data"},
        environment={"PATH": "/usr/bin"}, space_id="space-test")
    assert result.success is False
    assert result.backend_info["policy_reason"] == "bind_blocked"


# ------------------------------------------------------------ guard/gate
def test_always_ask_registry_never_automated_kinds():
    for kind in ("purchase", "login_fill", "sudo", "host_access"):
        assert kind in ALWAYS_ASK_KINDS
        assert is_always_ask(kind) and requires_approval(kind)
    assert requires_approval("mouse_click")
    assert not requires_approval("screenshot")
    with pytest.raises(Exception) as e:
        check_page_state({"url": "https://x/captcha", "title": "",
                          "text": ""})
    assert getattr(e.value, "reason", "") == "captcha_detected"
    # Unified Guard still fail-closed on empty allowlist.
    from src.automation.contracts import ActionRequest

    decision = Guard(allowlist=()).check(
        ActionRequest(session_id="s", step_no=1, action="open",
                      target_ref="notepad"), None)
    assert decision.allowed is False
    assert decision.reason == "allowlist_empty"


def test_automation_gate_space_default_off_and_per_space_on(registry):
    from src.automation.gate import AutomationGate

    env = {"JARVIS_AUTOMATION_ENABLED": "1",
           "JARVIS_AUTOMATION_BACKEND": "fake"}
    gate = AutomationGate(
        env=env,
        space_desktop_checker=registry.is_space_desktop_enabled)
    meta = {"kind": "human"}
    assert gate.evaluate("owner", metadata=meta).allowed is False
    closed = gate.evaluate("owner", metadata=meta, space_id="space-a")
    assert closed.allowed is False and "space_closed" in closed.reason
    registry.set_space_desktop_enabled("space-a", True)
    opened = gate.evaluate("owner", metadata=meta, space_id="space-a")
    assert opened.allowed is True and opened.space_open is True
    other = gate.evaluate("owner", metadata=meta, space_id="space-b")
    assert other.allowed is False


def test_desktop_service_default_off_then_space_on(tmp_path):
    from src.ai.desktop_control.service import (
        DesktopSessionService, SpaceDesktopDisabledError)

    reg = ComputerLeaseRegistry(str(tmp_path / "svc.db"))
    svc = DesktopSessionService(
        whitelist_check=lambda bot, tool: True, computer_registry=reg)
    with pytest.raises(SpaceDesktopDisabledError) as e:
        svc.start_session(bot_key="bot1", actor="owner")
    assert e.value.reason == "space_missing"
    with pytest.raises(SpaceDesktopDisabledError) as e2:
        svc.start_session(bot_key="bot1", actor="owner",
                          space_id="space-a")
    assert e2.value.reason == "space_desktop_disabled"
    reg.set_space_desktop_enabled("space-a", True, company_id="co1")
    sess = svc.start_session(bot_key="bot1", actor="owner",
                             space_id="space-a", company_id="co1")
    assert sess["space_id"] == "space-a" and sess["computer_id"]
    out = svc.execute(sess["session_id"], "wait", {"seconds": 0})
    assert out["status"] == "executed"
    with pytest.raises(Exception) as e3:
        svc.execute(sess["session_id"], "purchase", {})
    assert getattr(e3.value, "reason", "") == "always_ask_not_automated"
    svc.close_session(sess["session_id"])
    assert reg.get(sess["computer_id"]).state is ComputerState.STOPPED
    reg.close()
