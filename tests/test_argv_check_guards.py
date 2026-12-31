"""argv-check 2026-12-27 guards: residual argv construction faces.

cli-check-c judged entry argv shapes; these cover argv built for
child processes (agent-desktop CLI, jcode, skill fixed args).
"""
import stat

import pytest


def _backend(tmp_path, seen):
    from src.computer.backends.agent_desktop import AgentDesktopBackend

    binary = tmp_path / "agent-desktop"
    binary.write_text("#!/bin/sh\n", encoding="utf-8")
    binary.chmod(binary.stat().st_mode | stat.S_IEXEC)

    class Proc:
        stdout = ('{"version":"2.7","ok":true,'
                  '"command":"snapshot","data":{}}')
        returncode = 0

    def runner(argv, input=None, timeout=None):
        seen["argv"] = argv
        seen["input"] = input
        return Proc()

    return AgentDesktopBackend(
        binary=str(binary), space_id="s", employee_id="e", runner=runner)


def test_agent_desktop_args_never_split_or_coerce(tmp_path):
    from src.automation.contracts import AutomationError

    seen = {}
    backend = _backend(tmp_path, seen)
    for bad in ("snapshot", {"snapshot": 1}, [], ["snapshot", 123],
                ["snapshot", {"secret": 1}], ["snapshot", "a\x00b"],
                ["snapshot", "x" * 200_000], ["snapshot", "\ud800"]):
        seen.clear()
        with pytest.raises(AutomationError):
            backend._run_cli(bad)
        assert "argv" not in seen
    # stdin garbage never reaches the runner either
    with pytest.raises(AutomationError):
        backend._run_cli(["snapshot"], stdin_text={"secret": 1})
    assert "argv" not in seen


def test_agent_desktop_session_cannot_be_overridden(tmp_path):
    from src.automation.contracts import AutomationError

    seen = {}
    backend = _backend(tmp_path, seen)
    for bad in (["snapshot", "--session", "evil"],
                ["snapshot", "--session=evil"]):
        seen.clear()
        with pytest.raises(AutomationError):
            backend._run_cli(bad)
        assert "argv" not in seen
    # the real session is appended exactly once
    assert backend._run_cli(["snapshot"]) == {}
    assert seen["argv"].count("--session") == 1
    assert seen["argv"][-1] == backend.session


def test_jcode_build_argv_rejects_unspawnable_text():
    from src.ai.tools.jcode_tool import build_argv

    base = dict(provider="deepseek", model=None, prompt="hi")
    for kw in (dict(binary="/bin/jcode\n--evil", **base),
               dict(binary="x" * 100_000, **base),
               dict(binary="/bin/\ud800", **base),
               dict(binary="/bin/jcode", provider="deepseek", model=None,
                    prompt="a\x00b"),
               dict(binary="/bin/jcode", provider="deepseek", model=None,
                    prompt="\ud800"),
               dict(binary="/bin/jcode", provider="deepseek", model=None,
                    prompt="x" * 200_000),
               ):
        with pytest.raises(ValueError):
            build_argv(**kw)
    argv = build_argv("/bin/jcode", **base)
    assert argv[-1] == "hi" and "--ndjson" in argv


def test_skill_fixed_args_never_str_coerce():
    from src.common.cli_value import argv_items_or_none

    assert argv_items_or_none(["--flag", "v"]) == ["--flag", "v"]
    assert argv_items_or_none([]) == []
    for bad in ("--flag", {"secret": 1}, 123, [123], [None],
                [{"secret": 2}], ["a\x00b"], ["\ud800"],
                ["x" * 200_000]):
        assert argv_items_or_none(bad) is None
