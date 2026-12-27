"""Shell check 2026-12-26 guards (docs/SHELL-CHECK-20261226.md)."""
import math

import pytest

from src.ai.host_command.allowlist import (
    entries_to_capabilities, load_allowlist, save_allowlist,
    validate_allowlist_entry)
from src.ai.host_command.approval import ApprovalInterface
from src.ai.host_command.capability import CapabilityCatalog, HostCommandCapability
from src.ai.host_command.confirm import set_confirmation_enabled
from src.ai.host_command.danger import classify
from src.ai.host_command.enablement import parse_enablement
from src.ai.host_command.induction import detect_induction, mark_external_content
from src.ai.host_command.local_executor import _argv_for
from src.ai.host_command.models import HostCommandRequest
from src.ai.host_command.validate import classify_big_action, validate_command
from src.ai.world_interface import WorldInterface, WorldRequest
from src.ai.world_interface_shell_gate import (
    build_shell_world_request, shell_parse_literal)


def test_command_shape_never_crashes_or_repr_executes():
    assert classify(["rm", "-rf"]).is_escalation
    assert classify(123).is_escalation
    assert classify("").escalation is None
    assert not validate_command(["git", "status"]).ok
    assert validate_command("git status", use_shell="false").ok
    assert not validate_command(
        "git status", use_shell="false").needs_approval
    # Bare-string roots are ONE root, never its characters: "/" as a
    # root must not bless every absolute path.
    assert not validate_command(
        "cat /etc/passwd", allowed_roots="/").ok
    assert validate_command(
        "cat /etc/passwd", allowed_roots="/etc").ok
    assert classify_big_action(["rm", "x"]) is not None
    assert detect_induction(["del"], "web").blocked
    assert detect_induction("del x", ["web"]).blocked
    assert not detect_induction("git status", "owner_direct").blocked
    with pytest.raises(ValueError):
        mark_external_content(["x"], "web")
    assert parse_enablement(["true"]) is False
    # Direct construction judged (shell-check-b); mutated garbage
    # still never arms a shell at the executor face.
    with pytest.raises(ValueError):
        HostCommandRequest(command="echo hi", use_shell="false")
    mutated = HostCommandRequest(command="echo hi")
    mutated.use_shell = "false"
    assert _argv_for(mutated) == ["echo", "hi"]
    with pytest.raises(ValueError):
        HostCommandRequest(command=["echo", "hi"])


def test_capability_grant_shape_fail_closed():
    cat = CapabilityCatalog()
    cat.register(HostCommandCapability(
        capability_id="g", program="git", subcommands=["status"],
        arg_patterns=["-f"], forbidden_args="-f"))
    assert cat.match(HostCommandRequest(command="git status -f")) == []
    with pytest.raises(ValueError):
        CapabilityCatalog().register(HostCommandCapability(
            capability_id="g", program="git", arg_patterns=[],
            allow_shell="false"))
    cat2 = CapabilityCatalog()
    cat2.register(HostCommandCapability(
        capability_id="g", program="git", arg_patterns=[],
        allow_shell=False))
    assert cat2.match(HostCommandRequest(
        command="git", use_shell=True)) == []
    assert len(cat2.match(HostCommandRequest(command="git"))) == 1
    with pytest.raises(ValueError):
        CapabilityCatalog().register(HostCommandCapability(
            capability_id=["g"], program="git"))
    with pytest.raises(ValueError):
        CapabilityCatalog().register(HostCommandCapability(
            capability_id="g", program=["git"]))
    cat3 = CapabilityCatalog()
    cat3.register(HostCommandCapability(
        capability_id="g", program="git", arg_patterns=[]))
    with pytest.raises(ValueError):
        cat3.register(HostCommandCapability(
            capability_id="g", program="rm", arg_patterns=["*"]))
    assert cat3.revoke(["g"]) is False
    assert [c.program for c in cat3.all()] == ["git"]


def test_allowlist_entry_bounds_and_whole_file_fail_closed(tmp_path, monkeypatch):
    for entry in (
            {"capability_id": "a", "program": "git",
             "max_seconds": math.nan},
            {"capability_id": "a", "program": "git",
             "max_seconds": math.inf},
            {"capability_id": "a", "program": "git", "max_seconds": True},
            {"capability_id": "a\nb", "program": "git"},
            {"capability_id": "a", "program": "../../evil"},
            {"capability_id": "a", "program": r"C:\evil\x.exe"},
            {"capability_id": "a", "program": "git",
             "subcommands": ["s"] * 1000},
            {"capability_id": "a", "program": "git",
             "arg_patterns": ["a\nb"]},
            {"capability_id": "a", "program": "git",
             "allowed_cwds": ["/"]},
            {"capability_id": "a", "program": "git",
             "description": "x" * 100000},
            {"capability_id": "a", "program": "git", ("x",): 1},
    ):
        normalized, error = validate_allowlist_entry(entry)
        assert normalized is None and error
    ok, error = validate_allowlist_entry(
        {"capability_id": "git-status", "program": "git",
         "subcommands": ["status"], "arg_patterns": [],
         "allowed_cwds": ["/srv/work"], "max_seconds": 30})
    assert error is None and ok["program"] == "git"
    # Direct conversion of garbage never mints a grant.
    assert entries_to_capabilities([{
        "capability_id": "a", "program": "git", "allow_shell": "false",
        "subcommands": "status", "forbidden_args": "-f"}]) == []
    # Duplicate ids / over-limit files read as damaged empty, never
    # last-one-wins.
    path = tmp_path / "allowlist.json"
    monkeypatch.setenv("JARVIS_HOST_COMMAND_ALLOWLIST_FILE", str(path))
    import json
    entry = {"capability_id": "a", "program": "git", "arg_patterns": []}
    path.write_text(json.dumps({"entries": [entry, dict(entry)]}))
    assert load_allowlist() == ([], True)
    path.write_text(json.dumps({"entries": [
        dict(entry, capability_id=f"a{i}") for i in range(51)]}))
    assert load_allowlist() == ([], True)
    with pytest.raises(ValueError):
        save_allowlist([{"capability_id": "a", "program": "../../evil"}],
                       principal="human")


def test_approval_fingerprint_covers_execution_identity():
    ai = ApprovalInterface()
    req = HostCommandRequest(
        command="git status", actor="bot", cwd="/tmp", space_id="s1",
        bot_key="b1", secret_names=["A"], source="web",
        timeout_seconds=5, capabilities_required="fs.read")
    ar = ai.request(req, "r")
    assert ai.grant(ar.approval_id, by="human")
    assert ai.granted_id_for(req) == ar.approval_id
    for changed in (
            dict(space_id="s2"), dict(bot_key="b2"),
            dict(secret_names=["B"]), dict(secret_names=["A", "B"]),
            dict(source="owner_direct"), dict(timeout_seconds=999),
            dict(capabilities_required=["fs.read", "net.admin"])):
        other = HostCommandRequest(
            command="git status", actor="bot", cwd="/tmp", space_id="s1",
            bot_key="b1", secret_names=["A"], source="web",
            timeout_seconds=5, capabilities_required=["fs.read"])
        for key, value in changed.items():
            setattr(other, key, value)
        assert ai.granted_id_for(other) is None, changed
    assert ai.grant(["x"]) is False
    assert ai.consume(["x"]) is False
    with pytest.raises(ValueError):
        ai.request(HostCommandRequest(
            command="git status", capabilities_required=[["a"]]), "r")


def test_world_and_confirm_shape_fail_closed(tmp_path, monkeypatch):
    wi = WorldInterface(actor="human")
    with pytest.raises(ValueError):
        wi._world_to_host_cmd(WorldRequest(
            adapter="shell", action="run", params=["x"], metadata={}))
    req = wi._world_to_host_cmd(WorldRequest(
        adapter="shell", action="run",
        params={"command": "echo hi", "shell": "false", "space_id": "s1",
                "bot_key": "b1", "secret_names": "API_KEY",
                "capabilities_required": "fs.read"},
        metadata={}))
    assert req.use_shell is False
    assert req.secret_names == ["API_KEY"]
    assert req.capabilities_required == ["fs.read"]
    with pytest.raises(ValueError):
        build_shell_world_request("echo", shell=True, human_arm_token="")
    with pytest.raises(ValueError):
        build_shell_world_request("echo", shell=True, human_arm_token=["x"])
    assert build_shell_world_request(
        "echo", shell="false").params["shell"] is False
    with pytest.raises(ValueError):
        shell_parse_literal(["echo"])
    monkeypatch.setenv(
        "JARVIS_HOST_COMMAND_CONFIRM_FILE", str(tmp_path / "c.json"))
    with pytest.raises(ValueError):
        set_confirmation_enabled("false", updated_by="human")
