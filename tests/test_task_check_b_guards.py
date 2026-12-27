"""task-check-b guards: dual-engine task contract residual shapes."""
import pytest

from src.dual_engine import task_dimensions as td
from src.dual_engine import task_priority_judgement as tp

SECRET = {"api_key": "SECRET123"}


def test_envelope_and_build_judged():
    for mod, method in ((td, "completion"), (tp, "normalize")):
        assert mod.envelope_space_id(SECRET) == "global_legacy"
        assert len(mod.envelope_space_id("x" * 100000)) <= 128
        with pytest.raises(Exception) as e:
            mod.build_request(["x"], "s")
        assert "SECRET" not in str(e.value)
        with pytest.raises(Exception):
            mod.build_request(method, "s", "ab")
        req = mod.build_request(method, "s", {"api_key": "SECRET123", "a": 1})
        assert req["params"] == {"a": 1}


def test_unwrap_judged():
    for mod, core in ((td, "TaskDimensionsCoreError"),
                      (tp, "TaskPriorityCoreError")):
        with pytest.raises(Exception) as e:
            mod.unwrap_response("x")
        assert "SECRET" not in str(e.value)
        with pytest.raises(Exception) as e:
            mod.unwrap_response({"ok": False, "error": {
                "name": SECRET, "message": SECRET, "reason": SECRET}})
        assert "SECRET" not in str(e.value)
    with pytest.raises(tp.TaskPriorityRefusalError) as e:
        tp.unwrap_response({"ok": False, "error": {
            "name": "TaskPriorityCoreError", "reason": "r",
            "message": "m", "params": SECRET}})
    assert "SECRET" not in str(e.value.params)


def test_transport_and_sidecar_judged():
    for mod, method in ((td, "completion"), (tp, "normalize")):
        with pytest.raises(Exception) as e:
            mod.TaskDimensionsClient(None).call(method, "s") \
                if mod is td else mod.TaskPriorityClient(None).call(method, "s")
        assert "SECRET" not in str(e.value)
        def boom(req):
            raise RuntimeError("SECRET123")
        client = (td.TaskDimensionsClient(boom) if mod is td
                  else tp.TaskPriorityClient(boom))
        with pytest.raises(Exception) as e:
            client.call(method, "s")
        assert "SECRET" not in str(e.value)
        class Bad:
            def call(self, *a, **k):
                return "x"
        with pytest.raises(Exception):
            mod.sidecar_transport(Bad())(
                {"space_id": "s", "method": method, "params": {}})
        class Ok:
            def call(self, *a, **k):
                return {"outcome": 1}
        with pytest.raises(Exception):
            mod.sidecar_transport(Ok())(
                {"space_id": SECRET, "method": method, "params": {}})


def test_verdict_decode_judged():
    assert td._decode(SECRET) is None
    assert td._decode("false") is None
    assert td._decode(float("nan")) is None
    out = td._decode_completion({"total": SECRET, "completed": "3"})
    assert out["total"] == 0 and out["completed"] == 0
    with pytest.raises(Exception) as e:
        td._raise_verdict_error({"error": SECRET, "message": SECRET})
    assert "SECRET" not in str(e.value)


def test_judge_extraction_nondict_rows(monkeypatch):
    seen = {}
    class Fake:
        def call(self, method, space, params):
            seen[method] = params
            if method == "completion":
                return {"total": 2, "completed": 0, "failed": 0,
                        "cancelled": 0, "terminal": 0, "open": 0,
                        "completion_rate_terminal": None,
                        "completion_rate_all": 0.0}
            if method == "cycle":
                return {"sample": 0, "excluded_no_time": 0,
                        "p50_hours": None, "p90_hours": None,
                        "mean_hours": None}
            return {"status_distribution": [[0, 2]],
                    "cycle": {"sample": 0, "excluded_no_time": 0,
                              "p50_hours": None, "p90_hours": None,
                              "mean_hours": None},
                    "by_assignee": [], "by_space": []}
    monkeypatch.setattr(td, "default_client", lambda: Fake())
    assert td.judge_completion(["x", {"status": SECRET}],
                               "done", "f", "c", {"open"})["total"] == 2
    assert td.judge_cycle(["x"], lambda t: 1, "done")["sample"] == 0
    out = td.judge_dimensions(
        [{"status": SECRET, "space_id": SECRET}],
        lambda t: SECRET, lambda t: 1, "done", "f", "c", {"open"})
    assert "SECRET" not in str(out)
    assert list(out["status_distribution"]) == ["unknown"]
