"""space-check-c guards: homoglyph/filler duplicate keys,
separator-split secrets, Windows-alias ids."""
from src.common.space_value import (
    auth_space_row_out, bot_id_or_none, department_or_none,
    office_layout_out, ownership_meta_view, space_id_or_none,
    space_name_or_none)

SECRET = "sk-" + "A" * 40
ROW = {"space_id": "s1", "company_id": "c1", "name": "Team",
       "owner": "alice", "created_at": 1}


def test_homoglyph_filler_duplicate_keys_refuse():
    # Cyrillic-a / Hangul-filler spellings are the same column:
    # one visual row must not present two identities.
    assert auth_space_row_out({**ROW, "spаce_id": "s2"}) is None
    assert auth_space_row_out({**ROW, "spaceㅤ_id": "s2"}) is None
    assert auth_space_row_out(ROW)["space_id"] == "s1"
    assert office_layout_out({"zones": {"a": 1, "а": 2}}) == {}
    assert office_layout_out({"zones": {"a": 1, "aㅤ": 2}}) == {}
    assert office_layout_out({"zones": {"café": 1}}) == \
        {"zones": {"café": 1}}
    assert ownership_meta_view({"a": 1, "а": 2}) is None
    assert ownership_meta_view({"space_id": "s1"}) == \
        {"space_id": "s1"}


def test_separator_split_secret_refuses():
    for bad in ("sk." + "A" * 40, "sk_" + "A" * 40,
                "sk|" + "A" * 40, "sk:" + "A" * 40):
        assert space_name_or_none(bad) is None, bad
        assert space_id_or_none(bad) is None, bad
        assert department_or_none(bad) is None, bad
        assert office_layout_out({"style": bad}) == {}, bad
    assert space_name_or_none("café 团队") == "café 团队"
    assert space_id_or_none("sp-abc123") == "sp-abc123"


def test_windows_alias_ids_refuse():
    for bad in ("CON", "con.txt", "nul", "COM1", "space1.",
                "space1:ads", "a/b"):
        assert space_id_or_none(bad) is None, bad
        assert bot_id_or_none(bad) is None, bad
    assert space_id_or_none("café1") == "café1"
    assert space_id_or_none("中文1") == "中文1"
    assert space_id_or_none("a.b-c_d") == "a.b-c_d"
