"""other a36: subclass containers read stored contents, filler
ids never mask a real id (CI 52920303145 three 1-count reds; health namedtuple sibling orphan43)."""
def test_filler_ids_never_mask_real_id():
    from src.common.permission_value import (
        agent_ids_or_empty, claim_ids_or_empty)
    ids = [f"garbage{i}" for i in range(10001)] + ["alice"]
    assert "alice" in agent_ids_or_empty(ids)
    assert "alice" in claim_ids_or_empty(ids)


def test_series_evil_list_stored_contents():
    from src.common.series_value import series_values_facts_or_none

    class EvilList(list):
        def __iter__(self):
            yield "SECRET"
            yield 999
    facts = series_values_facts_or_none(EvilList([1, 2]))
    assert [f["v"] for f in facts["values"]] == [1, 2]
    assert "SECRET" not in repr(facts)


def test_params_evil_list_stored_contents():
    from src.common.failure_value import failure_params_or_none

    class EvilList(list):
        def __iter__(self):
            raise RuntimeError("SECRET")
    cleaned = failure_params_or_none(
        {"a": {"x": 1}, "b": EvilList([1]), "c": "ok"})
    assert cleaned == {"a": {"x": 1}, "b": [1], "c": "ok"}
