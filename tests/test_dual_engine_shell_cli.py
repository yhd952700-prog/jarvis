"""shell_commands judgement sole authority is the TS core (165A)."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.cli.shell_commands import ShellSession, handle_shell_command
from src.dual_engine import shell_cli_judgement as contract


def test_execute_judged_by_ts_core():
    session = ShellSession()
    assert session.execute("   ") == {}
    assert session.execute("ECHO hello world") == {"echo": "hello world"}
    assert session.execute("nosuch x")["error"] == \
        "Unknown command: nosuch"
    assert session.execute("set colour deep blue") == {
        "variable": "colour", "value": "deep blue", "status": "set"}
    assert session.execute("vars") == {
        "count": 1, "variables": {"colour": "deep blue"}}
    hist = session.execute("history 2")
    assert hist["count"] == 2
    assert hist["total"] == 5
    assert hist["history"][0]["index"] == 3
    help_all = session.execute("help")
    assert help_all["total"] == 15
    assert help_all["available_commands"]["general"][0] == "clear"
    detail = session.execute("? hist")
    assert detail["command"] == "history"
    unimpl = session.execute("agent list")
    assert unimpl["status"] == "not_implemented"
    assert session.execute("agent help")["subcommands"][0] == "list"
    assert session.execute("history nope")["error"].startswith(
        "Command error: invalid literal")


def test_handle_judged_by_ts_core(capsys):
    session = ShellSession()
    args = SimpleNamespace(shell_command="exec", command="echo hi",
                           limit=20)
    assert handle_shell_command(args, session) == 0
    assert '"echo": "hi"' in capsys.readouterr().out
    args = SimpleNamespace(shell_command="bogus", command="",
                           limit=20)
    assert handle_shell_command(args, session) == 1
    assert "Unknown shell command: bogus" in capsys.readouterr().out


def test_core_unavailable_fails_closed(monkeypatch):
    def _down():
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", _down)
    session = ShellSession()
    with pytest.raises(contract.SidecarUnavailableError):
        session.execute("echo hi")
