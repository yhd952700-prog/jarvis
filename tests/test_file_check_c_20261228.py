import os

from src.common.file_value import (
    judged_area, judged_manifest, judged_principal, judged_row,
    judged_space_id)
from src.gateway import file_space as fs

TOK = "A" * 24


class EvilStr(str):
    def __eq__(self, other):
        return True

    __hash__ = str.__hash__


def test_space_id_shadow_reserved_evil():
    assert judged_space_id("sp-1") == "sp-1"
    # 大小写影子同一身份（Windows 同目录），不双份
    assert judged_space_id("SP-1") == "sp-1"
    for bad in ("con", "CON", "shared", "accounts", "spaces", "sp-",
                EvilStr("sp-2"), "sp 1", "sp.1"):
        assert judged_space_id(bad) is None, bad


def test_principal_second_identities_refused():
    assert judged_principal("alice") == "alice"
    assert judged_principal("café") == "café"
    assert judged_principal("中文") == "中文"
    assert judged_principal("alice@example.com") == "alice@example.com"
    for bad in ("alice:ads", "alice::$DATA", "%61lice", "alice%2fbob",
                "CON", "con.txt", "alice.", "agent:alice",
                "alice", "́alice", f"sk-{TOK}", f"s.k-{TOK}",
                EvilStr("alice")):
        assert judged_principal(bad) is None, bad


def test_area_row_evil():
    assert judged_area("private") == "private"
    assert judged_area("shared") == "shared"
    assert judged_area(EvilStr("garbage")) is None
    assert judged_area("PRIVATE") is None

    class EvilDict(dict):
        def get(self, k, d=None):
            raise RuntimeError("boom")

    assert judged_row(EvilDict()) is None
    row = {"a": 1}
    out = judged_row(row)
    assert out == {"a": 1} and out is not row


def test_manifest_traversal_secret_dedupe():
    assert judged_manifest(
        ["a.txt", "dir/b.txt", "café.txt", "a.txt"]) == [
        "a.txt", "dir/b.txt", "café.txt"]
    bad = ["../etc/passwd", "/abs/x", "a/../../b", f"sk-{TOK}.txt",
           "CON", "x:ads", "%2e%2e/x", "a//b", "./a.txt",
           EvilStr("evil.txt"), "x" * 2000, "a/./b", "a\\b.txt"]
    assert judged_manifest(bad) == []
    assert judged_manifest('["a.txt","a.txt"]') == ["a.txt"]
    assert judged_manifest('["' + "a" * 2000000 + '"]') == []


def test_parse_shadow_traversal_invalid():
    assert fs.parse_space_rel("spaces/sp-1/shared/a.txt") == (
        "sp-1", "shared", "", "a.txt")
    assert fs.parse_space_rel("spaces/SP-1/shared/a.txt") == (
        "sp-1", "shared", "", "a.txt")
    for bad in ("spaces/sp-1/shared/../../etc/passwd",
                "spaces/sp-1/shared/%2e%2e/%2e%2e/etc",
                "Spaces/sp-1/shared/a.txt",
                "spaces/sp-1/SHARED/a.txt",
                "spaces/sp-1/accounts/alice:ads/a.txt",
                "spaces/sp-1/accounts/CON/a.txt",
                "spaces/sp-1/shared/CON",
                "spaces/sp-1/shared/a.txt:ads"):
        assert fs.parse_space_rel(bad)[1] == "invalid", bad
    assert fs.parse_space_rel("other/a.txt") is None


def test_dirs_and_rollback_and_copy(tmp_path):
    for fn, args in ((fs.space_dir, ("../etc",)),
                     (fs.shared_dir, ("con",)),
                     (fs.space_private_dir, ("sp-1", "../../etc")),
                     (fs.legacy_private_dir, ("../etc",))):
        try:
            fn(str(tmp_path), *args)
        except ValueError:
            pass
        else:
            raise AssertionError((fn, args))
    assert fs.space_dir(str(tmp_path), "SP-1").endswith(
        os.path.join("spaces", "sp-1"))

    ws = tmp_path / "ws"
    (ws / "spaces/sp-1/shared/accounts/alice").mkdir(parents=True)
    (ws / "spaces/sp-1/shared/accounts/alice/planted.txt").write_text("x")
    (ws / "spaces/sp-1/shared/.data").mkdir(parents=True)
    (ws / "spaces/sp-1/shared/.data/planted2.txt").write_text("y")
    (ws / "spaces/sp-1/shared/ok.txt").write_text("z")
    (ws / "accounts/alice").mkdir(parents=True)

    class S:
        def get_file_space_map(self, *a):
            return {"manifest": "[]"}

        def delete_file_space_map(self, *a):
            pass

    out = fs.rollback_file_space(str(ws), "", "sp-1", area="shared",
                                 store=S())
    assert out["rolled_back"] is True
    assert not (ws / "accounts/alice/planted.txt").exists()
    assert not (ws / ".data/planted2.txt").exists()
    assert (ws / "ok.txt").exists()

    src = tmp_path / "src"
    dst = tmp_path / "dst"
    src.mkdir()
    for name in ("a.db ", "a.db:ads", "a.sqlite3-journal", "b.txt"):
        (src / name).write_text("z")
    copied = fs._copy_tree_no_overwrite(str(src), str(dst), False, {})
    assert copied == ["b.txt"]
