"""pool-check-c residual guards (20261228).

Probe-proven: evil int/float hooks crashed bounded_workers with
their secret; AgentPool case/fullwidth/human/agent spellings were
second employees, the registry was unbounded, evil dict/list
crashed remove/distribute, and a split secret rode task rows;
ExportPool worker_history grew unbounded and a tampered singleton
returned a secret dict; ConnectionPool endpoint shadow spellings
were a second pool identity.
"""

from src.ai.employee import AgentPool
from src.common.pool_bounds import bounded_workers
from src.gateway import export_pool as ep
from src.gateway.export_pool import ExportPool


class _EvilInt(int):
    def __int__(self):
        raise RuntimeError("sk-secret123456789")


class _EvilFloat(float):
    def __int__(self):
        raise RuntimeError("sk-secret123456789")


class _Emp:
    def __init__(self, name):
        self.name = name


def test_bounded_workers_evil_hooks_never_crash():
    assert bounded_workers(4, cap=_EvilInt(8)) == 1
    assert bounded_workers(None, default=_EvilInt(4)) == 1
    # Evil value reads invalid -> judged default or fail-closed 1,
    # never the hook's secret, never unbounded.
    assert bounded_workers(_EvilInt(4)) in (1, 4)
    assert bounded_workers(_EvilFloat(4)) in (1, 4)
    assert bounded_workers("５") in (1, 4)
    assert bounded_workers("+5") in (1, 4)


def test_agent_pool_shadow_spellings_one_employee():
    pool = AgentPool("pool1")
    pool.add_employee(_Emp("Alice"))
    for spelling in ("alice", "Ａｌｉｃｅ", " alice ", "human:alice",
                     "agent:alice", "alice:ads", "CON"):
        pool.add_employee(_Emp(spelling))
    assert len(pool.employees) == 1
    assert pool.get_employee("ALICE") is not None
    assert pool.get_employee("Ａｌｉｃｅ") is not None
    assert pool.remove_employee("human:ALICE") is True
    assert pool.employees == {}
    # Legit names kept.
    pool.add_employee(_Emp("café"))
    pool.add_employee(_Emp("贾维斯"))
    assert len(pool.employees) == 2


def test_agent_pool_bounded_and_evil_containers():
    pool = AgentPool("pool2")
    for i in range(10050):
        pool.add_employee(_Emp(f"emp{i}"))
    assert len(pool.employees) <= 10000

    class EvilDict(dict):
        def __contains__(self, key):
            raise RuntimeError("sk-secret123456789")

    pool.employees = EvilDict(pool.employees)
    assert pool.remove_employee("emp0") is False
    assert pool.get_employee("emp0") is None

    class EvilList(list):
        def __iter__(self):
            raise RuntimeError("sk-secret123456789")

    pool2 = AgentPool("pool3")
    pool2.add_employee(_Emp("bob"))
    assert pool2.distribute_workload(EvilList([{"x": 1}])) == {
        "bob": []} or pool2.distribute_workload(
            EvilList([{"x": 1}])) == {}
    rows = pool2.distribute_workload(
        [{"note": "s.k-" + "a" * 30}, {"note": "café ok"}])
    flat = [row for rows_ in rows.values() for row in rows_]
    assert all("s.k-" not in str(row) for row in flat)
    assert any("café" in str(row) for row in flat)


def test_export_pool_history_bounded_and_singleton_judged():
    pool = ExportPool(max_workers=1, max_tasks_per_thread=1)
    try:
        for _ in range(300):
            assert pool.run(lambda: 1) == 1
        assert len(pool.worker_history) <= 256
    finally:
        pool.shutdown()
    ep._pool = {"sk": "secret"}
    try:
        got = ep.get_export_pool()
        assert isinstance(got, ExportPool)
    finally:
        ep.reset_export_pool()


