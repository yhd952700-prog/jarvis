import os

from src.gateway import file_space as fs


class _Store:
    def get_space(self, sid, *a):
        return {"owner": "a", "name": {"k": "SECRET"}, "space_id": sid,
                "company_id": {"c": "SECRET"}}

    def get_membership(self, sid, p):
        return {"role": {"r": "SECRET"}, "space_id": sid}

    def list_memberships(self, p):
        return [{"space_id": "sp-1", "company_id": {"c": "SECRET"},
                 "role": ["SECRET"]}, "junk",
                {"space_id": "sp-2", "role": "viewer"}]

    def list_spaces(self, owners):
        return [{"space_id": "sp-3", "name": {"n": "SECRET"},
                 "company_id": 123}, "junk"]

    def bot_binding(self, o):
        return {"space_id": 123}


def _with_store(monkeypatch, store=None):
    monkeypatch.setattr(fs, "_store", lambda: store or _Store())


def test_space_id_only_real_text(monkeypatch):
    assert fs.valid_space_id("sp-1") is True
    assert fs.valid_space_id(123) is False
    assert fs.valid_space_id(True) is False
    assert fs.valid_space_id({"x": "SECRET"}) is False


def test_role_garbage_fail_closed_no_fake_owner(monkeypatch):
    _with_store(monkeypatch)
    # 容器 role 绝不 repr 骑行、绝不读成可写 member
    assert fs.space_role_for("alice", (), False, "sp-1") is None
    # is_root="false" + 裸串 subtree 逐字拆不得造假 owner
    class S(_Store):
        def get_membership(self, sid, p):
            return None
    _with_store(monkeypatch, S())
    assert fs.space_role_for("bob", "alice", "false", "sp-1") is None
    assert fs.legacy_private_allowed("bob", "alice", "false", "a") is False


def test_caller_and_owner_rows_clean(monkeypatch):
    _with_store(monkeypatch)

    class Ctx:
        principal = "alice"
        subtree = "bob"
        is_root = "false"

    out = fs.caller_spaces(Ctx())
    assert "SECRET" not in repr(out)
    assert [s["space_id"] for s in out] == ["sp-2"]
    assert out[0]["role"] == "viewer"
    # 容器 owner / int binding 不造假 space id；坏行不毒化好行
    assert fs.owner_space_ids({"o": "SECRET"}) == []
    assert fs.owner_space_ids("alice") == ["sp-1", "sp-2"]

    class S2(_Store):
        def get_space(self, sid, *a):
            return {"owner": {"o": "SECRET"}}

    _with_store(monkeypatch, S2())
    assert fs.space_owner("sp-1") is None


def test_parse_space_rel_judged():
    assert fs.parse_space_rel({"a": "SECRET"}) is None
    assert fs.parse_space_rel(r"spaces\sp-1\shared\a.txt") == (
        "sp-1", "shared", "", "a.txt")
    assert fs.parse_space_rel("spaces/sp-1/accounts/../shared")[1] == "invalid"
    assert fs.parse_space_rel("spaces/sp-1/accounts/alice/a.txt") == (
        "sp-1", "private", "alice", "a.txt")


def test_migrate_flags_and_manifest(tmp_path):
    ws = tmp_path / "ws"
    (ws / "accounts" / "alice").mkdir(parents=True)
    (ws / "accounts" / "alice" / "a.txt").write_text("x")
    puts = []

    class S:
        def bot_binding(self, o):
            return {"space_id": "sp-1"}

        def list_memberships(self, o):
            return []

        def get_file_space_map(self, *a):
            return {"manifest": "abc"}

        def put_file_space_map(self, *a):
            puts.append(a)

        def list_all_spaces(self):
            return [{"space_id": "sp-1"}]

    # dry_run="false" 不是真 True -> 真迁移；include_public="false" -> 不迁公共区
    out = fs.migrate_legacy_accounts(
        str(ws), store=S(), dry_run="false", include_public="false")
    assert out["dry_run"] is False
    assert out["public"] is None
    assert (ws / "spaces" / "sp-1" / "accounts" / "alice" / "a.txt").exists()
    assert puts and puts[0][-1] == ["a.txt"]


def test_rollback_traversal_refused(tmp_path):
    deleted = []

    class S:
        def get_file_space_map(self, *a):
            return {"manifest": "[]"}

        def delete_file_space_map(self, *a):
            deleted.append(a)

    out = fs.rollback_file_space(
        str(tmp_path), "../../etc", "../..", area="garbage", store=S())
    assert out["rolled_back"] is False
    assert deleted == []
    assert "SECRET" not in repr(out)
    assert os.listdir(tmp_path) == []
