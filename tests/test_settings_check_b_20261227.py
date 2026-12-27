"""settings-check-b guards: reminder-settings contract + account
stored keys + log retention model fail closed."""
import pytest

from src.common.settings_value import judged_account_settings
from src.dual_engine.reminder_settings_judgement import (
    ReminderSettingsClient,
    ReminderSettingsContractError,
    ReminderSettingsRefusalError,
    SidecarUnavailableError,
    build_request,
    envelope_space_id,
    sidecar_transport,
    unwrap_response,
)

SECRET = {"api_key": "SECRET123"}


def test_envelope_and_build_judged():
    assert envelope_space_id(SECRET) == "global_legacy"
    assert envelope_space_id("x" * 100000) == "global_legacy"
    assert envelope_space_id(" space-1 ") == "space-1"
    with pytest.raises(ReminderSettingsContractError) as e:
        build_request(["shape"], "global_legacy", {})
    assert "SECRET" not in str(e.value)
    with pytest.raises(ReminderSettingsContractError) as e:
        build_request("evilSECRET", "global_legacy", {})
    assert "evilSECRET" not in str(e.value)
    with pytest.raises(ReminderSettingsContractError):
        build_request("shape", "global_legacy", "abc")
    req = build_request("shape", "global_legacy", dict(SECRET, ok=1))
    assert req["params"] == {"ok": 1}
    with pytest.raises(Exception):
        build_request("shape", SECRET, {})


def test_unwrap_judged():
    with pytest.raises(ReminderSettingsContractError):
        unwrap_response(["x"])
    with pytest.raises(ReminderSettingsContractError) as e:
        unwrap_response({"ok": False,
                         "error": {"name": SECRET, "message": SECRET}})
    assert "SECRET123" not in str(e.value)
    with pytest.raises(ReminderSettingsRefusalError) as e:
        unwrap_response({"ok": False, "error": {
            "name": "ReminderSettingsCoreError", "reason": "bad",
            "message": "m", "params": dict(SECRET, keep=2)}})
    assert e.value.params == {"keep": 2}
    assert unwrap_response({"ok": True, "result": 3}) == 3


def test_client_and_sidecar_fail_closed():
    def boom(request):
        raise RuntimeError("SECRET123")
    with pytest.raises(SidecarUnavailableError) as e:
        ReminderSettingsClient(boom).call("shape", "global_legacy", {})
    assert "SECRET123" not in str(e.value)

    reached = []

    class Sidecar:
        def call(self, *a, **k):
            reached.append((a, k))
            return ["x"]

    transport = sidecar_transport(Sidecar())
    with pytest.raises(SidecarUnavailableError):
        transport({"space_id": SECRET, "method": ["x"],
                   "params": "abc"})
    assert reached == []
    with pytest.raises(SidecarUnavailableError):
        transport({"space_id": "global_legacy", "method": "shape",
                   "params": {}})

    class Refusing:
        def call(self, *a, **k):
            raise RuntimeError(
                "ReminderSettingsCoreError[bad]: nope SECRET123")

    out = sidecar_transport(Refusing())(
        {"space_id": "global_legacy", "method": "shape", "params": {}})
    assert out["error"]["reason"] == "bad"


def test_account_stored_keys_judged():
    raw = {"allow_self_registration": "false",
           "idle_lock_timeout_seconds": True,
           "evil_key": SECRET, "x" * 100000: 1}
    assert judged_account_settings(raw) == {}
    raw = {"allow_self_registration": False,
           "idle_lock_timeout_seconds": 300, "evil": 1}
    assert judged_account_settings(raw) == {
        "allow_self_registration": False,
        "idle_lock_timeout_seconds": 300}
    assert judged_account_settings(["x"]) == {}
