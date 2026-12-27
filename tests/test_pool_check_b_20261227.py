"""pool-check-b guards: pool residual shapes fail closed."""
from src.ai.employee import AgentPool, Employee
from src.gateway.export_pool import ExportPool
from src.model_gateway.load_balancer import ConnectionPool


class _P:
    def generate_with_retry(self, prompt, **kw):
        return "ok"


def _emp(name="alice"):
    return Employee(name, provider=_P(), agent_count=1,
                    enable_observability=False)


def test_agent_pool_dup_evil_tampered():
    pool = AgentPool("p")
    first, second = _emp(), _emp()
    pool.add_employee(first)
    pool.add_employee(second)
    assert pool.get_employee("alice") is first

    class Evil:
        @property
        def name(self):
            raise RuntimeError("SECRET123")

    pool.add_employee(Evil())  # no crash, not added
    pool.employees["bob"] = {"api_key": "SECRET123"}
    assert pool.get_employee("bob") is None
    assert pool.get_employee("alice") is first


def test_agent_pool_distribute_and_result_clean():
    pool = AgentPool("p")
    pool.add_employee(_emp("a"))
    out = pool.distribute_workload(
        [{"api_key": "SECRET123", "id": 1, "nested": {"token": "S"}}])
    assert "SECRET123" not in repr(out) and out["a"][0]["id"] == 1

    class Fake:
        name = "fake"

        def run_workflow(self, tasks):
            return {"api_key": "SECRET123", "ok": True,
                    "nested": {"token": "S"}}

    pool2 = AgentPool("p2")
    pool2.add_employee(Fake())
    out = pool2.execute_parallel([{"id": 1}])
    assert "SECRET123" not in repr(out) and out["fake"]["ok"] is True

    class Garbage:
        name = "garbage"

        def run_workflow(self, tasks):
            return {"x": object()}

    pool3 = AgentPool("p3")
    pool3.add_employee(Garbage())
    out = pool3.execute_parallel([{"id": 1}])
    assert "object at" not in repr(out)


def test_export_pool_tampered_shapes():
    pool = ExportPool(max_workers=1)
    pool._tasks = "garbage"
    assert pool.pending == 0
    assert pool.run(lambda: 42, timeout=5) == 42
    pool.shutdown(wait=False)

    pool = ExportPool(max_workers=1)
    pool._workers = "garbage"
    assert pool.live_workers == 0
    assert pool.run(lambda: 42, timeout=5) == 42
    pool.shutdown(wait=False)

    pool = ExportPool(max_workers=1)
    pool._counter = {"api_key": "SECRET123"}
    assert pool.run(lambda: 42, timeout=5) == 42
    pool.shutdown(wait=False)

    pool = ExportPool(max_workers=1)
    pool._shutdown = "false"
    assert pool.run(lambda: 42, timeout=5) == 42
    pool.shutdown(wait=False)

    pool = ExportPool(max_workers=1)
    pool._lock = "garbage"
    assert pool.run(lambda: 42, timeout=5) == 42
    pool.shutdown(wait=False)

    pool = ExportPool(max_workers=1)
    pool._max_workers = {"x": 1}
    pool._max_queue = "false"
    assert pool.max_workers == 1
    assert pool.max_queue == 0
    pool.shutdown(wait=False)


def test_connection_pool_lock_tamper():
    pool = ConnectionPool("ep", pool_size=2)
    pool._lock = "garbage"
    assert pool.acquire() is True
    pool.release()
    assert pool.active_connections == 0
    assert pool.acquire() is True and pool.acquire() is True
    assert pool.acquire() is False
