"""多机同步差分：时区 LWW/同刻冲突/重放去重/跨 owner 负测/墓碑先到。

判定权威：src.common.iso_time.iso_order_key（python-dateutil）。
旧字符串直比在偏移混排时判错，本文件逐项钉死新口径。
"""
from __future__ import annotations

import os

import pytest

from src.common.iso_time import iso_order_key
from src.sync import service as sync_service
from src.sync import state as sync_state
from src.sync.engine import build_bundle, bundle_sha, make_entity, merge_bundle, verify_bundle

OWNER = "sync-owner"


class FakeAdapter:
    def __init__(self):
        self.rows = {}
        self.tombs = {}

    def get(self, kind, entity_id):
        row = self.rows.get((kind, entity_id))
        return dict(row) if row else None

    def put(self, kind, entity):
        self.rows[(kind, entity["id"])] = dict(entity)

    def delete(self, kind, entity_id):
        self.rows.pop((kind, entity_id), None)

    def tombstone_at(self, kind, entity_id):
        return self.tombs.get((kind, entity_id))

    def record_tombstone(self, kind, entity_id, deleted_at):
        self.tombs[(kind, entity_id)] = deleted_at

    def merge_append_only(self, kind, entity):
        return "identical", []


def _bundle(entities, owner=OWNER):
    return build_bundle("node-x", owner, entities)


def _merge(bundle, adapter, conflicts=None):
    return merge_bundle(
        bundle, adapter,
        conflict_logger=(conflicts.append if conflicts is not None else lambda c: None),
        expected_owner=OWNER,
    )


def test_iso_order_key_offsets_and_fail_closed():
    assert iso_order_key("2026-12-19T10:00:00+08:00") < iso_order_key("2026-12-19T03:00:00Z")
    assert iso_order_key("2026-12-19T02:00:00Z") == iso_order_key("2026-12-19T10:00:00+08:00")
    assert iso_order_key("") == iso_order_key("not-a-time") == (0, 0.0)
    assert iso_order_key(None) == (0, 0.0)
    assert iso_order_key("2026-12-19T02:00:00") == iso_order_key("2026-12-19T02:00:00Z")


def test_offset_remote_older_than_local_kept_not_overwritten():
    adapter = FakeAdapter()
    adapter.put("workbench_bots", make_entity(
        "workbench_bots", "b1", "2026-12-19T03:00:00Z", {"name": "本地新"}))
    # 字面 "10:00+08:00" > "03:00Z"，实际 02:00Z 更旧：旧口径会覆盖。
    report = _merge(_bundle([make_entity(
        "workbench_bots", "b1", "2026-12-19T10:00:00+08:00", {"name": "远端旧"})]), adapter)
    assert report["kept"] == 1 and report["applied"] == 0 and report["conflict_count"] == 0
    assert adapter.rows[("workbench_bots", "b1")]["payload"]["name"] == "本地新"


def test_same_instant_different_representation_is_conflict():
    adapter = FakeAdapter()
    adapter.put("workbench_bots", make_entity(
        "workbench_bots", "b1", "2026-12-19T02:00:00Z", {"name": "本地"}))
    conflicts = []
    report = _merge(_bundle([make_entity(
        "workbench_bots", "b1", "2026-12-19T10:00:00+08:00", {"name": "远端"})]),
        adapter, conflicts)
    assert report["conflict_count"] == 1 and len(conflicts) == 1
    assert adapter.rows[("workbench_bots", "b1")]["payload"]["name"] == "本地"


def test_cross_owner_bundle_rejected_wholesale():
    adapter = FakeAdapter()
    bundle = _bundle([make_entity(
        "workbench_bots", "b1", "2026-12-19T02:00:00Z", {"name": "他人"})],
        owner="other-owner")
    with pytest.raises(ValueError, match="归属"):
        _merge(bundle, adapter)
    assert adapter.rows == {}
    with pytest.raises(ValueError, match="归属"):
        verify_bundle(_bundle([], owner=""), expected_owner=OWNER)


def test_entity_sha_lie_rejected():
    entity = make_entity("workbench_bots", "b1", "2026-12-19T02:00:00Z", {"name": "真"})
    entity["payload"] = {"name": "假"}  # sha 仍是旧内容的
    bundle = _bundle([entity])
    bundle["bundle_sha256"] = bundle_sha(bundle)  # 整包验签能过，逐实体复算必须拦
    with pytest.raises(ValueError, match="实体校验"):
        _merge(bundle, FakeAdapter())


def test_delete_first_then_older_create_does_not_resurrect():
    adapter = FakeAdapter()
    report = _merge(_bundle([make_entity(
        "workbench_bots", "b1", "2026-12-19T05:00:00Z", {}, deleted=True)]), adapter)
    assert report["deleted_applied"] == 1
    report = _merge(_bundle([make_entity(
        "workbench_bots", "b1", "2026-12-19T04:00:00Z", {"name": "旧创建"})]), adapter)
    assert report["kept"] == 1 and adapter.rows == {}
    # 比墓碑新的重建可以复活。
    report = _merge(_bundle([make_entity(
        "workbench_bots", "b1", "2026-12-19T06:00:00Z", {"name": "重建"})]), adapter)
    assert report["applied"] == 1
    assert adapter.rows[("workbench_bots", "b1")]["payload"]["name"] == "重建"


def test_duplicate_entities_fold_order_independent():
    live_new = make_entity("workbench_bots", "b1", "2026-12-19T06:00:00Z", {"name": "活"})
    tomb_old = make_entity("workbench_bots", "b1", "2026-12-19T05:00:00Z", {}, deleted=True)
    for entities in ([live_new, tomb_old], [tomb_old, live_new]):
        adapter = FakeAdapter()
        _merge(_bundle(list(entities)), adapter)
        assert adapter.rows[("workbench_bots", "b1")]["payload"]["name"] == "活"
    tomb_new = make_entity("workbench_bots", "b1", "2026-12-19T07:00:00Z", {}, deleted=True)
    for entities in ([live_new, tomb_new], [tomb_new, live_new]):
        adapter = FakeAdapter()
        adapter.put("workbench_bots", live_new)
        report = _merge(_bundle(list(entities)), adapter)
        assert report["deleted_applied"] == 1 and adapter.rows == {}


def test_replay_idempotent_and_conflict_log_deduped(tmp_path):
    adapter = FakeAdapter()
    bundle = _bundle([make_entity(
        "workbench_bots", "b1", "2026-12-19T02:00:00Z", {"name": "一"})])
    assert _merge(bundle, adapter)["applied"] == 1
    second = _merge(bundle, adapter)
    assert second["identical"] == 1 and second["applied"] == 0

    old = os.environ.get("JARVIS_DATA_DIR")
    os.environ["JARVIS_DATA_DIR"] = str(tmp_path)
    try:
        record = {"kind": "workbench_bots", "id": "b1", "reason": "same_timestamp_different_content",
                  "local_sha256": "a", "remote_sha256": "b", "from_node": "node-x"}
        assert sync_state.log_conflict(dict(record)) is True
        assert sync_state.log_conflict(dict(record)) is False  # 重放不重复留痕
        assert len(sync_state.read_conflicts()) == 1
    finally:
        if old is None:
            os.environ.pop("JARVIS_DATA_DIR", None)
        else:
            os.environ["JARVIS_DATA_DIR"] = old


def test_collect_errors_bundle_still_verifies(tmp_path):
    class FlakyAdapter:
        def collect(self, kind, since=""):
            if kind == "knowledge_docs":
                raise RuntimeError("no embedding")
            return []

    old = os.environ.get("JARVIS_DATA_DIR")
    os.environ["JARVIS_DATA_DIR"] = str(tmp_path)
    try:
        bundle = sync_service.build_local_bundle(OWNER, adapter=FlakyAdapter())
    finally:
        if old is None:
            os.environ.pop("JARVIS_DATA_DIR", None)
        else:
            os.environ["JARVIS_DATA_DIR"] = old
    assert bundle["collect_errors"] == {"knowledge_docs": "RuntimeError"}
    verify_bundle(bundle, expected_owner=OWNER)  # 旧口径此处必拒整包
