"""trash-check guard 20261226: file trash + account trash shapes."""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone

import pytest
from fastapi import HTTPException


def _ctx(principal, *, root=False, subtree=None):
    from src.gateway.account_context import AccountContext
    from src.kernels.identity import _accounts

    node = _accounts.AccountNode(
        principal=principal,
        parent_id=None if root else "root-a",
        depth=0 if root else 1,
        root_id=principal if root else "root-a",
    )
    return AccountContext(
        principal=principal, node=node,
        subtree=tuple(subtree or (principal,)),
    )


ALICE = _ctx("alice")


@pytest.fixture
def ws(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "dataroot"))
    (tmp_path / "dataroot/file_trash").mkdir(parents=True)
    return tmp_path


def _entry(ws, backup_id, *, account="alice", space_id="", area="legacy",
           path=None, stored="gone.txt", content="secret", record_extra=None):
    d = ws / "dataroot/file_trash" / backup_id
    d.mkdir(parents=True)
    if stored and stored not in (".", ".."):
        (d / stored).write_text(content, encoding="utf-8")
    record = {
        "backup_id": backup_id, "account": account, "space_id": space_id,
        "area": area, "path": path or f"accounts/{account}/{stored}",
        "kind": "文件", "deleted_by": account, "deleted_at": 1766000000,
        "stored_name": stored, "approval_id": "ap1",
    }
    record.update(record_extra or {})
    (d / "backup.json").write_text(json.dumps(record), encoding="utf-8")
    return d


def _status(fn):
    with pytest.raises(HTTPException) as exc:
        fn()
    return exc.value


def test_trash_value_judgements():
    from src.common.trash_value import (
        clean_account_trash, judged_confirm, judged_purge_due,
        judged_stored_name, judged_trash_area,
    )

    class P:
        confirm = "false"

    assert judged_confirm(P()) is False
    assert judged_confirm(None) is False
    assert judged_confirm({"confirm": True}) is False
    ok = type("Q", (), {"confirm": True})()
    assert judged_confirm(ok) is True
    for bad in ("", ".", "..", "backup.json", "a/b", "a\\b", {"x": 1},
                None, "a\x00b"):
        assert judged_stored_name(bad) is None, bad
    assert judged_stored_name("gone.txt") == "gone.txt"
    assert judged_trash_area("shared", space=True) == "shared"
    assert judged_trash_area("garbage", space=True) is None
    assert judged_trash_area("legacy", space=False) == "legacy"
    assert judged_trash_area("", space=False) == "legacy"
    assert judged_trash_area("shared", space=False) is None
    moment = datetime(2026, 1, 1, tzinfo=timezone.utc)
    assert judged_purge_due(
        {"status": "in_trash", "purge_after": "2020-01-01"}, moment) is True
    assert judged_purge_due(
        {"status": "restored",
         "purge_after": "2020-01-01T00:00:00+00:00"}, moment) is False
    assert judged_purge_due({"status": "in_trash",
                             "purge_after": {"x": 1}}, moment) is False
    assert judged_purge_due(["x"], moment) is False
    cleaned = clean_account_trash({"account_trash": {
        "bob": {"principal": {"token": "x"}, "status": "in_trash",
                "reason": {"a": 1}, "retention_days": "30",
                "deleted_at": "2025-12-01T00:00:00+00:00",
                "purge_after": "2025-12-31T00:00:00+00:00"},
        "eve": ["junk"],
        "max": {"status": "restored", "purge_after": "2020-01-01"},
    }})
    assert list(cleaned) == ["bob"]
    assert cleaned["bob"]["principal"] == "bob"
    assert cleaned["bob"]["reason"] == ""
    assert cleaned["bob"]["retention_days"] is None
    assert clean_account_trash({"account_trash": ["x"]}) == {}
    assert clean_account_trash(["x"]) == {}


def test_restore_garbage_stored_name_never_moves_trash(ws):
    from src.gateway import files as f

    for bid, stored in (("bkempty", ""), ("bkdot", ".."),
                        ("bkjson", "backup.json"), ("bkslash", "sub/gone.txt")):
        d = _entry(ws, bid, stored="gone.txt",
                   path=f"accounts/alice/{bid}.txt",
                   record_extra={"stored_name": stored})
        err = _status(lambda bid=bid: f.restore_deleted_file(
            bid, context=ALICE))
        assert err.status_code in (400, 500)
        assert (d / "gone.txt").exists()
        assert (ws / "dataroot/file_trash").is_dir()
        assert not (ws / f"accounts/alice/{bid}.txt").exists()


def test_restore_symlinked_backup_dir_refused(ws):
    from src.gateway import files as f

    outside = ws / "outside"
    outside.mkdir()
    (outside / "keep.txt").write_text("keep", encoding="utf-8")
    (outside / "backup.json").write_text(json.dumps({
        "backup_id": "bklink", "account": "alice", "space_id": "",
        "area": "legacy", "path": "accounts/alice/keep.txt",
        "stored_name": "keep.txt"}), encoding="utf-8")
    try:
        os.symlink(outside, ws / "dataroot/file_trash/bklink")
    except OSError:
        pytest.skip("no symlink")
    err = _status(lambda: f.restore_deleted_file("bklink", context=ALICE))
    assert err.status_code in (400, 404, 500)
    assert (outside / "keep.txt").exists()


def test_purge_confirm_only_true_and_list_id_is_dir_name(ws, monkeypatch):
    from src.gateway import files as f

    monkeypatch.setattr(f, "_audit_trash_purge", lambda *a: None)
    d = _entry(ws, "bkreal", stored="x.txt",
               record_extra={"backup_id": "bkforged"})
    assert f.list_trash(context=ALICE)["entries"][0]["backup_id"] == "bkreal"
    garbage = type("P", (), {"confirm": "false"})()
    err = _status(lambda: f.purge_deleted_file("bkreal", garbage,
                                               context=ALICE))
    assert err.status_code == 400
    assert (d / "x.txt").exists()
    err = _status(lambda: f.purge_all_deleted_files(None, context=ALICE))
    assert err.status_code == 400
    assert (d / "x.txt").exists()


def test_space_garbage_area_invisible_and_viewer_cannot_purge(ws, monkeypatch):
    from src.gateway import files as f

    monkeypatch.setattr(f.file_space, "context_space_role",
                        lambda ctx, sid: "viewer")
    record = {"space_id": "s1", "area": "garbage", "account": "bob"}
    assert f._trash_visible(ALICE, record) is False
    assert f._trash_purge_gate(ALICE, record) == "neutral"
    assert f._trash_visible(ALICE, ["junk"]) is False
    assert f._trash_purge_gate(ALICE, None) == "neutral"


def test_find_by_approval_empty_and_record_id_from_dir(ws):
    from src.gateway import files as f

    _entry(ws, "bk1", record_extra={"approval_id": "", "backup_id": "forged"})
    assert f._find_trash_by_approval("") is None
    assert f._find_trash_by_approval({"x": 1}) is None
    _entry(ws, "bk2", stored="y.txt",
           record_extra={"approval_id": "ap9", "backup_id": "forged2"})
    found = f._find_trash_by_approval("ap9")
    assert found["backup_id"] == "bk2"


def test_account_trash_garbage_state_and_status(monkeypatch):
    from src.gateway import a3m

    monkeypatch.setattr(a3m, "load_state",
                        lambda: {"account_trash": ["x"]})
    assert a3m.list_trash() == []
    out = a3m.purge_expired_trash("root")
    assert out == {"purged": [], "skipped_not_due": []}

    state = {"account_trash": {
        "bob": {"principal": "bob", "status": "restored",
                "deleted_at": "2019-01-01T00:00:00+00:00",
                "purge_after": "2020-01-01T00:00:00+00:00"},
        "carol": {"principal": "carol", "status": "in_trash",
                  "deleted_at": "2019-01-01",
                  "purge_after": "2020-01-01"},
        "eve": ["junk"],
    }}
    monkeypatch.setattr(a3m, "load_state", lambda: state)
    purged = []
    monkeypatch.setattr(a3m, "_purge_account_data",
                        lambda p: purged.append(p))
    monkeypatch.setattr(a3m, "save_state", lambda s: None)
    monkeypatch.setattr(a3m, "_owner_audit", lambda *a: None)
    out = a3m.purge_expired_trash(
        "root", now=datetime(2026, 1, 1, tzinfo=timezone.utc))
    assert purged == ["carol"]
    assert out["purged"] == ["carol"]
    # garbage moment: nothing purged, no crash
    purged.clear()
    out = a3m.purge_expired_trash("root", now="banana")
    assert purged == [] and out["purged"] == []
    # list cleans garbage fields, drops restored/junk
    listed = a3m.list_trash()
    assert [row["principal"] for row in listed] == ["carol"]


def test_record_trash_container_principal_refused():
    from src.gateway import a3m

    with pytest.raises((TypeError, ValueError)):
        a3m._record_trash({}, {"token": "x"}, reason={"a": 1})
    state = {"account_trash": ["x"]}
    entry = a3m._record_trash(state, "alice", reason="deleted_by_owner")
    assert entry["principal"] == "alice"
    assert state["account_trash"]["alice"]["status"] == "in_trash"
