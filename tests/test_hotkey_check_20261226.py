"""hotkey-check guards. Registration: docs/HOTKEY-CHECK-20261226.md"""
import time
import pytest
from src.automation import hotkey_windows as h
from src.automation.estop import EmergencyStop, HotkeyRegistration

ENV = "JARVIS_AUTOMATION_HOTKEY_ENABLED"

def test_env_only_true_string_enables():
    assert h.hotkey_enabled({ENV: "yes"}) is True
    for bad in (True, 1, ["yes"], {"x": 1}, None):
        assert h.hotkey_enabled({ENV: bad}) is False
    assert h.hotkey_enabled(["yes"]) is False
    assert h.hotkey_enabled("yes") is False

def test_parse_combo_shape_bounded():
    assert h.parse_combo(("ctrl", "esc"))[1] == 0x1B
    for bad in (None, "ctrl+esc", (["ctrl"], "esc"), (123, "esc"),
                tuple(["ctrl"] * 50 + ["esc"]), ("ctrl", "x" * 100)):
        with pytest.raises(ValueError) as e:
            h.parse_combo(bad)
        assert len(str(e.value)) <= 120
        assert "['ctrl']" not in str(e.value)

def test_registrar_ctor_refuses_garbage():
    for kw in ({"hotkey_id": "x"}, {"hotkey_id": True}, {"hotkey_id": -1},
               {"hotkey_id": 0xC000}, {"ready_timeout": float("nan")},
               {"ready_timeout": -1}, {"poll_interval": 0},
               {"poll_interval": float("inf")}, {"on_trigger": "boom"},
               {"backend": object()}):
        with pytest.raises(ValueError):
            h.WindowsHotkeyRegistrar(**kw)

class Backend:
    def __init__(self, messages=()):
        self.messages = list(messages); self.peeks = 0; self.unreg = 0
    def register(self, *a): pass
    def unregister(self, *a): self.unreg += 1
    def peek(self):
        self.peeks += 1
        return self.messages.pop(0) if self.messages else "garbage"

def test_garbage_message_no_spin_and_wrong_id_no_fire():
    fired = []
    b = Backend(messages=[(0, h.WM_HOTKEY, 9999, 0), (0, h.WM_HOTKEY, h.DEFAULT_HOTKEY_ID, 0)])
    r = h.WindowsHotkeyRegistrar(on_trigger=lambda: fired.append(1), backend=b,
                                 ready_timeout=2, poll_interval=0.01)
    assert r.register(("ctrl", "esc")) is True
    # different combo while registered is not fake success
    assert r.register(("ctrl", "f12")) is False
    assert "already" in r.last_error
    assert r.register(("ctrl", "esc")) is True
    time.sleep(0.25)
    r.unregister()
    assert fired == [1]
    assert b.peeks < 200  # garbage messages sleep, no busy spin

def test_registration_and_wait_and_configure_shapes():
    reg = HotkeyRegistration(registered="false", combo=["ctrl"], attempts="x", reason=["r"])
    assert reg.registered is False and reg.combo is None
    assert reg.attempts == () and isinstance(reg.reason, str)
    with pytest.raises(ValueError):
        EmergencyStop().wait("x")
    assert EmergencyStop().wait(0) is False
    class Fake:
        registration = type("R", (), {"registered": "false"})()
    assert h.configure_from_env(Fake(), env={ENV: "yes"}) is None
    assert h.configure_from_env(object(), env={ENV: "yes"}) is None
