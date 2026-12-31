"""Space本体判定守卫（space-check 2026-12-27）。

探针实证：公司/Space 名无界/换行/evil 子类钩子、容器 id 绑参崩、
存量垃圾行原样回吐、legacy 容器名 secret repr 落库、add_task
status/assignee 两列写反、adapter 裸串 principals 逐字拆见他人
Space、migrate dry_run="false" 假干跑、一行垃圾 legacy 拖垮整批。
"""
from __future__ import annotations

import sqlite3

import pytest

from src.company_space.store import CompanySpaceStore
from src.spaces.adapter import ConvergedSpaces, migrate_legacy_spaces
from src.spaces.store import SpaceStore


class Evil(str):
    def __str__(self):
        raise RuntimeError("secret-evil")

    def strip(self, *args):
        raise RuntimeError("secret-evil-strip")


@pytest.fixture()
def auth(tmp_path):
    return CompanySpaceStore(str(tmp_path / "auth.db"))


@pytest.fixture()
def legacy(tmp_path):
    return SpaceStore(str(tmp_path / "legacy.db"))


def test_company_name_judged(auth):
    for bad in ("x" * 100000, "a\nb", {"api_key": "SECRET"}, Evil("a\nb")):
        with pytest.raises(ValueError):
            auth.create_company(bad, "alice")
    comp = auth.create_company("  Acme  ", "alice")
    assert comp["name"] == "Acme"
    for bad in ("y" * 100000, "a\nb", {"api_key": "SECRET"}, Evil("a\nb")):
        with pytest.raises(ValueError):
            auth.rename_company(comp["company_id"], bad, ["alice"])
    assert auth.get_company(comp["company_id"], ["alice"])["name"] == "Acme"


def test_auth_ids_judged(auth):
    comp = auth.create_company("Acme", "alice")
    assert auth.get_company(["x"], ["alice"]) is None
    assert auth.get_space({"api_key": "SECRET"}, ["alice"]) is None
    assert auth.space_of_company(["x"]) is None
    assert auth.get_legacy_map(["x"]) is None
    with pytest.raises(ValueError):
        auth.put_legacy_map({"api_key": "SECRET"}, ["sp"], None)
    assert auth.list_legacy_maps() == []
    with pytest.raises(LookupError):
        auth.validate_company_space(["x"], None, ["alice"])
    with pytest.raises(LookupError):
        auth.validate_company_space(Evil("co-x"), None, ["alice"])
    ok = auth.validate_company_space(comp["company_id"], comp["space_id"],
                                     ["alice"])
    assert ok == {"company_id": comp["company_id"],
                  "space_id": comp["space_id"]}


def test_auth_garbage_rows_skipped(auth):
    good = auth.create_company("Good", "alice")
    auth._conn.execute("INSERT INTO companies VALUES(?,?,?,?)",
                       ("co-bad", b"\x00blob", "role:admin", float("inf")))
    auth._conn.execute("INSERT INTO company_spaces VALUES(?,?,?,?)",
                       ("sp-bad", "co-bad", "z" * 5000, "not-a-time"))
    auth._conn.execute("INSERT INTO space_memberships VALUES(?,?,?,?)",
                       ("sp-bad", "alice", "owner", 0))
    auth._conn.commit()
    assert [s["space_id"] for s in auth.list_spaces(["alice"])] == [
        good["space_id"]]
    assert auth.get_space("sp-bad", ["alice"]) is None
    assert auth.get_company("co-bad", ["alice"]) is None
    assert [c["company_id"] for c in auth.list_companies("alice")] == [
        good["company_id"]]
    assert [s["space_id"] for s in auth.list_all_spaces()] == [
        good["space_id"]]


def test_legacy_store_shapes_and_task_columns(legacy):
    for bad in ({"api_key": "SECRET"}, "n" * 100000, "a\nb", Evil("a\nb")):
        with pytest.raises(ValueError):
            legacy.create_space("alice", bad)
    with pytest.raises(ValueError):
        legacy.create_space("alice", "ok", intro={"api_key": "SECRET"})
    space = legacy.create_space("alice", "Room")
    sid = space["space_id"]
    assert legacy.get_space(["x"]) is None
    assert legacy.delete_space({"a": 1}) is False
    with pytest.raises(ValueError):
        legacy.add_task(sid, {"api_key": "SECRET"}, "alice")
    with pytest.raises(ValueError):
        legacy.add_task(sid, "t", {"api_key": "SECRET"})
    task = legacy.add_task(sid, " 写方案 ", created_by="alice",
                           assignee=" bob ")
    assert task["status"] == "todo"
    assert task["assignee"] == "bob"
    with pytest.raises(ValueError):
        legacy.update_task(task["item_id"], sid,
                           title={"api_key": "SECRET"})
    with pytest.raises(ValueError):
        legacy.update_task(task["item_id"], sid, status=Evil("bogus"))
    assert legacy.get_task(task["item_id"], sid)["title"] == "写方案"


def test_legacy_garbage_rows_skipped(legacy, tmp_path):
    good = legacy.create_space("alice", "Good")
    conn = sqlite3.connect(str(tmp_path / "legacy.db"))
    conn.execute("INSERT INTO spaces VALUES(?,?,?,?,?,?)",
                 ("space-bad", b"blob", "i" * 5000, "role:admin",
                  float("inf"), "txt"))
    conn.execute("INSERT INTO space_members VALUES(?,?,?,?)",
                 ("space-bad", "alice", "superuser", float("inf")))
    conn.commit()
    conn.close()
    assert [s["space_id"] for s in legacy.list_spaces({"alice"})] == [
        good["space_id"]]
    assert legacy.get_space("space-bad", principals={"alice"}) is None


def test_adapter_principals_and_migrate(auth, legacy, tmp_path):
    mine = auth.create_company("Mine", "alice")
    other = auth.create_company("Other", "a")
    adapter = ConvergedSpaces(auth, legacy)
    # 裸串是一个主体：alice 只见自己的，不逐字拆见 a 的
    ids = [s["space_id"] for s in adapter.list_spaces("alice")]
    assert ids == [mine["space_id"]]
    assert other["space_id"] not in ids
    assert adapter.get_space(mine["space_id"],
                             [{"api_key": "SECRET"}]) is None
    assert adapter.get_space(["x"], ["alice"]) is None
    # dry_run 只有真 True 干跑；"false" 真迁移
    legacy.create_space("carol", "LegacyRoom")
    report = migrate_legacy_spaces(auth, str(tmp_path / "legacy.db"),
                                   dry_run="false")
    assert report["dry_run"] is False
    assert report["created"] == 1
    # 一行垃圾 legacy 名不拖垮整批
    conn = sqlite3.connect(str(tmp_path / "legacy.db"))
    conn.execute("INSERT INTO spaces VALUES(?,?,?,?,?,?)",
                 ("space-junk", b"blob", "", "dave", 0, 0))
    conn.commit()
    conn.close()
    legacy.create_space("erin", "SecondRoom")
    report2 = migrate_legacy_spaces(auth, str(tmp_path / "legacy.db"))
    assert report2["created"] == 1
    assert report2.get("spaces_skipped_invalid_name") == 1
