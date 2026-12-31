"""shard22: judged-to-None goal metadata keys drop, originals keep."""
from src.common.goal_value import goal_metadata, goal_result


def test_judged_none_keys_drop_original_none_keeps():
    meta = goal_metadata({
        "note": "my pin is 1234",
        "link": "magic_link-abc123def456",
        "empty": None,
        "real": "ok",
        "nested": {"bad": "password: hunter2secret", "keep": 1},
        "rows": [{"bad": "my pin is 1234", "keep": 2}, None],
    })
    assert "note" not in meta
    assert "link" not in meta
    assert meta["empty"] is None
    assert meta["real"] == "ok"
    assert meta["nested"] == {"keep": 1}
    assert meta["rows"] == [{"keep": 2}, None]


def test_goal_result_judged_none_keys_drop():
    out = goal_result({"note": "my pin is 1234", "empty": None,
                       "real": "ok"})
    assert out == {"empty": None, "real": "ok"}
