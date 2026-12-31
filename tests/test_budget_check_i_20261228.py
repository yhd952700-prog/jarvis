"""budget-check-i: reserved placeholders / enclosing shadow."""
import os

from src.common.budget_value import (
    backup_path_or_none, budget_verdict_or_none, id_or_none,
    judged_release_row, reservation_id_or_none, seq_tag_or_empty,
    task_id_or_none, text_or_empty,
)


def test_reserved_placeholder_identities_refused():
    for bad in ("null", "ｎｏｎｅ", "undefined", "n/a", "NULL"):
        assert task_id_or_none(bad) is None
        assert id_or_none(bad) is None
        assert reservation_id_or_none(bad) is None
    assert seq_tag_or_empty("null") == ""
    assert task_id_or_none("null corp") == "null corp"
    assert task_id_or_none("café 团队") == "café 团队"


def test_enclosing_mark_shadow_refused():
    assert task_id_or_none("alice\u20d0") is None
    assert id_or_none("alice\u20e3") is None
    assert text_or_empty("hello\u20d0") == ""
    assert budget_verdict_or_none({"a\u20d0": 1, "a": 2}) is None
    assert task_id_or_none("alice") == "alice"


def test_release_row_id_judged():
    row = {"extra_cost": 1, "expires_at": "2999-01-01T00:00:00",
           "id": "null", "reason": "ok\u20d0"}
    judged = judged_release_row(row)
    assert judged is not None and "id" not in judged
    assert judged["reason"] == ""


def test_backup_suffix_windows_alias_refused(tmp_path):
    store = str(tmp_path / "budget.json")
    for suffix in ("2026\u20d0", "2026.", "2026:ads", "con ", "null"):
        path = store + ".bak-" + suffix
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("{}")
        assert backup_path_or_none(store, path) is None, suffix
    good = store + ".bak-20261228"
    with open(good, "w", encoding="utf-8") as fh:
        fh.write("{}")
    assert backup_path_or_none(store, good) == os.path.abspath(good)
