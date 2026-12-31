"""Terminal check e guards (docs/TERMINAL-CHECK-20261226.md 续批 e).

Residual shapes: evil subclass hooks crashing judgement, namespace
second identities, backslash/percent traversal and Windows-alias
relative credential paths, shadow-duplicate env keys overwriting,
secret/shadow text riding presentation, evil-eq status posing as
active/executed.
"""
from src.common import terminal_value as tv

PUA = "\ue000"
SPLIT = "s.k-" + "A" * 24
SECRET = "sk-" + "A" * 24


class EvilStr(str):
    def strip(self, *a):
        raise RuntimeError("hook")

    def __eq__(self, other):
        raise RuntimeError("hook")

    __hash__ = str.__hash__


class EvilEqStr(str):
    def __eq__(self, other):
        return True

    __hash__ = str.__hash__


class EvilDict(dict):
    def items(self):
        raise RuntimeError("hook")


class EvilInt(int):
    def __le__(self, other):
        raise RuntimeError("hook")

    def __ge__(self, other):
        raise RuntimeError("hook")


def test_evil_subclasses_never_crash_or_pose():
    assert tv.argv_or_none([EvilStr("echo"), "hi"]) is None
    assert tv.argv_or_none(["echo", "caf\u00e9"]) == ["echo", "caf\u00e9"]
    assert tv.env_map_clean(EvilDict(A="1")) == {}
    assert tv.env_map_or_none({EvilStr("A"): "1"}) is None
    assert tv.env_name_or_none(EvilStr("PATH")) is None
    assert tv.relative_path_or_none(EvilStr("a/b")) is None
    assert tv.path_or_none(EvilStr("/tmp/x")) is None
    assert tv.pid_or_none(EvilInt(5)) is None
    assert tv.config_output_bytes_or_none(EvilInt(5)) is None
    assert tv.optional_terminal_id(EvilStr("x")) is None
    assert tv.terminal_session_presentation(
        {"status": EvilEqStr("garbage"), "session_id": "s1"}
    )["status"] == "unknown"
    result = tv.terminal_command_result_presentation(
        {"status": EvilEqStr("garbage"), "command": "echo hi"})
    assert result["status"] == "unknown"
    assert "requires_approval" not in result
    assert tv.terminal_approval_judged(
        {"kind": EvilStr("terminal"), "ref_id": "s1", "space_id": "sp",
         "status": "approved", "expires_at": 4102444800},
        kind="terminal", session_id="s1", space_id="sp", now=1) is False


def test_namespace_second_identity_refused():
    for bad in ("agent:alice", "human/alice", "agent.alice",
                "space:acme", "null", "global_legacy"):
        assert tv.terminal_id_or_none(bad) is None, bad
    assert tv.terminal_id_or_none("alice") == "alice"
    assert tv.terminal_id_or_none("llama3:8b") == "llama3:8b"
    assert tv.terminal_id_or_none("caf\u00e9") == "caf\u00e9"


def test_relative_path_traversal_and_alias_refused():
    for bad in ("..\\..\\etc\\passwd", "a\\b.key",
                "%2e%2e/%2e%2e/etc", "a/%2e%2e/b", "a/CON.txt",
                "a/file.txt:ads", "a/" + PUA + "x", "a/b.", "a/b "):
        assert tv.relative_path_or_none(bad) is None, bad
    assert tv.relative_path_or_none("keys/caf\u00e9.key") == "keys/caf\u00e9.key"
    assert tv.relative_path_or_none("console/key.pem") == "console/key.pem"


def test_env_shadow_duplicate_never_overwrites():
    assert tv.env_map_clean({"PATH": "/a", " PATH ": "/evil"}) == {"PATH": "/a"}
    assert tv.env_map_clean({"Path": "/a", "PATH": "/evil"}) == {"Path": "/a"}
    assert tv.env_map_or_none({"PATH": "/a", "path": "/evil"}) is None
    assert tv.env_map_or_none({"PATH": "/a", "HOME": "/h"}) == {
        "PATH": "/a", "HOME": "/h"}


def test_presentation_secret_and_shadow_never_ride():
    entry = tv.terminal_history_entry_presentation(
        {"command": "echo " + SECRET, "argv": ["echo", SPLIT],
         "risk": "safe", "ts": -0.0, "timeout_seconds": -0.0})
    assert entry["command"] == ""
    assert entry["argv"] == ["echo", "[redacted]"]
    assert str(entry["ts"]) == "0.0" and str(entry["timeout_seconds"]) == "0.0"
    state = tv.terminal_state_presentation(
        {"connected": False, "enabled": False,
         "reason": SECRET + "\u202e", "flag_env": SPLIT})
    assert state["reason"] == "" and state["flag_env"] == ""
    result = tv.terminal_command_result_presentation(
        {"status": "pending_approval", "message": SECRET,
         "command": "echo hi"})
    assert result["message"] == ""
    assert tv.assessment_text("ok " + PUA + "x") == ""
    assert tv.assessment_text("\u0301ok") == ""
    assert tv.assessment_text("leak " + SPLIT) == ""
    assert tv.assessment_text("caf\u00e9 ok") == "caf\u00e9 ok"
    assert tv.command_text_or_none("echo \u202e" + PUA) is None
    assert tv.command_text_or_none("echo caf\u00e9") == "echo caf\u00e9"
    assert tv.terminal_command_or_none("echo " + PUA) is None
