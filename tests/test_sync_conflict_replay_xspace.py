"""多机同步差分：CRDT 唯一合并权威下的重放/跨 owner/墓碑先到。

语义合并说明（v3d CRDT × v5eco）：冲突胜负只由 pycrdt 因果合并
决定，墙钟 LWW 已删除——旧用例「时区偏移判新旧」「同刻判冲突
保本地」「同包折叠」按新语义改写为「未来墙钟的因果旧版不覆盖」
「同字段并发确定性收敛+留痕」「同包重复逐条入 Doc 顺序无关」。
v5eco 的 fail-closed 面原样保留并继续钉死：owner 跨账号整包拒绝、
逐实体 sha 复算、删除先到记墓碑防复活、冲突留痕重放去重、
collect_errors 在验签范围内。iso_order_key 仍是时间戳比较
（水位/展示戳/墓碑账本）的唯一权威，只是不再决定合并胜负。
"""
from __future__ import annotations

import os

import pytest

from src.common.iso_time import iso_order_key
from src.sync import service as sync_service
from src.sync import state as sync_state
from src.sync.engine import (
    build_bundle, bundle_sha, make_entity, merge_bundle, reconcile_doc,
    verify_bundle,
)

OWNER = "sync-owner"
KIND = "workbench_bots"


class FakeAdapter:
    def __init__(self):
        self.rows = {}
        self.tombs = {}
        self.docs = {}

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

    def client_id(self):
        return 999

    def local_doc(self, kind, entity_id):
        return self.docs.get((kind, entity_id))

    def save_doc(self, kind, entity_id, doc_b64):
        self.docs[(kind, entity_id)] = doc_b64

    def flush_docs(self):
        pass

    def merge_append_only(self, kind, entity):
        return "identical", []


def _doc(payload, client_id, base=None, deleted=False):
    return reconcile_doc(
        base, None if deleted else payload,
        deleted=deleted, client_id=client_id,
    )[0]


def _ent(payload, updated_at, doc, deleted=False):
    return make_entity(KIND, "b1", updated_at, payload,
                       deleted=deleted, crdt=doc)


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


def test_future_wall_clock_causally_older_remote_kept():
    # 旧 LWW 用例的 CRDT 版：远端墙钟在未来（偏移写法字面更大），
    # 但因果上是本地的祖先版 → 不覆盖、不冲突。
    base = _doc({"name": "初版"}, 111)
    local_doc = _doc({"name": "本地新"}, 999, base=base)
    adapter = FakeAdapter()
    adapter.put(KIND, _ent({"name": "本地新"}, "2026-12-19T03:00:00Z", local_doc))
    adapter.docs[(KIND, "b1")] = local_doc
    report = _merge(_bundle([_ent(
        {"name": "初版"}, "2027-12-19T10:00:00+08:00", base)]), adapter)
    assert report["kept"] == 1 and report["applied"] == 0
    assert report["conflict_count"] == 0
    assert adapter.rows[(KIND, "b1")]["payload"]["name"] == "本地新"


def test_concurrent_same_field_converges_and_traced():
    # 旧「同刻冲突保本地」用例的 CRDT 版：同字段并发不再各保本地，
    # 两边确定性收敛到同一胜者并留痕；重放不再重复冲突。
    base = _doc({"name": "初版"}, 111)
    local_doc = _doc({"name": "本地"}, 999, base=base)
    remote_doc = _doc({"name": "远端"}, 222, base=base)
    local_ent = _ent({"name": "本地"}, "2026-12-19T02:00:00Z", local_doc)
    remote_ent = _ent({"name": "远端"}, "2026-12-19T10:00:00+08:00", remote_doc)

    adapter = FakeAdapter()
    adapter.put(KIND, local_ent)
    adapter.docs[(KIND, "b1")] = local_doc
    conflicts = []
    report = _merge(_bundle([remote_ent]), adapter, conflicts)
    assert report["conflict_count"] == 1 and len(conflicts) == 1
    assert conflicts[0]["reason"] == "concurrent_edit_merged"
    winner = adapter.rows[(KIND, "b1")]["payload"]["name"]
    assert winner in ("本地", "远端")

    mirror = FakeAdapter()
    mirror.put(KIND, remote_ent)
    mirror.docs[(KIND, "b1")] = remote_doc
    _merge(_bundle([local_ent]), mirror)
    assert mirror.rows[(KIND, "b1")]["payload"]["name"] == winner

    replay = _merge(_bundle([remote_ent]), adapter)
    assert replay["conflict_count"] == 0 and replay["applied"] == 0


def test_cross_owner_bundle_rejected_wholesale():
    adapter = FakeAdapter()
    bundle = _bundle([make_entity(
        KIND, "b1", "2026-12-19T02:00:00Z", {"name": "他人"})],
        owner="other-owner")
    with pytest.raises(ValueError, match="归属"):
        _merge(bundle, adapter)
    assert adapter.rows == {}
    with pytest.raises(ValueError, match="归属"):
        verify_bundle(_bundle([], owner=""), expected_owner=OWNER)


def test_entity_sha_lie_rejected():
    entity = make_entity(KIND, "b1", "2026-12-19T02:00:00Z", {"name": "真"})
    entity["payload"] = {"name": "假"}  # sha 仍是旧内容的
    bundle = _bundle([entity])
    bundle["bundle_sha256"] = bundle_sha(bundle)  # 整包验签能过，逐实体复算必须拦
    with pytest.raises(ValueError, match="实体校验"):
        _merge(bundle, FakeAdapter())


def test_delete_first_then_older_create_does_not_resurrect():
    base = _doc({"name": "初版"}, 111)
    tomb_doc = _doc(None, 222, base=base, deleted=True)
    adapter = FakeAdapter()
    report = _merge(_bundle([_ent(
        {}, "2026-12-19T05:00:00Z", tomb_doc, deleted=True)]), adapter)
    assert report["deleted_applied"] == 1
    assert adapter.tombs[(KIND, "b1")] == "2026-12-19T05:00:00Z"
    # 因果上在删除之前的旧创建后到不得复活（tombstone-first）。
    report = _merge(_bundle([_ent(
        {"name": "初版"}, "2026-12-19T04:00:00Z", base)]), adapter)
    assert report["kept"] == 1 and adapter.rows == {}
    # 删除墓碑重放幂等。
    report = _merge(_bundle([_ent(
        {}, "2026-12-19T05:00:00Z", tomb_doc, deleted=True)]), adapter)
    assert report["identical"] == 1 and adapter.rows == {}
    # 因果上在删除之后重建可以复活（墙钟新旧无关）。
    resurrect_doc = _doc({"name": "重建"}, 222, base=tomb_doc)
    report = _merge(_bundle([_ent(
        {"name": "重建"}, "2026-12-19T01:00:00Z", resurrect_doc)]), adapter)
    assert report["applied"] == 1
    assert adapter.rows[(KIND, "b1")]["payload"]["name"] == "重建"


def test_duplicate_entities_in_bundle_order_independent():
    # 旧「折叠胜者」用例的 CRDT 版：同包重复逐条入 Doc，
    # 最终态与包内顺序无关。
    base = _doc({"name": "初版"}, 111)
    tomb_doc = _doc(None, 222, base=base, deleted=True)
    resurrect_doc = _doc({"name": "重建"}, 222, base=tomb_doc)
    tomb = _ent({}, "2026-12-19T05:00:00Z", tomb_doc, deleted=True)
    live = _ent({"name": "重建"}, "2026-12-19T06:00:00Z", resurrect_doc)
    for entities in ([live, tomb], [tomb, live]):
        adapter = FakeAdapter()
        _merge(_bundle(list(entities)), adapter)
        assert adapter.rows[(KIND, "b1")]["payload"]["name"] == "重建"

    edit_doc = _doc({"name": "并发编辑"}, 333, base=base)
    edit = _ent({"name": "并发编辑"}, "2026-12-19T06:00:00Z", edit_doc)
    for entities in ([edit, tomb], [tomb, edit]):
        adapter = FakeAdapter()
        report = _merge(_bundle(list(entities)), adapter)
        assert report["deleted_applied"] == 1 and adapter.rows == {}


def test_replay_idempotent_and_conflict_log_deduped(tmp_path):
    adapter = FakeAdapter()
    doc = _doc({"name": "一"}, 111)
    bundle = _bundle([_ent({"name": "一"}, "2026-12-19T02:00:00Z", doc)])
    assert _merge(bundle, adapter)["applied"] == 1
    second = _merge(bundle, adapter)
    assert second["identical"] == 1 and second["applied"] == 0

    old = os.environ.get("JARVIS_DATA_DIR")
    os.environ["JARVIS_DATA_DIR"] = str(tmp_path)
    try:
        record = {"kind": KIND, "id": "b1", "reason": "concurrent_edit_merged",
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

        def flush_docs(self):
            pass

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
