from src.common.graph_value import (
    impact_query_may_run,
    judged_impact_query,
)

BASE = dict(direction="upstream", depth=3, index_state="fresh")


def test_fresh_bounded_impact_query_runs():
    assert judged_impact_query(**BASE) == "run_impact_query"
    assert impact_query_may_run(**BASE) is True
    for direction in ("downstream", "both"):
        kw = {**BASE, "direction": direction}
        assert judged_impact_query(**kw) == "run_impact_query"
    for depth in (1, 10):
        kw = {**BASE, "depth": depth}
        assert judged_impact_query(**kw) == "run_impact_query"


def test_stale_or_partial_index_never_claims_current_impact():
    for state in ("stale", "partial"):
        kw = {**BASE, "index_state": state}
        assert judged_impact_query(**kw) == "refuse_stale_index"
        assert impact_query_may_run(**kw) is False


def test_unbounded_depth_refuses():
    for depth in (0, 11, 100):
        kw = {**BASE, "depth": depth}
        assert judged_impact_query(**kw) == "refuse_unbounded_depth"
        assert impact_query_may_run(**kw) is False


def test_garbage_never_runs():
    for bad in ("UPSTREAM", "callers", "", None, 1, True):
        assert judged_impact_query(
            **{**BASE, "direction": bad}) is None
        assert impact_query_may_run(
            **{**BASE, "direction": bad}) is False
    for bad in ("3", 3.0, True, None):
        assert judged_impact_query(**{**BASE, "depth": bad}) is None
    for bad in ("FRESH", "current", "", None, 1):
        assert judged_impact_query(
            **{**BASE, "index_state": bad}) is None
