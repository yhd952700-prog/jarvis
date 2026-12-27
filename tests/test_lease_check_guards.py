"""Lease-check guards: garbage lease shapes fail closed (20261226)."""
import pytest

from src.computer.lease import (
    ComputerLease, ComputerLeaseRegistry, ComputerState, LeaseError)
from src.distribution.coordination import FileLockLease


class _Client:
    def __init__(self, verdict):
        self.verdict = verdict
        self.calls = []

    def lease_decide(self, method, space, params):
        self.calls.append((method, space, params))
        return dict(self.verdict)


_VERDICT = {"allowed": True, "release_ids": [], "release_state": "stopped",
            "release_expires_at_ms": 0, "backend_kind": "browser",
            "state": "running", "lease_expires_at_ms": 9999999999000,
            "fence": 1}


def _registry(verdict=None):
    return ComputerLeaseRegistry(":memory:", client=_Client(verdict or _VERDICT),
                                 clock=lambda: 1000.0)


def test_desktop_switch_false_string_never_enables():
    reg = _registry()
    assert reg.set_space_desktop_enabled("sp1", "false") is False
    assert reg.is_space_desktop_enabled("sp1") is False
    assert reg.set_space_desktop_enabled("sp1", True) is True
    assert reg.is_space_desktop_enabled("sp1") is True
    with pytest.raises(LeaseError):
        reg.set_space_desktop_enabled(["sp"], True)
    # stored garbage switch row reads OFF
    reg._conn.execute(
        "INSERT INTO computer_space_switches VALUES ('sp2','co','false',0)")
    reg._conn.commit()
    assert reg.is_space_desktop_enabled("sp2") is False
    assert reg.is_space_desktop_enabled(["sp1"]) is False


def test_computer_lease_direct_garbage_refused():
    base = dict(computer_id="c", company_id="co", space_id="sp", bot_id="b",
                backend_kind="browser", state=ComputerState.RUNNING,
                lease_expires_at=1e9)
    ok = ComputerLease(**{**base, "state": "running"})
    assert ok.state is ComputerState.RUNNING
    assert ok.to_dict()["state"] == "running"
    for bad in ({"state": "banana"}, {"lease_expires_at": float("nan")},
                {"lease_expires_at": float("inf")}, {"fence": "x"},
                {"fence": -1}, {"fence": True}, {"computer_id": ["a"]},
                {"space_id": ""}, {"bot_id": "a\nb"},
                {"created_at": "now"}):
        with pytest.raises(ValueError):
            ComputerLease(**{**base, **bad})


def test_acquire_garbage_inputs_never_repr_or_coerce():
    for kw in ({"bot_id": ["b"]}, {"space_id": ["sp"]},
               {"workspace_path": {"token": "x"}},
               {"ttl_seconds": float("nan")}, {"ttl_seconds": "30"},
               {"ttl_seconds": -5}):
        reg = _registry()
        base = dict(company_id="co", space_id="sp", bot_id="b",
                    backend_kind="browser")
        base.update(kw)
        with pytest.raises(LeaseError):
            reg.acquire(**base)
    # switch="false" must reach the TS core as False, never True
    reg = _registry()
    reg.acquire(company_id="co", space_id="sp", bot_id="b",
                backend_kind="browser", switch="false")
    assert reg._client.calls[0][2]["switch"] is False


def test_verdict_garbage_never_persisted():
    for verdict in (dict(_VERDICT, state="banana"), dict(_VERDICT, fence="x"),
                    dict(_VERDICT, lease_expires_at_ms=float("nan")),
                    dict(_VERDICT, release_ids="abc"),
                    {"allowed": "false", "reason": "no"}, {"allowed": True}):
        reg = _registry(verdict)
        with pytest.raises(LeaseError):
            reg.acquire(company_id="co", space_id="sp", bot_id="b",
                        backend_kind="browser")
        rows = reg._conn.execute(
            "SELECT COUNT(*) FROM computer_leases").fetchone()[0]
        assert rows == 0


def test_stored_bad_lease_row_fails_closed():
    reg = _registry()
    reg._conn.execute(
        "INSERT INTO computer_leases VALUES "
        "('c1','co','sp','b','browser','banana',9999999999,'','','',0,0,0,0)")
    reg._conn.commit()
    with pytest.raises(LeaseError):
        reg.get("c1")
    with pytest.raises(LeaseError):
        reg.list_for_space("sp")
    assert reg.get(["c1"]) is None


def test_distributed_lease_garbage_shapes(tmp_path):
    lease = FileLockLease("t", str(tmp_path))
    for ttl in ("30", True, float("inf")):
        with pytest.raises(ValueError):
            lease.acquire("alice", ttl_sec=ttl)
    with pytest.raises(ValueError):
        lease.acquire(["alice"])
    with pytest.raises(ValueError):
        lease.acquire("alice", era="x")
    ok, token = lease.acquire("alice", granted_capabilities="admin")
    assert ok and lease.current().granted_capabilities == ("admin",)
    assert lease.validate(["alice"], token) is False
    assert lease.renew("alice", token, "30") is None
    assert lease.release(["alice"], token) is False
    assert lease.current().holder == "alice"
