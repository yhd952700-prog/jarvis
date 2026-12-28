"""space-check-b guards: shadow/invisible/consistency residuals."""
import time

from src.common.space_value import (
    auth_space_row_out, bot_id_or_none, department_or_none,
    file_map_row_out, legacy_member_row_out, legacy_space_row_out,
    legacy_task_row_out, manifest_or_none, office_layout_out,
    office_row_out, rel_path_or_none, space_epoch, space_id_or_none,
    space_name_or_none)

SECRET = "sk-" + "A" * 40


class EvilStr(str):
    def __eq__(self, other):
        raise RuntimeError(SECRET)
    __hash__ = str.__hash__


class EvilDict(dict):
    def get(self, key, default=None):
        raise RuntimeError(SECRET)


def test_id_shadow_reserved_secret_invisible():
    assert space_id_or_none("sp-abc123") == "sp-abc123"
    assert space_id_or_none("ｓｐ-ａｂｃ１２３") == "sp-abc123"
    assert space_id_or_none("café") == "café"
    for bad in ("space1͏", "space1️", "space\ufdd0",
                "global_legacy", "__unassigned__", "role:admin",
                "principal:alice", "ｒｏｌｅ：admin", SECRET,
                "sk-́" + "A" * 40, "!!!", "́́", " " * 5000 + "s1"):
        assert space_id_or_none(bad) is None, bad
    assert bot_id_or_none("ｂｏｔ１") == "bot1"
    for bad in ("principal:alice", "global_legacy", SECRET, "!!!"):
        assert bot_id_or_none(bad) is None, bad
    # Name/department: mark-split secret and pure punctuation refuse;
    # legitimate accented / CJK names keep.
    assert space_name_or_none("café 团队") == "café 团队"
    assert space_name_or_none("sk-́" + "A" * 40) is None
    assert space_name_or_none("!!!") is None
    assert department_or_none("工程部") == "工程部"
    assert department_or_none("sk-́" + "A" * 40) is None
    assert department_or_none("!!!") is None


def test_row_evil_keys_values_and_dup_canonical():
    row = {"space_id": "s1", "company_id": "c1", "name": "Team",
           "owner": "alice", "created_at": 1}
    assert auth_space_row_out(EvilDict(row))["space_id"] == "s1"
    assert auth_space_row_out(
        {**row, "space_id": EvilStr("s1")})["space_id"] == "s1"
    # Shadow duplicate keys: one visual row, two identities -> refuse.
    assert auth_space_row_out(
        {**row, "space_id ": "s2"}) is None
    assert auth_space_row_out(
        {EvilStr("space_id"): "s1", **{k: v for k, v in row.items()
                                       if k != "space_id"}}) is None
    # Evil role/status hooks never run.
    assert legacy_member_row_out(
        {"space_id": "s1", "principal": "alice",
         "role": EvilStr("owner")}) is None
    assert legacy_member_row_out(
        {"space_id": "s1", "principal": "alice",
         "role": "owner"})["role"] == "owner"
    task = legacy_task_row_out(
        {"space_id": "s1", "item_id": "t1", "status": EvilStr("todo"),
         "assignee": "alice", "title": "x"})
    # Evil status hook never runs; exact content reads canonical.
    assert task["status"] == "todo"


def test_epoch_count_version_consistency():
    now = time.time()
    assert space_epoch(now + 86400) == 0.0
    assert space_epoch(-0.0) == 0.0
    assert str(space_epoch(-0.0)) == "0.0"
    assert 0 < space_epoch(now - 10) <= now
    legacy = legacy_space_row_out(
        {"space_id": "s1", "name": "T", "owner": "alice",
         "created_at": 2000, "updated_at": 1000,
         "member_count": 10 ** 30, "task_count": 3})
    assert legacy["updated_at"] >= legacy["created_at"]
    assert legacy["member_count"] == 0
    assert legacy["task_count"] == 3
    office = office_row_out(
        {"office_id": "o1", "company_id": "c1", "space_id": "s1",
         "version": 10 ** 30, "init_attempts": 10 ** 30,
         "created_at": 2000, "updated_at": 1000})
    assert office["version"] == 0
    assert office["init_attempts"] == 0
    assert office["updated_at"] >= office["created_at"]


def test_office_layout_dict_bypass_and_alias():
    good = {"theme_color": "#fff", "scale": 1.0,
            "zones": {"meeting": True}}
    assert office_layout_out(good) == good
    assert office_layout_out({"theme_color": SECRET}) == {}
    assert office_layout_out({"scale": float("nan")}) == {}
    assert office_layout_out({"zones": {"x": "y" * 200000}}) == {}
    assert office_layout_out({EvilStr("theme_color"): "red"}) == {}
    assert office_layout_out(
        {"theme_color": "red", "theme_color ": "blue"}) == {}
    lay = {"zones": {"nested": [1, 2]}}
    out = office_layout_out(lay)
    out["zones"]["nested"].append(99)
    assert lay == {"zones": {"nested": [1, 2]}}
    assert office_layout_out({"scale": -0.0}) == {"scale": 0.0}
    assert str(office_layout_out({"scale": -0.0})["scale"]) == "0.0"
    office = office_row_out(
        {"office_id": "o1", "company_id": "c1", "space_id": "s1",
         "template": SECRET, "scene_id": "a‮b",
         "status": "ready​"})
    assert office["template"] == "default"
    assert office["scene_id"] == ""
    assert office["status"] == "ready"


def test_rel_path_manifest_file_map():
    assert rel_path_or_none("a/b.txt") == "a/b.txt"
    assert rel_path_or_none("a/café.txt") == "a/café.txt"
    for bad in ("a/b:c", "a/CON.txt", "a/nul", "a/b.", "a/ b",
                "a/" + SECRET, "a/b‮c", "a/b͏", "a/́",
                "a/" + "x" * 5000):
        assert rel_path_or_none(bad) is None, bad
    # Shadow duplicates are one file, first spelling wins.
    assert manifest_or_none(
        ["a/café", "a/café", "a/B", "a/b", "a/ｂ"]) == \
        ["a/B", "a/café"]

    class EvilList(list):
        def __iter__(self):
            raise RuntimeError(SECRET)
    assert manifest_or_none(EvilList(["a/b"])) is None
    base = {"owner": "", "space_id": "s1", "area": "private",
            "legacy_rel": "a", "new_rel": "b", "manifest": "[]"}
    assert file_map_row_out(base)["area"] == "private"
    assert file_map_row_out({**base, "owner": EvilStr("")}) is None
    assert file_map_row_out(
        {**base, "owner": "alice smith"}) is None
    assert file_map_row_out(
        {**base, "area": "private​"})["area"] == "private"
    assert file_map_row_out(
        {**base, "manifest": " " * 3000000 + "[]"}) is None


def test_duplicate_company_shadow_name(tmp_path=None):
    # Store consumption: NBSP/NFD/fullwidth stored names are the
    # same company name for the duplicate gate; evil area/owner
    # hooks in file-map faces never run.
    import tempfile
    from pathlib import Path
    from src.company_space.store import CompanySpaceStore
    with tempfile.TemporaryDirectory() as td:
        store = CompanySpaceStore(str(Path(td) / "s.db"))
        try:
            made = store.create_company("Team One", "alice")
            store._conn.execute(
                "UPDATE companies SET name=? WHERE company_id=?",
                ("Team One", made["company_id"]))
            store._conn.commit()
            try:
                store.create_company("Team One", "alice")
                raise AssertionError("shadow duplicate accepted")
            except Exception as exc:
                assert "Duplicate" in type(exc).__name__ or \
                    "duplicate" in str(exc).casefold()
            assert store.get_file_space_map(
                EvilStr(""), made["space_id"], EvilStr("private")) is None
            try:
                store.put_file_space_map(
                    EvilStr(""), made["space_id"], EvilStr("private"),
                    "a", "b", [])
                raise AssertionError("evil file map accepted")
            except ValueError:
                pass
        finally:
            store.close()
