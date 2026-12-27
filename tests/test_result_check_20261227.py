"""Result-check guard: aggregate() verdict refill fail-closed."""
from types import SimpleNamespace

import pytest

from src.ai import orchestration as orch
from src.dual_engine import aggregate_result as core

SECRET = "SECRET-RESULT-VALUE"


class FakeClient:
    def __init__(self, verdict):
        self.verdict = verdict

    def call(self, *args, **kwargs):
        return self.verdict


@pytest.fixture(autouse=True)
def restore_client():
    original = core.default_client
    yield
    core.default_client = original


def task(**kw):
    data = dict(
        id="t1", status=orch.GraphTaskStatus.COMPLETED,
        metadata={"bot_id": "b1", "bot_name": "Bot", "attempts": []},
        error=None, result="done")
    data.update(kw)
    return SimpleNamespace(**data)


def good(**kw):
    verdict = {
        "items": [{"status": "completed", "tokens_in": 1,
                   "tokens_out": 2}],
        "usage_total": {"tokens_in": 1, "tokens_out": 2, "calls": 1},
        "overall": "completed", "completed": 1, "failed": 0,
        "skipped": 0}
    verdict.update(kw)
    return verdict


def run(verdict, tasks="default", **kw):
    core.default_client = lambda: FakeClient(verdict)
    return orch.aggregate(
        kw.pop("goal_id", "g1"), kw.pop("desc", "goal"),
        [task()] if tasks == "default" else tasks, **kw)


def test_good_path_preserved():
    result = run(good(items=[{"status": "completed",
                               "tokens_in": -5, "tokens_out": 2}]))
    assert result["status"] == "completed"
    assert result["items"][0]["output"] == "done"
    assert result["items"][0]["usage"]["tokens_in"] == -5


def test_verdict_items_garbage_fail_closed():
    for verdict in (
            good(items=[]),
            good(items=["x"]),
            good(items=[{"status": {"api_key": SECRET},
                         "tokens_in": 1, "tokens_out": 2}]),
            good(items=[{"status": "completed", "tokens_in": True,
                         "tokens_out": "+5"}]),
            good(items=[{"status": "done", "tokens_in": 1,
                         "tokens_out": 2}])):
        with pytest.raises(RuntimeError) as exc:
            run(verdict)
        assert SECRET not in str(exc.value)


def test_verdict_overall_counts_total_garbage():
    for verdict in (
            good(overall={"api_key": SECRET}),
            good(completed="false"),
            good(failed=-9),
            good(completed=1, failed=1),
            good(usage_total={"tokens_in": "x", "tokens_out": 2,
                              "calls": 1}),
            good(usage_total={"tokens_in": 1, "tokens_out": 2,
                              "calls": True})):
        with pytest.raises(RuntimeError) as exc:
            run(verdict)
        assert SECRET not in str(exc.value)


def test_verdict_error_garbage_neutral_known_code_kept():
    for verdict in (good(error=f"boom {SECRET}"),
                    good(error={"code": {"api_key": SECRET}})):
        with pytest.raises(RuntimeError) as exc:
            run(verdict)
        assert SECRET not in str(exc.value)
    with pytest.raises(ValueError):
        run(good(error={"code": "value"}))


def test_local_containers_never_ride():
    result = run(
        good(),
        tasks=[task(
            result={"api_key": SECRET},
            error={"api_key": SECRET},
            metadata={"bot_id": {"api_key": SECRET},
                      "bot_name": ["x" * 100000], "attempts": []})],
        goal_id={"api_key": SECRET}, desc=["x" * 100000],
        synthesis={"api_key": SECRET})
    assert SECRET not in repr(result)
    assert result["items"][0]["output"] is None
    assert result["items"][0]["bot_id"] is None
    assert len(repr(result)) < 5000


def test_by_label_cleaned_copy_no_secret():
    usage = {"by_label": {
        "task:t1": {"tokens_in": 1, "tokens_out": 2,
                    "model": {"api_key": SECRET}},
        "api_key": SECRET},
        "tokens_in": 1, "tokens_out": 2, "calls": 1}
    result = run(good(), usage_snapshot=usage)
    assert SECRET not in repr(result)
    assert result["items"][0]["usage"]["model"] is None
    result["usage_total"]["by_label"]["task:t1"]["tokens_in"] = 99
    assert usage["by_label"]["task:t1"]["tokens_in"] == 1


def test_tasks_garbage_and_missing_attrs():
    for tasks in ("abc", None, 42):
        with pytest.raises(RuntimeError):
            run(good(), tasks=tasks)
    bare = SimpleNamespace(id="t1")
    result = run(good(), tasks=[bare])
    assert result["items"][0]["task_id"] == "t1"
