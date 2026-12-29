"""pool-check-d residual guards (20261228).

Probe-proven: ideographic-full-stop spellings were a second
employee/endpoint identity and NBSP-wrapped names read true;
garbage/empty task rows and garbage registry rows hid the real
row behind the raw cap; a quoted-printable secret rode task
rows; tampered ExportPool worker_history kept secret entries.
"""
from src.ai.employee import AgentPool
from src.common.agent_value import pool_employee_key, pool_task_rows
from src.common.failover_value import endpoint_id
from src.gateway.export_pool import ExportPool


class _Emp:
    def __init__(self, name):
        self.name = name


def test_ideographic_dot_one_identity_and_nbsp_wrap_refused():
    assert pool_employee_key("alice。bob") == \
        pool_employee_key("alice.bob") == "alice.bob"
    assert endpoint_id("alice。bob") == endpoint_id("alice.bob")
    assert pool_employee_key("\u00a0alice\u00a0") is None
    assert pool_employee_key("\u3000alice") is None
    assert endpoint_id("\u00a0alice\u00a0") == ""
    # OWS wrap and legit names kept.
    assert pool_employee_key(" alice ") == "alice"
    assert pool_employee_key("café") == "café"
    pool = AgentPool("pool1")
    pool.add_employee(_Emp("alice.bob"))
    pool.add_employee(_Emp("alice。bob"))
    assert len(pool.employees) == 1


def test_task_rows_garbage_prefix_never_hides_real():
    assert pool_task_rows([None] * 10000 + [{"task": "real"}]) == \
        [{"task": "real"}]
    rows = pool_task_rows(
        [{"api_key": "sk-1234567890abcdef"}] * 10000
        + [{"task": "real"}])
    assert rows == [{"task": "real"}]


def test_qp_secret_never_rides_task_rows():
    for v in ("=73k-1234567890abcdef1234",
              "sk=2D1234567890abcdef1234"):
        assert pool_task_rows([{"task": v}]) == []
    assert pool_task_rows([{"task": "a=20b report"}]) == \
        [{"task": "a=20b report"}]


def test_distribute_garbage_registry_never_hides_employee():
    pool = AgentPool("pool1")
    pool.employees = {f"garbage{i}": {"secret": 1}
                      for i in range(10005)}
    pool.employees["alice"] = _Emp("alice")
    assert pool.distribute_workload([{"task": "t"}]) == \
        {"alice": [{"task": "t"}]}


def test_export_history_secret_entries_dropped():
    pool = ExportPool(max_workers=1, max_tasks_per_thread=1)
    try:
        pool.worker_history = ["sk-1234567890abcdef1234"] * 300
        assert pool.run(lambda: 42) == 42
        assert pool.worker_history
        assert all(h.startswith("jarvis-export-")
                   for h in pool.worker_history)
        assert len(pool.worker_history) <= 256
    finally:
        pool.shutdown()
