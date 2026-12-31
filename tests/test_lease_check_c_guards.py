"""Lease-check-c guards: residual lease shapes fail closed (20261227)."""

import math

import pytest

from src.computer.lease import LeaseError, damage_recovery, is_abandoned_claim
from src.distribution.coordination import (
    EtcdLease, FileLockLease, RedisLease, get_distributed_lease)


class _Facade:
    def __init__(self, result):
        self.result = result
        self.calls = []

    def call(self, method, params):
        self.calls.append((method, params))
        return self.result


class _Decider:
    def __init__(self, verdict):
        self.verdict = verdict
        self.calls = []

    def lease_decide(self, method, space, params):
        self.calls.append((method, space, params))
        return self.verdict


def test_damage_recovery_flags_and_verdict_judged():
    facade = _Facade({"action": "recover"})
    for bad in ("false", 1, ["x"], None):
        with pytest.raises(LeaseError):
            damage_recovery(healthy_save_after_recovery=bad,
                            already_auto_recovered=False, fresh=True,
                            client=facade)
        with pytest.raises(LeaseError):
            damage_recovery(healthy_save_after_recovery=True,
                            already_auto_recovered=False, fresh=bad,
                            client=facade)
    assert facade.calls == []
    # garbage verdicts never repr-ride back to the caller
    for result in ({"action": {"secret": "s3cr3t"}}, ["x"], {},
                   {"action": "x" * 300}):
        with pytest.raises(LeaseError):
            damage_recovery(healthy_save_after_recovery=True,
                            already_auto_recovered=False, fresh=True,
                            client=_Facade(result))
    for verdict in ({"allowed": True, "decision": {"secret": "s3cr3t"}},
                    {"allowed": True}):
        with pytest.raises(LeaseError):
            damage_recovery(healthy_save_after_recovery=True,
                            already_auto_recovered=False, fresh=True,
                            client=_Decider(verdict))
    assert damage_recovery(healthy_save_after_recovery=True,
                           already_auto_recovered=False, fresh=True,
                           client=_Facade({"action": "recover"})) == "recover"


def test_abandoned_claim_times_and_verdict_judged():
    # a "false" verdict must never read abandoned (claim steal)
    for client in (_Facade({"abandoned": "false"}),
                   _Decider({"allowed": True, "abandoned": "false"}),
                   _Facade({"abandoned": 1}),
                   _Decider({"allowed": True})):
        with pytest.raises(LeaseError):
            is_abandoned_claim(100.0, 200.0, client=client)
    facade = _Facade({"abandoned": True})
    for updated, now in (("100", 200.0), ({"secret": 1}, 200.0),
                         (100.0, math.nan), (100.0, math.inf),
                         (100.0, True), (100.0, "200"), (-5.0, 200.0),
                         (100.0, 1e308)):
        with pytest.raises(LeaseError):
            is_abandoned_claim(updated, now, client=facade)
    assert facade.calls == []
    assert is_abandoned_claim(100.0, 200.0,
                              client=_Facade({"abandoned": True})) is True
    assert is_abandoned_claim(None, 200.0,
                              client=_Facade({"abandoned": False})) is False


def test_coordination_factory_and_constructors_judged(tmp_path):
    for kwargs in ({"backend": {"secret": 1}},
                   {"backend": "file", "config": ["x"]},
                   {"backend": "banana-secret"}):
        with pytest.raises((ValueError, TypeError)) as exc:
            get_distributed_lease(**kwargs)
        assert "banana-secret" not in str(exc.value)
        assert "secret" not in str(exc.value)
    for make in (
            lambda: RedisLease(name={"secret": "s3cr3t"}),
            lambda: RedisLease(prefix={"x": 1}),
            lambda: RedisLease(url={"y": 2}),
            lambda: RedisLease(connect_timeout=math.nan),
            lambda: RedisLease(connect_timeout="2"),
            lambda: EtcdLease(name={"secret": "s3cr3t"}),
            lambda: EtcdLease(endpoints="localhost:2379"),
            lambda: EtcdLease(endpoints=[{"secret": 1}]),
            lambda: EtcdLease(prefix=["p"]),
            lambda: EtcdLease(connect_timeout=math.inf),
            lambda: FileLockLease("x", directory={"secret": 1}),
            lambda: FileLockLease("x", directory=str(tmp_path),
                                  ttl_sec="banana")):
        with pytest.raises((ValueError, TypeError)):
            make()
    # sane construction still works, bare endpoint is one endpoint
    assert EtcdLease(endpoints=["localhost:2379"])._endpoints == [
        "localhost:2379"]
    assert RedisLease(name="n")._lease_key == "jarvis:lease:n"


def test_filelock_view_stored_garbage_row_fail_closed():
    lease = object.__new__(FileLockLease)
    lease.name = "n"
    base = {"holder": "h", "token": 3, "acquired_at": 1.0,
            "expires_at": 9999999999.0, "released_at": None, "epoch": 1,
            "granted_capabilities": ["admin"], "era": None}
    view = lease._view_from(dict(base))
    assert view.holder == "h" and view.granted_capabilities == ("admin",)
    for patch in ({"token": "banana"}, {"holder": {"secret": "s"}},
                  {"expires_at": "inf"}, {"epoch": {"e": 1}},
                  {"granted_capabilities": "admin"},
                  {"granted_capabilities": [{"secret": 1}]},
                  {"era": "z"}, {"acquired_at": "x"}):
        row = dict(base, **patch)
        view = lease._view_from(row)
        # garbage stored row never reads held, never repr-rides
        assert view.state in ("free", "released", "expired")
        assert "secret" not in repr(view)
        assert view.granted_capabilities in ((), ("admin",))


def test_local_executor_vault_lease_closed_and_complete(monkeypatch):
    import src.computer.terminal.vault_provider as vp
    from src.ai.host_command.local_executor import local_environment_executor
    from src.ai.host_command.models import HostCommandRequest

    class _Lease:
        def __init__(self, env):
            self.env = env
            self.closed = 0

        def close(self):
            self.closed += 1

    def run(env, timeout=5):
        lease = _Lease(env)
        monkeypatch.setattr(vp, "vault_secret_provider",
                            lambda space, names, bot_key="": lease)
        req = HostCommandRequest(
            command="true", actor="bot1", space_id="space1",
            bot_key="bot1", cwd="/tmp", secret_names=["TOKEN"],
            timeout_seconds=5)
        req.timeout_seconds = timeout
        return lease, req

    # tampered timeout judged before acquire: lease never taken
    lease, req = run({"TOKEN": "x"}, timeout="banana")
    with pytest.raises(ValueError):
        local_environment_executor(req)
    assert lease.closed == 0
    # incomplete injection never executes silently
    lease, req = run({})
    with pytest.raises(PermissionError):
        local_environment_executor(req)
    assert lease.closed == 1
    # container env value refused, lease closed
    lease, req = run({"TOKEN": {"secret": "s"}})
    with pytest.raises((ValueError, PermissionError)):
        local_environment_executor(req)
    assert lease.closed == 1
