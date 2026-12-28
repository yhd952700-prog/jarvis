"""budget-check-j: numeric shadow spellings, backup hardlink,
release-row truncation (2026-12-28)."""
import os

from src.common import budget_value as bv


def test_numeric_fact_shadow_spellings_refused():
    # Python int()/float() silently canonicalise underscore
    # and non-ASCII digit spellings; the TS core reads them
    # as garbage, so the fact probe must not mint a real
    # limit from a shadow spelling.
    for bad in ("1_000", "５", "٥", "1_0.5", "５.５"):
        fact = bv._fact(bad)
        assert fact["int"] is None, bad
        assert fact["float"] is None, bad
    # Canonical spellings keep working, incl. padded text.
    assert bv._fact(" 5 ")["int"] == "5"
    assert bv._fact("1.5")["float"] == "1.5"
    assert bv._fact("-3")["int"] == "-3"
    assert bv._fact(5)["int"] == "5"


def test_backup_hardlink_refused(tmp_path):
    store = tmp_path / "budget.json"
    store.write_text("{}")
    target = tmp_path / "other.txt"
    target.write_text("not a budget backup")
    bak = tmp_path / "budget.json.bak-1"
    os.link(target, bak)
    # Symlinks were refused (f); a hardlink is the same
    # arbitrary-file rollback wearing a sibling name.
    assert bv.backup_path_or_none(str(store), str(bak)) is None
    own = tmp_path / "budget.json.bak-2"
    own.write_text("{}")
    assert bv.backup_path_or_none(str(store), str(own)) == str(own)


def test_release_row_nonintegral_counts_not_truncated():
    row = {"extra_cost": 1.5, "extra_calls": 1.9,
           "extra_tokens": 2.9, "reason": "ok",
           "expires_at": "2027-01-01T00:00:00", "id": "r1"}
    judged = bv.judged_release_row(row)
    assert judged["extra_calls"] == 0
    assert judged["extra_tokens"] == 0
    assert judged["extra_cost"] == 1.5
    row["extra_calls"] = 3.0
    row["extra_tokens"] = 4
    judged = bv.judged_release_row(row)
    assert judged["extra_calls"] == 3
    assert judged["extra_tokens"] == 4
