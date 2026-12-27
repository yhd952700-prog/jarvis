"""estop-check 20261226 guards."""
import threading
import time

import pytest

from src.automation.estop import EmergencyStop, HotkeyRegistration


def test_registered_requires_valid_combo():
    for combo in (None, ["ctrl"], "garbage!!!", "", 123, "ctrl+"):
        reg = HotkeyRegistration(registered=True, combo=combo)
        assert reg.registered is False and reg.combo is None, combo
    reg = HotkeyRegistration(registered=True, combo="ctrl+alt+f12")
    assert reg.registered is True and reg.combo == "ctrl+alt+f12"


def test_unregister_false_verdict_not_fake_success():
    class Reg:
        def register(self, combo):
            return True

        def unregister(self):
            return False

    estop = EmergencyStop(registrar=Reg())
    assert estop.register().registered is True
    result = estop.unregister()
    assert result["unregistered"] is False
    assert estop.registration is not None and estop.registration.registered


def test_modifier_release_false_verdict_not_released():
    estop = EmergencyStop(modifier_releaser=lambda key: False)
    cleanup = estop.clear_modifiers()
    assert cleanup["released"] == []
    assert len(cleanup["failures"]) == 4
    ok = EmergencyStop(modifier_releaser=lambda key: None)
    assert ok.clear_modifiers()["released"] == ["ctrl", "alt", "shift", "win"]


def test_garbage_registrar_and_releaser_refused():
    with pytest.raises(ValueError):
        EmergencyStop(registrar=123)
    with pytest.raises(ValueError):
        EmergencyStop(modifier_releaser="x")
    estop = EmergencyStop()
    assert estop.set_registrar(123) is False
    assert estop.register().reason == "no_hotkey_registrar_configured"


def test_empty_hotkeys_honest_reason():
    estop = EmergencyStop(registrar=lambda combo: True, hotkeys=[])
    reg = estop.register()
    assert reg.registered is False
    assert reg.reason == "no_hotkey_combinations_configured"


def test_concurrent_register_registers_once():
    calls = []

    def slow(combo):
        calls.append(combo)
        time.sleep(0.05)
        return True

    estop = EmergencyStop(registrar=slow)
    threads = [threading.Thread(target=estop.register) for _ in range(3)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(calls) == 1
    assert estop.registration.registered is True
