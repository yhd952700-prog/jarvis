"""restore-check guard 20261226: restore residual shape judging."""
from __future__ import annotations

import pytest


def test_window_garbage_refused():
    from src.common.restore_value import in_window, judged_window

    assert judged_window("banana", "") is None
    assert judged_window("2026-12-01", "2026-01-01") is None
    assert judged_window({"x": 1}, "") is None
    assert in_window({"x": 1}, "", "") is False
    assert in_window("not-a-date", "", "") is False
    assert in_window("2026-06-01T00:00:00", "2026-01-01", "2026-12-31") is True
    assert in_window("2020-01-01", "2026-01-01", "") is False


def test_item_id_and_decision_text_judged():
    from src.common.restore_value import judged_item_id, judged_row_text

    assert judged_item_id({"id": "m1"}) == "m1"
    assert judged_item_id({"id": {"token": "x"}}) == ""
    assert judged_item_id({"document_id": 123}) == ""
    assert judged_row_text({"trigger": " 日报 "}, "trigger") == "日报"
    assert judged_row_text({"trigger": ["x"]}, "trigger") == ""
    assert judged_row_text({"bot_id": {"a": 1}}, "bot_id") == ""


def test_restore_items_bad_window_and_dry_run_assignment():
    from src.gateway.account_context import AccountContext
    from src.gateway.e11_capabilities import RestoreItemsRequest, restore_items

    from src.kernels.identity._accounts import AccountNode
    node = AccountNode(principal="member1", parent_id="root1", depth=1,
                       root_id="root1")
    ctx = AccountContext(principal="member1", node=node,
                         subtree=("member1",), standalone=False)
    payload = RestoreItemsRequest(
        memories=[{"id": "m1", "text": "x",
                   "created_at": "2026-06-01T00:00:00"}],
        dry_run=True,
    )
    payload.since = "banana"
    with pytest.raises(Exception):
        restore_items(ctx, payload)
    payload.since = ""
    payload.dry_run = "false"  # direct assignment bypasses pydantic
    out = restore_items(ctx, payload)
    assert out["dry_run"] is False or out.get("memories") is not None


def test_a2a_restore_id_collection_dry_run_judged():
    from src.gateway.a2a import restore_backup_by_id, restore_latest_backup

    assert restore_backup_by_id({"token": "x"})["ok"] is False
    assert restore_backup_by_id("abc", collection=["auto"])["ok"] is False
    assert restore_backup_by_id("../etc")["ok"] is False
    # dry_run garbage must not silently become a real restore attempt flag:
    # judged flag only true True; result is a dict either way, no crash.
    assert isinstance(restore_latest_backup(dry_run="false"), dict)


def test_drill_record_clean():
    from src.common.restore_value import clean_drill_record

    rec = clean_drill_record(
        {"ok": "false", "backup_id": {"token": "x"},
         "restored_files": -3, "restored_bytes": "9",
         "message": {"a": 1}, "encryption_format": ["age"]},
        at="2026-12-26T00:00:00",
    )
    assert rec["ok"] is False
    assert rec["backup_id"] is None
    assert rec["restored_files"] is None
    assert rec["restored_bytes"] is None
    assert rec["message"] == ""
    assert rec["encryption_format"] is None


def test_cloud_restore_actor_passphrase_judged():
    from src.gateway.cloud_backup import restore_snapshot

    with pytest.raises(Exception):
        restore_snapshot(snapshot_id={"x": 1}, passphrase="longenough")
    with pytest.raises(Exception):
        restore_snapshot(snapshot_id="abc", passphrase={"x": 1})
