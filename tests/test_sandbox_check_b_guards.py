"""sandbox-check-b guards: dual-engine security adapter + verdict refill."""
import pytest

from src.computer import sandbox_policy as P
from src.computer.sandbox_policy import SandboxPolicyError
from src.dual_engine.computer import MissingSpaceError, SidecarUnavailableError
from src.dual_engine.security import (
    SecurityClient, SecurityContractError, SecurityRefusalError,
    build_request, sidecar_transport, unwrap_response)

S = "s3cr3t-value"


class Fake:
    def __init__(self, result):
        self.result = result

    def call(self, method, space, params):
        return self.result


def test_build_request_judged():
    with pytest.raises(MissingSpaceError):
        build_request("sandbox_validate", {"api_key": S}, {})
    with pytest.raises(MissingSpaceError):
        build_request("sandbox_validate", "x" * 100000, {})
    with pytest.raises(SecurityContractError) as e:
        build_request(["x"], "sp", {})
    assert S not in str(e.value)
    with pytest.raises(SecurityContractError) as e:
        build_request("evil-" + S, "sp", {})
    assert S not in str(e.value)
    with pytest.raises(SecurityContractError):
        build_request("sandbox_validate", "sp", "abc")
    req = build_request("sandbox_validate", "sp",
                        {"api_key": S, "binds": ["/a:/b"]})
    assert req["params"] == {"binds": ["/a:/b"]}


def test_unwrap_judged():
    with pytest.raises(SecurityContractError):
        unwrap_response("junk")
    with pytest.raises(SecurityContractError) as e:
        unwrap_response({"ok": False, "error": {
            "name": {"k": S}, "message": [S]}})
    assert S not in str(e.value)
    with pytest.raises(SecurityRefusalError) as e:
        unwrap_response({"ok": False, "error": {
            "name": "SandboxSecurityError", "reason": "bind_blocked",
            "message": "blocked", "kind": "bind"}})
    assert e.value.reason == "bind_blocked"
    with pytest.raises(SecurityContractError) as e:
        unwrap_response({"ok": False, "error": {
            "name": "SandboxSecurityError", "reason": S,
            "message": "m"}})
    assert S not in str(e.value) and S not in getattr(e.value, "reason", "")


def test_client_and_sidecar_fail_closed():
    def boom(req):
        raise RuntimeError("down " + S)
    with pytest.raises(SidecarUnavailableError) as e:
        SecurityClient(boom).call("sandbox_validate", "sp", {})
    assert S not in str(e.value)
    ok = SecurityClient(lambda r: {"ok": True, "result": {"a": 1}})
    with pytest.raises(SecurityContractError):
        ok.sandbox_validate("sp", "abc")
    reached = []

    class SC:
        def call(self, *a, **k):
            reached.append(a)
            return {"outcome": {}}
    with pytest.raises(SidecarUnavailableError):
        sidecar_transport(SC())({"method": ["x"],
                                 "space_id": {"k": S}, "params": "abc"})
    assert reached == []

    class SC2:
        def call(self, *a, **k):
            return "junk"
    with pytest.raises(SidecarUnavailableError):
        sidecar_transport(SC2())({"method": "sandbox_validate",
                                  "space_id": "sp", "params": {}})


def test_verdict_refill_fail_closed(monkeypatch):
    monkeypatch.setattr(P, "default_client",
                        lambda: Fake({"parsed": ["/a", "/b"]}))
    assert P.split_bind_spec("/a:/b", space_id="sp") is None
    monkeypatch.setattr(P, "default_client", lambda: Fake(
        {"parsed": ["/a", "/b", "ro"]}))
    assert P.split_bind_spec("/a:/b:ro", space_id="sp") == ("/a", "/b", "ro")
    # garbage/missing reason must never read safe (None)
    monkeypatch.setattr(P, "default_client",
                        lambda: Fake({"reason": {"k": S}}))
    assert P.blocked_bind_reason("/etc", space_id="sp")
    monkeypatch.setattr(P, "default_client", lambda: Fake({}))
    assert P.blocked_bind_reason("/etc", space_id="sp")
    monkeypatch.setattr(P, "default_client",
                        lambda: Fake({"reason": None}))
    assert P.blocked_bind_reason("/etc", space_id="sp") is None


def test_mounts_env_validate_judged(monkeypatch):
    monkeypatch.setattr(P, "default_client", lambda: Fake({"mounts": [
        "junk", {"host_path": "", "container_path": "/x"},
        {"host_path": "/a", "container_path": "/b",
         "read_only": "false"}]}))
    mounts = P.plan_mounts(["/a:/b"], space_id="sp")
    assert [(m.host_path, m.read_only) for m in mounts] == [("/a", True)]
    monkeypatch.setattr(P, "default_client", lambda: Fake({
        "allowed": {"AWS_SECRET_ACCESS_KEY": S, "PATH": "/bin"},
        "blocked": [], "warnings": []}))
    env = P.sanitize_env_vars({"PATH": "/bin"}, space_id="sp")
    assert env.allowed == {"PATH": "/bin"}
    monkeypatch.setattr(P, "default_client",
                        lambda: Fake({"mounts": "junk", "env": [S]}))
    with pytest.raises(SandboxPolicyError):
        P.validate_sandbox_security({}, space_id="sp")
    monkeypatch.setattr(P, "default_client", lambda: Fake("junk"))
    with pytest.raises(SandboxPolicyError):
        P.validate_sandbox_security({}, space_id="sp")
