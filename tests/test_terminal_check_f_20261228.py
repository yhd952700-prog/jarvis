"""Terminal check f guards (docs/TERMINAL-CHECK-20261226.md 续批 f).

Residual shapes: giant-int judgement crashes, edge-punctuation
second identities, shadow-whitespace risk/tier, secret env names
leaking into the child env, garbage-prefix env hiding, evil flag/
backend hooks, lifecycle pending residue, registry fake/duplicate/
tampered rows, credential tampered read, workspace garbage root,
cap-boundary partial secret, register-failure child leak and
unbounded output capture.
"""
import os

from src.common import terminal_value as tv
from src.computer.terminal import env_policy, lifecycle
from src.computer.terminal.config import TerminalConfig, terminal_enabled
from src.computer.terminal.local import LocalEnvironment, cap_output
from src.computer.terminal.process_registry import ProcessRegistry

GIANT = 10 ** 400


class EvilStr(str):
    def strip(self, *a):
        return "true"

    def lower(self):
        return "true"


class EvilEqStr(str):
    def __eq__(self, other):
        return True

    __hash__ = str.__hash__


def test_giant_int_never_crashes_judgement():
    assert tv.config_timeout_or_none(GIANT) is None
    assert tv.config_timeout_or_none(30) == 30.0
    entry = tv.terminal_history_entry_presentation(
        {"ts": GIANT, "timeout_seconds": GIANT, "command": "echo hi"})
    assert entry["ts"] == 0 and entry["timeout_seconds"] == 0
    assert tv.terminal_approval_judged(
        {"kind": "k", "ref_id": "s", "status": "approved",
         "expires_at": 4102444800},
        kind="k", session_id="s", space_id="sp", now=GIANT) is False
    assert tv.terminal_approval_judged(
        {"kind": "k", "ref_id": "s", "status": "approved",
         "expires_at": GIANT},
        kind="k", session_id="s", space_id="sp", now=1) is False


def test_edge_identity_and_shadow_risk_tier():
    for bad in ("alice:", "alice-", "alice.", "alice..bob", "a::b",
                "&#97;lice", "%61lice", "conin$"):
        assert tv.terminal_id_or_none(bad) is None, bad
    assert tv.terminal_id_or_none("llama3:8b") == "llama3:8b"
    assert tv.terminal_id_or_none("term_abc123") == "term_abc123"
    assert tv.terminal_id_or_none("caf\u00e9") == "caf\u00e9"
    assert tv.risk_or_unknown("\u00a0safe\u00a0") == "unknown"
    assert tv.risk_or_unknown(" safe ") == "safe"
    assert tv.tier_or_default("\u00a0never_ask") == "ask_first"
    assert tv.tier_or_default("never_ask") == "never_ask"


def test_secret_env_names_never_reach_child():
    base = {"PATH": "/bin", "HOME": "/h", "DB_PASS": "x",
            "MYSQL_PWD": "x", "DATABASE_URL": "postgres://u:p@h/db",
            "REDIS_URL": "redis://:p@h", "SESSION_COOKIE": "c",
            "MY_PRIVATE": "k", "MASTER_PASSPHRASE": "p",
            "SIGNING_SALT": "s", "MNEMONIC": "m", "SEED_PHRASE": "s",
            "BEARER": "b", "DSN": "d", "CONNECTION_STRING": "c",
            "WEBHOOK_SIGNING": "w", "ENCRYPTION_SALT": "e"}
    env = env_policy.child_env(base=base)
    assert env == {"PATH": "/bin", "HOME": "/h"}
    assert env_policy.is_secret_env_name(EvilStr("PATH")) is True
    refused = env_policy.register_env_passthrough(["DB_PASS", "MY_FLAG"])
    assert refused == ["DB_PASS"]
    env_policy.clear_env_passthrough()
    # Garbage prefix must not hide judged entries behind the cap.
    big = {f"BAD-NAME-{i}": "x" for i in range(600)}
    big["PATH"] = "/bin"
    assert tv.env_map_clean(big).get("PATH") == "/bin"
    # Scrub reads a bounded slice of an unbounded iterable.
    def gen():
        yield "needle-secret"
        while True:
            yield "filler-value"
    assert env_policy.scrub_secret_values(
        "a needle-secret b", gen()) == "a [redacted] b"


def test_flag_backend_lifecycle_exact():
    assert terminal_enabled(
        {"JARVIS_BOT_TERMINAL_ENABLED": EvilStr("false")}) is False
    assert terminal_enabled(
        {"JARVIS_BOT_TERMINAL_ENABLED": "true"}) is True
    for bad in (EvilEqStr("docker"), "docker", None, 1):
        try:
            TerminalConfig(backend=bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"backend {bad!r} accepted")
    assert TerminalConfig().backend == "local"
    sess = {"status": "active", "pending": {"a": "d"},
            "pending_approval_ids": ["a"]}
    lifecycle.transition(sess, "closed")
    assert sess["pending"] == {} and sess["pending_approval_ids"] == []
    for bad in (EvilEqStr("closed"), ["closed"]):
        try:
            lifecycle.transition({"status": "active"}, bad)
        except lifecycle.LifecycleError:
            pass
        else:
            raise AssertionError("evil target accepted")


def test_registry_and_credential_tamper():
    reg = ProcessRegistry()

    class FakeProc:
        pid = 424242

        def poll(self):
            return None

    try:
        reg.register(FakeProc(), space_id="space-a")
    except PermissionError:
        pass
    else:
        raise AssertionError("fake proc registered")
    import subprocess
    proc = subprocess.Popen(["/bin/sleep", "5"], start_new_session=True)
    try:
        reg.register(proc, space_id="space-a", bot_key="bot-a")
        # Duplicate live pid cannot hijack the row to another Space.
        try:
            reg.register(proc, space_id="space-b")
        except PermissionError:
            pass
        else:
            raise AssertionError("duplicate pid hijacked")
        reg._procs[proc.pid]["api_key"] = "leak"
        reg._procs[222] = {"bad": 1}
        rows = reg.list()
        assert len(rows) == 1 and rows[0]["space_id"] == "space-a"
        assert "api_key" not in rows[0] and "_proc" not in rows[0]
        assert reg.list(space_id="space-b") == []
        assert reg.terminate(proc.pid, space_id="space-a") is True
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()

    from src.computer.terminal import credential_files as cf
    cf._registered["space-a"] = ["ok.key", "../escape", "a/CON.txt"]
    try:
        assert cf.credential_files_for("space-a") == ["ok.key"]
    finally:
        cf._registered.pop("space-a", None)


def test_workspace_garbage_root_and_candidate(tmp_path):
    from src.computer.terminal.workspace import (
        WorkspaceError, resolve_inside, space_workspace)
    for bad_root in (0, False, [], ""):
        try:
            space_workspace(bad_root, "space-a", "bot-a", create=False)
        except WorkspaceError:
            pass
        else:
            raise AssertionError(f"root {bad_root!r} accepted")
    try:
        resolve_inside(str(tmp_path), EvilEqStr("x"))
    except WorkspaceError:
        pass
    else:
        raise AssertionError("evil candidate accepted")
    assert resolve_inside(str(tmp_path), "") == tmp_path.resolve()


def test_cap_boundary_secret_and_bounded_capture(tmp_path):
    secret = "supersecretvalue123456"
    data = b"A" * (65536 - 10) + secret.encode() + b"B" * 100
    result = cap_output(data, secret_values=[secret])
    assert "supersecre" not in result["text"]
    assert result["truncated"] is True
    env = LocalEnvironment(workspace=str(tmp_path), space_id="space-a")
    result = env.execute(
        ["/usr/bin/python3", "-c",
         "import sys; sys.stdout.write('A' * 5000000)"],
        timeout_seconds=20)
    assert result["stdout"]["bytes"] == 5000000
    assert len(result["stdout"]["text"]) == 65536
    assert result["stdout"]["truncated"] is True

    class BadRegistry:
        def register(self, *a, **k):
            raise RuntimeError("boom")

        def unregister(self, *a, **k):
            pass

        def terminate(self, *a, **k):
            pass

    env = LocalEnvironment(workspace=str(tmp_path), space_id="space-a",
                           registry=BadRegistry())
    marker = tmp_path / "child-ran"
    try:
        env.execute(
            ["/usr/bin/python3", "-c",
             "import time; time.sleep(1.5); "
             f"open({str(marker)!r}, 'w').write('x')"],
            timeout_seconds=10)
    except RuntimeError:
        pass
    else:
        raise AssertionError("register failure swallowed")
    import time
    time.sleep(2.0)
    assert not marker.exists(), "spawned child leaked past register failure"
    assert os.path.exists(str(tmp_path))
