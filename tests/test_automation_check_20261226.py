"""Automation-check guards (2026-12-26): false flags never open
gates or fake registration, repr identities refused, garbage
stored rows never crash replay/consume. Registration:
docs/AUTOMATION-CHECK-20261226.md"""
import hashlib
import os

import pytest

from src.automation.confirm import SqliteConfirmationBroker
from src.automation.contracts import AutomationError
from src.automation.estop import EmergencyStop
from src.automation.gate import AutomationGate
from src.automation.replay import AuditReplay


def _broker(tmp_path):
    return SqliteConfirmationBroker(str(tmp_path / "t.db"))


def _issue(broker, **over):
    base = dict(principal="h", principal_kind="human", session_id="s",
                step_no=1, action_fingerprint="f", preview="p")
    base.update(over)
    return broker.issue(**base)


def test_confirm_shape_judgement(tmp_path):
    broker = _broker(tmp_path)
    for over in ({"step_no": True}, {"step_no": 1.9},
                 {"session_id": ["s"]}, {"preview": ["x"]},
                 {"action_fingerprint": {"f": 1}},
                 {"principal_kind": ["human"]}):
        with pytest.raises(AutomationError):
            _issue(broker, **over)
    ticket = _issue(broker, step_no=2)
    result = broker.consume(ticket=ticket.ticket, principal="h",
                            session_id="s", step_no="x",
                            action_fingerprint="f")
    assert result.ok is False
    # garbage consume must not burn the ticket
    ok = broker.consume(ticket=ticket.ticket, principal="h",
                        session_id="s", step_no=2,
                        action_fingerprint="f")
    assert ok.ok is True


def test_estop_false_string_never_registers():
    estop = EmergencyStop(registrar=lambda combo: "false",
                          hotkeys="ctrl")
    reg = estop.register()
    assert reg.registered is False
    estop2 = EmergencyStop(registrar=lambda combo: True,
                           hotkeys=[["ctrl", 123], ["ctrl", "esc"]])
    reg2 = estop2.register()
    assert reg2.registered is True and reg2.combo == "ctrl+esc"
    assert estop2.set_registrar(object(), replace="false") is False


def test_gate_false_strings_stay_closed(monkeypatch):
    import src.dual_engine.automation_gate as ag

    class Client:
        def call(self, *args):
            return {"allowed": "false", "reason": "x",
                    "assembly_open": "false", "backend_open": 1,
                    "principal_open": "false", "backend_kind": "native",
                    "principal_kind": "human", "space_open": "false"}

    monkeypatch.setattr(ag, "default_client", lambda: Client())
    gate = AutomationGate(
        env={}, space_member_checker=lambda p, s: "false",
        space_desktop_checker=lambda s: "false")
    decision = gate.evaluate("h", space_id="sp")
    assert decision.allowed is False
    assert decision.space_open is False
    decision2 = gate.evaluate("h", metadata=["x"])
    assert decision2.allowed is False


def test_replay_garbage_rows_clean():
    sha = hashlib.sha256(b"s").hexdigest()

    class Store:
        def verify_integrity(self):
            return ("false", 1)

        def query_events(self, **kw):
            return [{"details": {"session": {"sha256": sha},
                                 "step_no": "x", "params": [1],
                                 "reversibility": ["r"],
                                 "action": ["a"]},
                     "timestamp": "x", "outcome": "allow"},
                    "garbage",
                    {"details": "garbage", "timestamp": None}]

        def count_events(self, **kw):
            return "x"

    replay = AuditReplay(store=Store()).rebuild(
        principal="h", session_id="s")
    assert replay.chain_verified is False
    assert replay.steps[0].params == {}
    assert replay.steps[0].reversibility is None


def test_gateway_owner_false_string(monkeypatch):
    import src.gateway.auth as auth
    from src.gateway.automation import _is_owner

    monkeypatch.setattr(auth, "_account_is_root",
                        lambda p: {"is_root": "false"})
    assert _is_owner("h") is False
    monkeypatch.setattr(auth, "_account_is_root",
                        lambda p: {"is_root": True})
    assert _is_owner("h") is True
    assert os.path.exists(os.path.join(
        os.path.dirname(__file__), "..", "docs",
        "AUTOMATION-CHECK-20261226.md"))
