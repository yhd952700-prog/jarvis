"""owner-check-b: owner flags / stored owner state shapes."""
import json

import pytest


def _gov(tmp_path, state=None):
    from src.ai.governance_control import GovernanceControl
    path = tmp_path / "gov.json"
    if state is not None:
        path.write_text(json.dumps(state), encoding="utf-8")
    return GovernanceControl(path, audit_fn=lambda *a, **k: None)


def test_owner_flag_only_true_bool_grants(tmp_path):
    from src.ai.governance_control import GovernanceError
    gov = _gov(tmp_path)
    gov.trigger_estop(actor=["x"], owner="false", reason=["y"])
    assert gov.status()["estop"]["triggered_by"] == ""
    assert gov.status()["estop"]["reason"] in ("", "总急停已触发")
    for bad in ("false", 1, "yes", ["owner"]):
        with pytest.raises(GovernanceError):
            gov.clear_estop(actor="mallory", owner=bad)
        with pytest.raises(GovernanceError):
            gov.resume(owner=bad)
        with pytest.raises(GovernanceError):
            gov.grant_tool("bot", "read_file", owner=bad)
        with pytest.raises(GovernanceError):
            gov.revoke_tool("bot", "read_file", owner=bad)
    assert gov.status()["estop_active"] is True
    gov.clear_estop(actor="owner", owner=True)
    assert gov.status()["estop_active"] is False


def test_governance_scope_target_and_stored_shapes(tmp_path):
    from src.ai.governance_control import GovernanceError
    gov = _gov(tmp_path, {
        "paused_all": "false", "paused_bots": "alice",
        "paused_tasks": [], "estop": "garbage",
        "tool_whitelists": {"bot": "read"},
    })
    # garbage stored stop state fails closed, never substring/crash
    assert gov.check_execution(bot_key="a")["allowed"] is False
    assert gov.is_tool_allowed("bot", "r") is False
    assert gov.list_whitelist("bot")["tools"] == []
    gov2 = _gov(tmp_path / "x")
    with pytest.raises(GovernanceError):
        gov2.resume(scope="bot", target="", owner=True)
    with pytest.raises(GovernanceError):
        gov2.pause(scope="bogus", target="bot")
    with pytest.raises(GovernanceError):
        gov2.pause(scope="bot", target=["bot"])
    assert gov2.status()["paused_all"] is False


def test_ops_stored_shapes_and_owner_credential(tmp_path):
    from src.ai.ops_console import OpsStateStore, lock_console, unlock_console
    path = tmp_path / "ops.json"
    path.write_text(json.dumps({
        "paused": "alice", "takeovers": [],
        "lock": {"locked": "false", "cooldown_until": "x",
                 "unlock_fails": "x", "hash": 123},
        "balance": [],
    }), encoding="utf-8")
    store = OpsStateStore(path)
    assert store.is_paused("a") is False
    assert store.paused_bots() == []
    assert store.takeover_of("bot") is None
    rec = store.lock_record()
    # garbage locked flag fails closed (locked), never crashes
    assert rec["locked"] is True and rec["password_set"] is False
    assert rec["unlock_cooldown_seconds"] == 0
    assert store.note_unlock_failure() == 0.0
    assert store.balance_config("p")["provider"] == "p"
    with pytest.raises(ValueError):
        store.set_paused("bot", "false", "owner")
    with pytest.raises(ValueError):
        store.set_paused(["bot"], True, "owner")
    entry = store.takeover("bot", ["mallory"])
    assert entry["by"] == ""
    # verifier / can_unlock falsey strings never grant
    path.write_text(json.dumps({"lock": {"locked": True}}), encoding="utf-8")
    with pytest.raises(PermissionError):
        unlock_console("pw", store=store, verifier=lambda pw: "false")
    with pytest.raises(ValueError):
        lock_console(store=store, can_unlock="false")
    assert unlock_console("pw", store=store,
                          verifier=lambda pw: True)["locked"] is False


def test_desktop_owner_resume_and_approver_strict():
    from src.ai.desktop_control.controller import (
        DesktopController, DesktopPausedError)
    ctl = DesktopController()
    ctl.pause("owner stop", origin="owner")
    with pytest.raises(DesktopPausedError):
        ctl.resume(by_owner="false")
    ctl.resume(by_owner=True)
    assert ctl.paused is False
    ctl.pause(["x"], origin=["owner"])
    # garbage origin fails closed as sticky safety pause
    with pytest.raises(DesktopPausedError):
        ctl.resume(by_owner=False)
    ctl.resume(by_owner=True)
    assert ctl.pause_reason == ""
