"""Terminal check 2026-12-26 guards (docs/TERMINAL-CHECK-20261226.md)."""
import math
import subprocess
import sys

import pytest

from src.computer.terminal import credential_files as cf
from src.computer.terminal.config import TerminalConfig, terminal_enabled
from src.computer.terminal.env_policy import child_env, scrub_secret_values
from src.computer.terminal.gate import evaluate_shell
from src.computer.terminal.lifecycle import LifecycleError, transition
from src.computer.terminal.local import LocalEnvironment, cap_output
from src.computer.terminal.process_registry import ProcessRegistry
from src.computer.terminal.risk import assess_command, tier_requires_approval
from src.computer.terminal.scope import ScopeError, TerminalScope, bind_scope, require_scope
from src.computer.terminal.vault_provider import vault_secret_provider, VaultSecretBlockedError
from src.computer.terminal.workspace import WorkspaceError, resolve_inside, space_workspace


def test_gate_false_strings_never_open_or_crown_owner():
    d = evaluate_shell("ls", is_owner="false", shell_enabled="false", space_id="sp1")
    assert not d.allowed and d.reason == "shell_disabled"
    d = evaluate_shell("ls", is_owner="false", shell_enabled=True, space_id="sp1")
    assert not d.allowed and d.reason == "shell_owner_only"
    d = evaluate_shell(["ls"], is_owner=True, shell_enabled=True, space_id=["sp1"])
    assert not d.allowed
    d = evaluate_shell("ls", is_owner=True, shell_enabled=True, space_id=["sp1"])
    assert not d.allowed and d.reason == "space_required"
    assert evaluate_shell("ls", is_owner=True, shell_enabled=True,
                          space_id="sp1").allowed
    assert terminal_enabled({"JARVIS_BOT_TERMINAL_ENABLED": ["true"]}) is False
    assert terminal_enabled(["x"]) is False


def test_risk_unknown_never_reads_safe():
    assert tier_requires_approval("SENSITIVE", "never_ask") is True
    assert tier_requires_approval("garbage", "never_ask") is True
    assert tier_requires_approval("safe", "never_ask") is False
    assert tier_requires_approval("dangerous", "garbage") is True
    assert assess_command(["sudo", "ls"]).risk == "dangerous"
    assert assess_command(None).risk == "dangerous"
    assert assess_command("ls").risk == "safe"


def test_config_and_local_execute_shape(tmp_path):
    for kw in ({"max_timeout_seconds": math.nan},
               {"max_timeout_seconds": -5},
               {"max_timeout_seconds": "abc"},
               {"max_timeout_seconds": True},
               {"max_output_bytes": -1},
               {"max_output_bytes": "x"},
               {"backend": ["local"]}):
        with pytest.raises(ValueError):
            TerminalConfig(**kw)
    with pytest.raises(PermissionError):
        LocalEnvironment(workspace=tmp_path, space_id=["sp1"])
    env = LocalEnvironment(workspace=tmp_path, space_id="sp1", bot_key="bot1")
    for argv, timeout in (("echo hi", 5), (["echo", 123], 5),
                          (["echo", ["x"]], 5), ([], 5),
                          (["echo", "hi"], "abc"),
                          (["echo", "hi"], math.nan),
                          (["echo", "hi"], True)):
        with pytest.raises(ValueError):
            env.execute(argv, timeout)
    ok = env.execute([sys.executable, "-c", "print('hi')"], 5)
    assert ok["exit_code"] == 0 and "hi" in ok["stdout"]["text"]
    assert cap_output("hello") == {"text": "", "truncated": False, "bytes": 0}
    assert cap_output(b"hello")["text"] == "hello"


def test_env_workspace_scope_lifecycle_shapes(tmp_path):
    env = child_env(base={"PATH": 123, "OK": "y", "MY_TOKEN": "x"},
                    injected={"GOOD": "a\x00b", "NUM": 123, "FINE": "v"})
    assert env == {"OK": "y", "FINE": "v"}
    assert child_env(base=["x"]) == {}
    assert scrub_secret_values("value123", "value123") == "[redacted]"
    with pytest.raises(WorkspaceError):
        space_workspace(tmp_path, ["sp1"], "bot1")
    with pytest.raises(WorkspaceError):
        resolve_inside(tmp_path, ["sub"])
    ws = space_workspace(tmp_path, "sp1", "bot1", create="false")
    assert not ws.exists()
    with pytest.raises(ScopeError):
        TerminalScope(space_id=["sp1"])
    scope = TerminalScope(space_id=" sp1 ", bot_key="bot1")
    assert scope.space_id == "sp1"
    with bind_scope(scope):
        assert require_scope("sp1") is scope
        with pytest.raises(ScopeError):
            require_scope(["sp1"])
    with pytest.raises(LifecycleError):
        transition({"status": "active"}, ["closed"])
    with pytest.raises(LifecycleError):
        transition({}, "closed")
    assert transition({"status": "active", "pending": {"a": 1}},
                      "closed")["pending"] == {}


def test_registry_credential_vault_shapes(tmp_path):
    reg = ProcessRegistry()
    reg.unregister(["1"])  # garbage pid: no crash, no-op
    assert reg.terminate(["1"], space_id="sp1") is False
    assert reg.list(space_id=["sp1"]) == []
    proc = subprocess.Popen([sys.executable, "-c", "import time;time.sleep(30)"], start_new_session=True)
    try:
        with pytest.raises(PermissionError):
            reg.register(proc, space_id=["sp1"])
        reg.register(proc, space_id="sp1", bot_key="bot1")
        assert reg.terminate(proc.pid, space_id="sp1",
                             grace_seconds=math.nan) is True
    finally:
        if proc.poll() is None:
            proc.kill()
    cf.clear_credential_files()
    assert cf.register_credential_file(["sp1"], tmp_path, "a.txt") is False
    assert cf.register_credential_file("sp1", tmp_path, ["a.txt"]) is False
    assert cf.register_credential_file("sp1", tmp_path, ".") is False
    assert cf.register_credential_file("sp1", tmp_path, "a.txt") is True
    assert cf.credential_files_for(["sp1"]) == []
    cf.clear_credential_files()
    # Bare secret name is one name; missing bot identity still blocks
    # (never split into characters, never repr identity).
    with pytest.raises(VaultSecretBlockedError):
        vault_secret_provider("sp1", "API_KEY", bot_key="")
    with pytest.raises(VaultSecretBlockedError):
        vault_secret_provider(["sp1"], ["API_KEY"], bot_key=["bot1"])
