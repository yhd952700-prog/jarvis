"""Shell check c: CLI REPL residual shapes fail closed.

Before: bare-string args split into characters (echo 'abc' ->
'a b c', agent 'help' -> 'h'), container args crashed or rode
as repr, ShellCommand direct construction stored garbage and
broke help for every command, vars returned the live dict
(caller mutation rewrote session state), tampered
history/variables/count rode out or crashed, and variable
names/values/history were unbounded.
"""
import pytest

from src.cli.shell_commands import ShellCommand, ShellSession


def test_bare_string_args_are_one_argument_not_characters():
    s = ShellSession()
    assert s._cmd_echo("abc") == {"echo": "abc"}
    assert s._cmd_agent("help")["subcommands"][0] == "list"
    assert s._cmd_set("ab") == {"error": "Usage: set <name> <value>"}
    assert s._cmd_help("echo")["command"] == "echo"


def test_container_args_refused_not_crash_or_repr():
    s = ShellSession()
    for fn in (s._cmd_echo, s._cmd_set, s._cmd_help, s._cmd_agent,
               s._cmd_history, s._cmd_status):
        result = fn([["x"]])
        assert "error" in result, fn
        assert "['x']" not in str(result)
    assert s.execute(["echo", "hi"]).get("error")
    assert s.execute(None).get("error")
    assert s.execute("echo \ud800").get("error")
    assert s.execute("echo a\x00b").get("error")


def test_shell_command_direct_construction_judged():
    with pytest.raises(ValueError):
        ShellCommand(name=["x"], description="d",
                     handler=lambda a: {})
    with pytest.raises(ValueError):
        ShellCommand(name="x", description={"token": "S"},
                     handler=lambda a: {})
    with pytest.raises(ValueError):
        ShellCommand(name="x", description="d", handler="nope")
    cmd = ShellCommand(name="Echo2", description="d",
                       handler=lambda a: {}, aliases="e2")
    assert cmd.name == "echo2" and cmd.aliases == ["e2"]
    s = ShellSession()
    s._commands["evil"] = object()
    assert "available_commands" in s._cmd_help([])
    assert s.execute("evil").get("error")


def test_vars_aliasing_and_tampered_state_cleaned():
    s = ShellSession()
    s.execute("set colour blue")
    out = s._cmd_vars([])
    out["variables"]["evil"] = "x"
    assert "evil" not in s._context["variables"]
    s._context["variables"] = [["x"]]
    assert s._cmd_vars([]) == {"count": 0, "variables": {}}
    s._context["commands_executed"] = {"token": "S"}
    assert s._cmd_status([])["commands_executed"] == 0
    s._history = "abc"
    hist = s._cmd_history([])
    assert hist["total"] == 0 and hist["history"] == []


def test_variable_and_history_bounds():
    s = ShellSession()
    assert s.execute("set a=b c").get("error")
    assert s.execute("set " + "x" * 200 + " v").get("error")
    assert s._cmd_set(["ok", "v" * 9000]).get("error")
    assert s.execute("set ok fine")["status"] == "set"
    s._history = [f"echo {i}" for i in range(1005)]
    s.execute("echo last")
    assert len(s._history) <= 1000
    assert s._cmd_history(["5"])["count"] == 5
