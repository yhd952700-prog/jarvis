"""Ponytail audit guard: least-code ladder judgement sole authority."""
from src.common.lazy_value import judged_ladder_rung, new_code_may_write


def test_first_working_rung_wins():
    assert judged_ladder_rung(needed=False) == "skip"
    assert judged_ladder_rung(needed=True, in_codebase=True) == "reuse"
    assert judged_ladder_rung(needed=True, stdlib=True) == "stdlib"
    assert judged_ladder_rung(needed=True, dependency=True) == "dependency"
    assert judged_ladder_rung(needed=True, one_line=True) == "one_line"
    assert judged_ladder_rung(needed=True) == "minimum"


def test_garbage_never_defaults_to_writing():
    assert judged_ladder_rung(needed="yes") is None
    assert judged_ladder_rung(needed=True, in_codebase=1) is None
    assert judged_ladder_rung() is None


def test_new_code_only_at_minimum_rung():
    assert new_code_may_write("minimum") is True
    for rung in ("skip", "reuse", "stdlib", "dependency", "one_line", None, "MINIMUM", 1):
        assert new_code_may_write(rung) is False


def test_never_cut_overrides_laziness():
    # security/validation/user-asked work is never skipped for laziness
    assert judged_ladder_rung(needed=False, never_cut=True) == "minimum"
    assert judged_ladder_rung(needed=False, never_cut="yes") is None
