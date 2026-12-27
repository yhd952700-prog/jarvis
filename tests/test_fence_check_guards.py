"""Fence-check guards (20261226): residual fence shapes.

Expiry-check judged executor-fence TTL/heartbeat; lease-check judged
computer/distributed lease shapes. This batch covers the fence faces
themselves: executor identity/capability/token shapes, stored-row
garbage, fake-true gate callbacks, audit writer TTL/identity, and
the process lease TTL that outgrew the judged TTL ceiling.
"""
import sqlite3

import pytest

from src.kernels.audit.fencing import (
    InMemoryWriterLease,
    SqliteWriterLease,
    StaleWriterError,
    require_writer_lease,
)
from src.kernels.execution.fence import (
    PROCESS_LEASE_TTL_SECONDS,
    ExecutorFence,
    ExecutorFenceDenied,
    FenceContext,
    InMemoryExecutorLease,
    SqliteExecutorLease,
)


def test_executor_identity_and_capability_shapes():
    m = InMemoryExecutorLease()
    # Bare-string capabilities are ONE capability, never per-character.
    token = m.acquire("e1", "owner", 60, "admin")
    assert m.current("e1").granted_capabilities == ("admin",)
    assert m.validate("e1", token, ["admin"]) is True
    assert m.validate("e1", token, ["a"]) is False
    assert m.validate("e1", token, "admin") is True
    # Token identity is a real positive int: True/1.0/"1" never match.
    assert m.validate("e1", True) is False
    assert m.validate("e1", 1.0) is False
    assert m.validate("e1", "1") is False
    assert m.release("e1", True) is False
    # Container/empty identities and owners refuse, never crash/repr.
    for bad in (["e2"], "", "  ", "e\n2", None, 7):
        with pytest.raises((ValueError, ExecutorFenceDenied)):
            m.acquire(bad, "owner", 60, [])
    with pytest.raises((ValueError, ExecutorFenceDenied)):
        m.acquire("e2", ["owner"], 60, [])
    with pytest.raises((ValueError, ExecutorFenceDenied)):
        m.acquire("e2", "owner", 60, [["shell"]])
    with pytest.raises((ValueError, ExecutorFenceDenied)):
        m.acquire("e2", "owner", 60, [], boot_gen="x")
    # Garbage last-token cannot bypass fence detection or crash.
    for bad in (float("nan"), "0", True, 1.5, ["0"]):
        with pytest.raises((ValueError, ExecutorFenceDenied)):
            m.acquire("e1", "owner", 60, [], my_last_token=bad)
    # Read faces clean garbage instead of crashing.
    assert m.current(["e1"]).state == "unknown"
    assert m.known_executor(["e1"]) is False
    assert isinstance(m.count_active(now="banana"), int)
    assert isinstance(m.count_active(now=float("nan")), int)
    # Replay consume judges identity/correlation and unknown tokens.
    with pytest.raises(ExecutorFenceDenied):
        m.consume_token("e1", token, ["corr"])
    with pytest.raises(ExecutorFenceDenied):
        m.consume_token("ghost", 999, "corr")
    m.consume_token("e1", token, "corr")
    with pytest.raises(ExecutorFenceDenied):
        m.consume_token("e1", token, "corr")
    # Released lease cannot be renewed back to life in memory either.
    assert m.release("e1", token) is True
    with pytest.raises(ExecutorFenceDenied):
        m.renew("e1", token, 60)


def test_executor_context_and_gate_fake_flags():
    with pytest.raises(ValueError):
        FenceContext(["e1"], 1, 0, ("shell",))
    with pytest.raises(ValueError):
        FenceContext("e1", True, 0, ("shell",))
    ctx = FenceContext("e1", 1, 0, "shell")
    assert ctx.granted_capabilities == ("shell",)

    lease = InMemoryExecutorLease()
    fence = ExecutorFence(lease, audit_available=lambda: "false")
    good = fence.acquire_for("e9", "owner", "shell")
    assert good.granted_capabilities == ("shell",)
    with pytest.raises(ExecutorFenceDenied):
        fence.enforce(good, "act", ["shell"], "c1")

    fence2 = ExecutorFence(
        lease,
        registry=type("R", (), {"is_known": lambda s, x: "false"})(),
    )
    with pytest.raises(ExecutorFenceDenied):
        fence2.enforce(good, "act", ["shell"], "c2")
    # Bare required capability is one; garbage context denies, no crash.
    fence3 = ExecutorFence(lease)
    fence3.enforce(good, "act", "shell", "c3")
    with pytest.raises(ExecutorFenceDenied):
        fence3.enforce(object(), "act", [], "c4")
    mutated = FenceContext("e9", good.token, good.epoch, ("shell",))
    mutated.executor_id = ["e9"]
    with pytest.raises(ExecutorFenceDenied):
        fence3.enforce(mutated, "act", ["shell"], "c5")
    # Process lease TTL fits the judged TTL ceiling (boot wiring works).
    token = InMemoryExecutorLease().acquire(
        "proc", "owner", PROCESS_LEASE_TTL_SECONDS, [])
    assert token == 1


def test_sqlite_executor_stored_garbage_and_era():
    conn = sqlite3.connect(":memory:")
    s = SqliteExecutorLease(conn)
    # force_new_era before any acquire persists and keeps advancing.
    assert s.force_new_era() == 1
    assert s.force_new_era() == 2
    token = s.acquire("e1", "owner", 60, ["shell"])
    assert s.current("e1").epoch == 2
    assert s.validate("e1", True) is False
    # Stored bare-string capabilities read as one, garbage JSON as none.
    conn.execute(
        "UPDATE executor_fence SET granted_capabilities=?", ('"shell"',))
    conn.commit()
    assert s.current("e1").granted_capabilities == ("shell",)
    assert s.validate("e1", token, ["s"]) is False
    conn.execute(
        "UPDATE executor_fence SET granted_capabilities='not json'")
    conn.commit()
    assert s.current("e1").granted_capabilities == ()
    assert s.validate("e1", token, ["shell"]) is False
    # Stored garbage expiry/token reads stale, never crashes or validates.
    conn.execute(
        "UPDATE executor_fence SET expires_at='banana',"
        " granted_capabilities='[]'")
    conn.commit()
    assert s.validate("e1", token) is False
    assert s.current("e1").state == "stale"
    assert s.count_active() == 0
    with pytest.raises((ValueError, ExecutorFenceDenied)):
        s.acquire(["e2"], "owner", 60, [])
    with pytest.raises(ExecutorFenceDenied):
        s.consume_token("e1", token, ["corr"])


def test_audit_writer_ttl_identity_and_token():
    a = InMemoryWriterLease()
    for bad_ttl in (float("inf"), float("nan"), "60", True, -1, 0):
        with pytest.raises(ValueError):
            InMemoryWriterLease().acquire("w:1", bad_ttl)
        with pytest.raises(ValueError):
            SqliteWriterLease(sqlite3.connect(":memory:")).acquire(
                "w:1", bad_ttl)
    token = a.acquire("w:1", 60)
    assert a.validate(True) is False
    assert a.validate(1.0) is False
    assert a.release(True) is False
    assert a.validate(token) is True
    for bad_owner in (["w"], "", None, "w\n1"):
        with pytest.raises(ValueError):
            InMemoryWriterLease().acquire(bad_owner, 60)
    # require_writer_lease only accepts a real True validation.
    fake = type("L", (), {
        "is_stale": lambda s, t: False,
        "validate": lambda s, t: "false",
        "current": lambda s: None,
    })()
    with pytest.raises(StaleWriterError):
        require_writer_lease(fake, 1)


def test_audit_writer_stored_garbage_and_uuid_shapes(monkeypatch):
    conn = sqlite3.connect(":memory:")
    w = SqliteWriterLease(conn)
    token = w.acquire("w:1", 60)
    conn.execute("UPDATE writer_lease SET expires_at=NULL")
    conn.commit()
    assert w.validate(token) is False  # NULL expiry is not permanent
    conn.execute("UPDATE writer_lease SET expires_at='banana'")
    conn.commit()
    assert w.validate(token) is False
    assert w.current().expires_at is None
    # A garbage stored token must not reset monotonic fencing.
    conn.execute(
        "UPDATE writer_lease SET token='banana', expires_at=0")
    conn.commit()
    with pytest.raises(StaleWriterError):
        w.acquire("w:2", 60)

    monkeypatch.setenv("JARVIS_AUDIT_LEASE_IDENTITY", "uuid")
    conn2 = sqlite3.connect(":memory:")
    w2 = SqliteWriterLease(conn2)
    assert w2.acquire(
        "w", 60, writer_id="wid1", boot_gen=1000, my_last_token=0) == 1
    for bad in (float("nan"), "0", True):
        with pytest.raises(ValueError):
            w2.acquire("w", 60, writer_id="wid1", boot_gen=1000,
                       my_last_token=bad)
    with pytest.raises(ValueError):
        w2.acquire("w", 60, writer_id="wid2", boot_gen="x")
    with pytest.raises(ValueError):
        w2.acquire("w", 60, writer_id=["wid2"], boot_gen=1000)
    # Huge pid in owner never crashes liveness probing.
    from src.kernels.audit.fencing import _is_process_alive, _owner_pid
    assert _owner_pid("audit:99999999999999999999") is None
    assert _is_process_alive(99999999999999999999) is None
    assert _owner_pid(["audit:1"]) is None


def test_distributed_executor_bridge_shapes(tmp_path):
    from src.distribution.coordination import (
        DistributedExecutorLease, get_distributed_lease)
    factory = lambda name: get_distributed_lease(  # noqa: E731
        name, backend="file", config={"directory": str(tmp_path)})
    for kw in ({"heartbeat_timeout": float("nan")},
               {"heartbeat_timeout": "60"},
               {"admission_ttl": float("inf")},
               {"era_name": ["era"]}):
        with pytest.raises(ValueError):
            DistributedExecutorLease(lease_factory=factory, **kw)
    bridge = DistributedExecutorLease(lease_factory=factory)
    token = bridge.acquire("e1", "owner", 60, "shell")
    assert bridge.validate("e1", token, ["shell"]) is True
    assert bridge.validate("e1", token, ["s"]) is False
    assert bridge.validate("e1", str(token)) is False
    assert bridge.validate(["e1"], token) is False
    assert bridge.current(["e1"]).state == "unknown"
    assert bridge.known_executor(["e1"]) is False
    with pytest.raises((ValueError, ExecutorFenceDenied)):
        bridge.acquire(["e2"], "owner", 60, [])
    with pytest.raises((ValueError, ExecutorFenceDenied)):
        bridge.acquire("e1", "owner", 60, [], my_last_token=float("nan"))
    with pytest.raises(ExecutorFenceDenied):
        bridge.consume_token("e1", token, ["corr"])
    with pytest.raises((ValueError, ExecutorFenceDenied)):
        bridge.renew("e1", token, float("inf"))
