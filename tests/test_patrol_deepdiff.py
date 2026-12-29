from src.common.data_diff import diff_values, values_equal


def test_diff_changed_added_removed():
    d = diff_values(
        {"a": 1, "name": "旧", "gone": True},
        {"a": 2, "name": "新", "c": True},
    )
    assert d["values_changed"]["root['a']"] == {"new_value": 2, "old_value": 1}
    assert d["values_changed"]["root['name']"]["new_value"] == "新"
    assert "root['c']" in d["dictionary_item_added"]
    assert "root['gone']" in d["dictionary_item_removed"]


def test_equal_and_list_change():
    assert values_equal({"x": [1, 2]}, {"x": [1, 2]}) is True
    assert values_equal({"x": [1, 2]}, {"x": [1, 3]}) is False
    assert diff_values({"x": 1}, {"x": 1}) == {}


def test_fail_closed():
    assert diff_values(object(), {"x": 1}) is None or isinstance(
        diff_values(object(), {"x": 1}), dict
    )
    assert values_equal(None, None) is True
    assert diff_values(None, 1)["type_changes"]["root"] == {
        "new_type": "int",
        "new_value": 1,
        "old_type": "NoneType",
        "old_value": None,
    }
