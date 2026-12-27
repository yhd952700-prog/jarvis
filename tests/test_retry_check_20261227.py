"""retry-check 20261227: task retry shapes fail-closed, bounded."""


def test_task_retry_garbage_judged():
    from src.kernels.execution import Task
    for v in ("false", True, float("nan"), float("inf"), {"x": 1}, [1], None):
        t = Task(id="1", goal_id="g", name="n", description="d",
                 capability_id="c", max_retries=v, retry_count=v,
                 attempt_count=v, timeout_seconds=v)
        assert t.max_retries == 3, v
        assert t.retry_count == 0 and t.attempt_count == 0, v
        assert t.timeout_seconds == 300, v
    t = Task(id="1", goal_id="g", name="n", description="d",
             capability_id="c", max_retries=10**9, retry_count=-5,
             timeout_seconds=10**9)
    assert 0 <= t.max_retries <= 10
    assert t.retry_count == 0
    assert 1 <= t.timeout_seconds <= 86400
    t = Task(id="1", goal_id="g", name="n", description="d",
             capability_id="c", max_retries=0)
    assert t.max_retries == 0  # explicit no-retry kept


def test_snapshot_rebuild_garbage_no_crash_bounded():
    from src.common.retry_value import max_retries_or_default, timeout_or_default
    for v in ({"x": 1}, [1], "false", True, float("nan"), None):
        assert max_retries_or_default(v) == 3
        assert timeout_or_default(v) == 300
    assert max_retries_or_default(10**9) <= 10
    assert max_retries_or_default(-5) == 0
    assert max_retries_or_default(0) == 0
    assert timeout_or_default(10**9) <= 86400


def test_evaluation_criteria_retry_judged():
    from src.kernels.evaluation import create_evaluation_criteria
    assert create_evaluation_criteria(max_retries={"x": 1}).max_retries == 3
    assert create_evaluation_criteria(max_retries=10**9).max_retries <= 10
    assert create_evaluation_criteria(max_retries=0).max_retries == 0


def test_retry_count_read_garbage_zero():
    from src.common.retry_value import count_or_zero
    for v in ({"x": 1}, [1], "false", True, float("nan"), -3, None):
        assert count_or_zero(v) == 0
    assert count_or_zero(5) == 5
    assert count_or_zero(10**9) <= 10000
