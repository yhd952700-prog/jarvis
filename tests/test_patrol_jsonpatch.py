from src.common.json_patch import apply_json_patch, make_json_patch


def test_make_and_apply_roundtrip():
    doc = {"name": "贾维斯", "tags": ["a", "b"], "nested": {"n": 1}}
    target = {"name": "贾维斯", "tags": ["a", "c"], "nested": {"n": 2}, "new": True}
    patch = make_json_patch(doc, target)
    assert patch is not None and len(patch) >= 1
    assert apply_json_patch(doc, patch) == target
    # original untouched
    assert doc == {"name": "贾维斯", "tags": ["a", "b"], "nested": {"n": 1}}


def test_apply_ops():
    doc = {"a": 1, "b": [1, 2]}
    out = apply_json_patch(doc, [
        {"op": "replace", "path": "/a", "value": 9},
        {"op": "add", "path": "/b/-", "value": 3},
        {"op": "test", "path": "/a", "value": 9},
    ])
    assert out == {"a": 9, "b": [1, 2, 3]}


def test_fail_closed():
    assert apply_json_patch({"a": 1}, [{"op": "remove", "path": "/missing"}]) is None
    assert apply_json_patch({"a": 1}, "not-a-patch") is None
    assert apply_json_patch({"a": 1}, None) is None
    assert apply_json_patch(object(), []) is None
    assert apply_json_patch(None, [{"op": "replace", "path": "", "value": 7}]) == 7
    assert make_json_patch(object(), {}) is None
    assert make_json_patch({}, object()) is None
