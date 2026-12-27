"""pool-check 2026-12-27 guard: pool bounds contract + queues fail-closed."""
import pytest


def test_bounded_workers_garbage_never_crashes_or_unbounded(monkeypatch):
    from src.common import pool_bounds as pb
    assert pb.bounded_workers(float("inf")) == 1
    assert pb.bounded_workers(float("-inf")) == 1
    assert pb.bounded_workers(4, cap={"api_key": "SECRET"}) == 1
    assert pb.bounded_workers(4, default=["SECRET"]) == 1
    assert pb.bounded_workers(4, cap=0) == 1
    assert pb.bounded_workers(4, cap=-3) == 1
    # tampered verdict beyond cap / non-mapping fails closed to 1
    import src.dual_engine.pool_bounds_judgement as j
    monkeypatch.setattr(j, "judge", lambda *a, **k: {"workers": "999999"})
    assert pb.bounded_workers(8, cap=32) == 1
    monkeypatch.setattr(j, "judge", lambda *a, **k: ["x"])
    assert pb.bounded_workers(8) == 1
    monkeypatch.setattr(j, "judge", lambda *a, **k: {"workers": "8"})
    assert pb.bounded_workers(8, cap=32) == 8


def test_envelope_and_build_judged():
    from src.dual_engine import pool_bounds_judgement as j
    assert j.envelope_space_id({"api_key": "SECRET"}) == "global_legacy"
    assert j.envelope_space_id("x" * 100000) == "global_legacy"
    assert j.envelope_space_id(" space-1 ") == "space-1"
    with pytest.raises(j.PoolBoundsContractError) as e:
        j.build_request(["bound"], "global_legacy", {})
    assert "SECRET" not in str(e.value)
    with pytest.raises(j.PoolBoundsContractError) as e:
        j.build_request("SECRET-method", "global_legacy", {})
    assert "SECRET" not in str(e.value)
    with pytest.raises(j.PoolBoundsContractError):
        j.build_request("bound", "global_legacy", "abc")
    req = j.build_request("bound", "global_legacy",
                          {"api_key": "SECRET", "kind": "value"})
    assert "api_key" not in req["params"] and req["params"]["kind"] == "value"


def test_unwrap_judged():
    from src.dual_engine import pool_bounds_judgement as j
    with pytest.raises(j.PoolBoundsContractError):
        j.unwrap_response(["x"])
    with pytest.raises(j.PoolBoundsContractError) as e:
        j.unwrap_response({"ok": False, "error": {
            "name": {"s": "SECRET"}, "message": ["SECRET"]}})
    assert "SECRET" not in str(e.value)
    with pytest.raises(j.PoolBoundsRefusalError) as e:
        j.unwrap_response({"ok": False, "error": {
            "name": "PoolBoundsCoreError", "reason": "bad",
            "message": "m", "params": {"api_key": "SECRET"}}})
    assert "api_key" not in e.value.params
    assert j.unwrap_response({"ok": True, "result": {"workers": "4"}}) == {"workers": "4"}


def test_transport_and_sidecar_judged():
    from src.dual_engine import pool_bounds_judgement as j
    from src.dual_engine.computer import SidecarUnavailableError
    def bad(req):
        raise RuntimeError("boom SECRET")
    with pytest.raises(SidecarUnavailableError) as e:
        j.PoolBoundsClient(bad).call("bound", "global_legacy", {})
    assert "SECRET" not in str(e.value)
    with pytest.raises(SidecarUnavailableError):
        j.PoolBoundsClient("SECRET").call("bound", "global_legacy", {})

    class NonMap:
        def call(self, *a, **k):
            return ["notmap"]
    with pytest.raises(SidecarUnavailableError):
        j.sidecar_transport(NonMap())(
            {"method": "bound", "space_id": "global_legacy", "params": {}})

    seen = {}
    class Recorder:
        def call(self, *a, **k):
            seen["a"] = a; seen["k"] = k
            return {"outcome": {"workers": "4"}}
    with pytest.raises(SidecarUnavailableError):
        j.sidecar_transport(Recorder())(
            {"method": {"s": "SECRET"}, "space_id": {"s": "SECRET"},
             "params": {"api_key": "SECRET"}})
    # garbage space: zero reach sidecar, fail closed instead
    assert seen == {}


def test_desktop_queues_bounded_drop_oldest():
    from src.common.pool_bounds import BoundedDropOldestQueue
    q = BoundedDropOldestQueue(maxsize=3)
    for i in range(10):
        q.put(("status", i))
    assert q.qsize() == 3
    assert [q.get_nowait()[1] for _ in range(3)] == [7, 8, 9]
    import pathlib
    root = pathlib.Path(__file__).resolve().parents[1]
    app = (root / "src/desktop/app.py").read_text(encoding="utf-8")
    repair = (root / "src/desktop/repair_ui.py").read_text(encoding="utf-8")
    assert "queue.Queue()" not in app.split("self.events")[1][:120]
    assert "BoundedDropOldestQueue" in app
    assert "BoundedDropOldestQueue" in repair
