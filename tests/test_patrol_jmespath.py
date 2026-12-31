from src.common.json_query import query_json


def test_query_basic_and_filter():
    doc = {"people": [{"name": "a", "age": 30}, {"name": "b", "age": 10}]}
    assert query_json("people[?age>`20`].name", doc) == ["a"]
    assert query_json("a.b.c", {"a": {"b": {"c": 42}}}) == 42
    assert query_json("missing.path", {"a": 1}) is None


def test_query_projection_and_functions():
    doc = {"items": [{"price": 3}, {"price": 4}]}
    assert query_json("sum(items[].price)", doc) == 7
    assert query_json("length(items)", doc) == 2


def test_fail_closed():
    assert query_json("[", {}) is None
    assert query_json("", {}) is None
    assert query_json(None, {}) is None
    assert query_json("a", object()) is None
    assert query_json("a" * 10_000, {"a": 1}) is None
    assert query_json("a.b", {"a": {"b": object()}}) is None
