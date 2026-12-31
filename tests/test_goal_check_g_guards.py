"""goal-check-g guards: residual new shapes.

Entity/injection goal ids, encoded secret in title/metadata/
error, blank-glyph text, garbage-prefix rows/assignees/deps,
shadow duplicate state keys, encoded enum spellings and live
aliases all rode past goal a-f judgement.
"""
from src.common.goal_value import (
    dag_state_loads, depends_on_list, goal_assignees,
    goal_entry_or_empty, goal_error_text, goal_id_or_none,
    goal_metadata, goal_priority, goal_rows, goal_status_name,
    goal_text_or_none, goal_title)


def test_entity_injection_ids_refused():
    for bad in ("alice&ampbob", "alice&copybob", "alice;bob",
                "alice|bob", "alice?bob", "alice,bob",
                "alice#bob", "-alice", "[alice]", "(alice)",
                "alice&sol;bob", "alice&#97;"):
        assert goal_id_or_none(bad) is None, bad
    for good in ("AT&T", "café", "llama3:8b", "fish & chips",
                 "alice-bob", "中文目标"):
        assert goal_id_or_none(good) == good, good


def test_encoded_secret_refused():
    secret = "%73k-" + "A" * 30
    assert goal_title(secret) == ""
    assert goal_title("sk\u2010" + "B" * 30) == ""
    meta = goal_metadata({"note": secret, "real": "ok"})
    assert meta == {"real": "ok"}
    err = goal_error_text(Exception("fail sk&#45;" + "C" * 30))
    assert "C" * 30 not in err
    err2 = goal_error_text(Exception("fail \x1b[31mred\x07 now"))
    assert "\x1b" not in err2 and "\x07" not in err2
    assert goal_title("100% coverage plan") == "100% coverage plan"


def test_blank_glyph_text_refused():
    for bad in ("hi\u3164there", "hi\u2800there",
                "hi\uffa0there"):
        assert goal_text_or_none(bad) is None, repr(bad)
    assert goal_text_or_none("中文目标 ok") == "中文目标 ok"


def test_garbage_prefix_never_hides_real():
    rows = goal_rows(["x"] * 1000 + [{"id": "real"}])
    assert rows == [{"id": "real"}]
    assert goal_assignees(
        {"assigned_employees": [""] * 400 + ["alice"]}) == ["alice"]
    assert depends_on_list([""] * 10000 + ["alice"]) == ["alice"]


def test_shadow_duplicate_state_keys_refused():
    assert dag_state_loads('{"a":1,"ａ":2}') == (False, None)
    assert dag_state_loads('{"a":1,"&#97;":2}') == (False, None)
    ok, data = dag_state_loads('{"a":1,"b":2}')
    assert ok and data == {"a": 1, "b": 2}


def test_encoded_enum_and_alias():
    assert goal_status_name("complet&#101;d") == "completed"
    assert goal_priority("h&#105;gh") == "high"
    entry = {"x": [1]}
    copied = goal_entry_or_empty(entry)
    entry["x"].append(2)
    assert copied == {"x": [1]}
    rows = [{"id": "a", "tags": ["t"]}]
    out = goal_rows(rows)
    rows[0]["tags"].append("u")
    assert out == [{"id": "a", "tags": ["t"]}]
