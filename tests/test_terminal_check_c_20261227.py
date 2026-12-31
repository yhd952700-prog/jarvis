"""Terminal check c guards (docs/TERMINAL-CHECK-20261226.md 续批 c).

Residual gateway/service shapes: secret_names stringified/truncated
at the gateway, bool timeout, surrogate command crashing with
UnicodeEncodeError, enabled/resolver/store/provider/runner/lease
exceptions echoing secrets (provider failure also leaking the
approval reservation forever), tampered session history riding
secret keys, one bad session row crashing state, missing approval
expiry executing, and fake terminal state/result shapes riding
through the gateway verbatim.
"""
import pytest

from src.computer.terminal.service import (
    BotTerminalService, TerminalBlockedError, TerminalDisabledError)
from src.gateway.desktop_control import TerminalCommandRequest, build_router


class Store:
    def __init__(self):
        self.approvals = {}

    def create_approval(self, **kw):
        self.approvals["ap1"] = {
            "approval_id": "ap1", "kind": kw["kind"],
            "ref_id": kw["ref_id"], "space_id": kw["space_id"],
            "status": "approved", "expires_at": 4102444800}
        return {"approval_id": "ap1"}

    def get_approval(self, aid):
        return self.approvals.get(aid)


def _svc(tmp_path, **kw):
    kw.setdefault("enabled", lambda: True)
    kw.setdefault("workspace_root", tmp_path)
    kw.setdefault("space_resolver", lambda b: "space1")
    return BotTerminalService(**kw)


def _ok_runner(argv, timeout, injected_env=None):
    return {"status": "ok", "exit_code": 0,
            "stdout": {"text": "hi", "truncated": False, "bytes": 2},
            "stderr": {"text": "", "truncated": False, "bytes": 0},
            "duration_ms": 1}


def test_gateway_request_shapes_never_stringify_or_truncate():
    for names in ([["API_KEY"]], [123], ["A" * 129],
                  [{"k": "secret123"}], [None], ["bad-name"]):
        with pytest.raises(Exception):
            TerminalCommandRequest(command="echo hi", secret_names=names)
    req = TerminalCommandRequest(command="echo hi",
                                 secret_names=["API_KEY", "API_KEY"])
    assert req.secret_names == ["API_KEY"]
    long_name = "A" * 100
    assert TerminalCommandRequest(
        command="echo hi", secret_names=[long_name]
    ).secret_names == [long_name]  # never truncated
    with pytest.raises(Exception):
        TerminalCommandRequest(command="echo hi", timeout_seconds=True)
    with pytest.raises(Exception):
        TerminalCommandRequest(command="echo hi", timeout_seconds="5")


def test_command_surrogate_and_control_refused_cleanly(tmp_path):
    svc = _svc(tmp_path, workflow_store=Store())
    sid = svc.start_session(bot_key="bot1")["session_id"]
    for cmd in ("echo \ud800hi", "echo hi\x7f", "echo hi\u202e",
                ["echo"], 123):
        with pytest.raises(ValueError):
            svc.run_command(bot_key="bot1", session_id=sid, command=cmd)


def test_enabled_and_resolver_failures_fail_closed_no_echo(tmp_path):
    def boom():
        raise RuntimeError("secret123")

    svc = _svc(tmp_path, enabled=boom)
    state = svc.state("bot1")
    assert state["connected"] is False and "secret123" not in str(state)
    with pytest.raises(TerminalDisabledError) as exc:
        svc.start_session(bot_key="bot1")
    assert "secret123" not in str(exc.value)

    svc = _svc(tmp_path, space_resolver=lambda b: boom())
    with pytest.raises(TerminalBlockedError) as exc:
        svc.start_session(bot_key="bot1")
    assert "secret123" not in str(exc.value)


def test_tampered_session_rows_cleaned_not_crashing(tmp_path):
    svc = _svc(tmp_path, workflow_store=Store())
    sid = svc.start_session(bot_key="bot1")["session_id"]
    svc._sessions[sid]["history"] = [
        {"api_key": "secret123", "command": "echo hi",
         "exit_code": 0, "stdout": {"text": "hi"}}]
    svc._sessions[sid]["pending"] = {"secret123key": "d", "ap1": "d"}
    svc._sessions["bad"] = {"bot_key": "bot1"}
    svc._sessions["bad2"] = "garbage"
    state = svc.state("bot1")
    assert "secret123" not in str(state)
    public = svc.session_status("bot1", sid)
    assert "secret123" not in str(public)
    assert public["history"][0]["command"] == "echo hi"


def test_provider_failure_releases_reservation_no_echo(tmp_path):
    calls = {"n": 0}

    def provider(space, names, bot_key=None):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("vault secret123 boom")
        return {"MY_TOKEN": "v"}

    svc = _svc(tmp_path, workflow_store=Store(),
               secret_provider=provider, runner=_ok_runner)
    sid = svc.start_session(bot_key="bot1")["session_id"]
    svc.run_command(bot_key="bot1", session_id=sid, command="echo hi",
                    secret_names=["MY_TOKEN"])
    with pytest.raises(TerminalBlockedError) as exc:
        svc.run_command(bot_key="bot1", session_id=sid, command="echo hi",
                        approval_id="ap1", secret_names=["MY_TOKEN"])
    assert "secret123" not in str(exc.value)
    # Reservation released: the same approval can retry and execute.
    done = svc.run_command(bot_key="bot1", session_id=sid,
                           command="echo hi", approval_id="ap1",
                           secret_names=["MY_TOKEN"])
    assert done["status"] == "executed"


def test_store_runner_lease_failures_no_echo(tmp_path):
    class BadStore:
        def create_approval(self, **kw):
            raise RuntimeError("store secret123")

        def get_approval(self, aid):
            raise RuntimeError("store secret123")

    svc = _svc(tmp_path, workflow_store=BadStore())
    sid = svc.start_session(bot_key="bot1")["session_id"]
    with pytest.raises(TerminalBlockedError) as exc:
        svc.run_command(bot_key="bot1", session_id=sid, command="echo hi")
    assert "secret123" not in str(exc.value)

    def bad_runner(argv, timeout, injected_env=None):
        raise RuntimeError("runner secret123")

    svc = _svc(tmp_path, workflow_store=Store(), runner=bad_runner)
    sid = svc.start_session(bot_key="bot1")["session_id"]
    svc.run_command(bot_key="bot1", session_id=sid, command="echo hi")
    with pytest.raises(TerminalBlockedError) as exc:
        svc.run_command(bot_key="bot1", session_id=sid, command="echo hi",
                        approval_id="ap1")
    assert "secret123" not in str(exc.value)
    history = svc.session_status("bot1", sid)["history"]
    assert history and history[0]["exit_code"] is None

    class Lease:
        env = {"MY_TOKEN": "v"}

        def close(self):
            raise RuntimeError("lease secret123")

    svc = _svc(tmp_path, workflow_store=Store(),
               secret_provider=lambda sp, n, bot_key=None: Lease(),
               runner=_ok_runner)
    sid = svc.start_session(bot_key="bot1")["session_id"]
    svc.run_command(bot_key="bot1", session_id=sid, command="echo hi",
                    secret_names=["MY_TOKEN"])
    done = svc.run_command(bot_key="bot1", session_id=sid,
                           command="echo hi", approval_id="ap1",
                           secret_names=["MY_TOKEN"])
    assert done["status"] == "executed"
    assert "secret123" not in str(done)


def test_approval_missing_or_garbage_expiry_never_executes(tmp_path):
    for exp in (None, "9999999999", float("inf"), True):
        store = Store()
        svc = _svc(tmp_path, workflow_store=store, runner=_ok_runner)
        sid = svc.start_session(bot_key="bot1")["session_id"]
        svc.run_command(bot_key="bot1", session_id=sid, command="echo hi")
        store.approvals["ap1"]["expires_at"] = exp
        with pytest.raises(TerminalBlockedError):
            svc.run_command(bot_key="bot1", session_id=sid,
                            command="echo hi", approval_id="ap1")


def test_gateway_terminal_shapes_judged_and_errors_fixed():
    class FakeTerm:
        def state(self, bot):
            return {"connected": "false", "enabled": "false",
                    "sessions": [{"api_key": "secret123"}],
                    "reason": "x" * 5000}

        def start_session(self, **kw):
            raise RuntimeError("gw secret123 " + "y" * 5000)

        def session_status(self, b, s):
            return {"session_id": s, "bot_key": b, "space_id": "sp1",
                    "status": "active", "created_at": 1,
                    "pending_approval_ids": [],
                    "history": [{"api_key": "secret123",
                                 "command": "echo hi"}]}

        def run_command(self, **kw):
            assert kw["secret_names"] == ["API_KEY"]
            return {"status": "executed", "session_id": "s1",
                    "space_id": "sp1", "risk": "safe",
                    "command": "echo hi", "exit_code": 0,
                    "api_key": "secret123"}

        def close_session(self, b, s):
            return {"session_id": s, "status": "closed"}

    router = build_router(viewer_dependency=lambda: None,
                          service=object(), terminal_service=FakeTerm())
    endpoints = {(r.path, tuple(sorted(r.methods or ()))):
                 r.endpoint for r in router.routes}
    state = endpoints[("/v1/desktop-control/bots/{bot_key}/terminal",
                       ("GET",))](bot_key="bot1", viewer=None)
    assert state["terminal"]["connected"] is False
    assert "secret123" not in str(state)
    assert len(state["terminal"]["reason"]) <= 500
    with pytest.raises(Exception) as exc:
        endpoints[("/v1/desktop-control/bots/{bot_key}/terminal/sessions",
                   ("POST",))](bot_key="bot1", viewer=None)
    assert "secret123" not in str(exc.value.detail)
    done = endpoints[(
        "/v1/desktop-control/bots/{bot_key}/terminal/sessions/"
        "{session_id}/commands", ("POST",))](
        bot_key="bot1", session_id="s1",
        payload=TerminalCommandRequest(command="echo hi",
                                       secret_names=["API_KEY"]),
        viewer=None)
    assert done["status"] == "executed" and "secret123" not in str(done)
