"""ci-orphan-cluster42 guard: producer ``unassigned`` bucket.

CI 52920303145: metrics/usage/task-dimensions/task-check four
failures shared one root -- the producer's own ``unassigned``
assignee bucket was refused in fallback/default position as a
reserved placeholder, folding grouping into ``unknown``/``""``
beside the documented bucket. Value position still folds.
Plus the MCP preset count companion missed when context7
landed (15 -> 16, apps guard updated, preset guard not).
"""
from src.common.metrics_registry import _assignee_id
from src.common.metrics_value import label
from src.common.task_value import task_key_text


def test_unassigned_bucket_keeps_in_fallback_position():
    assert label({"token": "x"}, default="unassigned") == "unassigned"
    assert label(["x"], default="unassigned") == "unassigned"
    assert _assignee_id({"assignee": {"id": {"token": "x"}}}) == "unassigned"
    assert _assignee_id({"assignee": {"id": "bot-a"}}) == "bot-a"
    assert task_key_text("alice&ampbob", "unassigned") == "unassigned"
    assert task_key_text("[alice]", "unassigned") == "alice"
    # Garbage defaults still read the neutral bucket.
    assert label({"x": 1}, default="sk-secretvalue") == "unknown"
    assert task_key_text("alice&ampbob", "null") == ""


def test_mcp_preset_count_includes_context7():
    from src.mcp_client import presets as mp

    ids = [p["id"] for p in mp.PRESETS]
    assert len(ids) == 16 and len(set(ids)) == 16
    assert "context7" in ids
