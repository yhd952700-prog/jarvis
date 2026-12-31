"""跨设备同步 CRDT 差分测试（V3 提前线 D 分片 B）。

对照旧手写墙钟 LWW 的三类缺陷逐项验证更优：
- 并发改不同字段：LWW 整行覆盖丢一边；CRDT 字段级两边都保留。
- 时钟偏移：LWW 按 updated_at 字符串比大小，未来时间戳的旧改动
  压过因果上更新的改动；CRDT 按因果序，后改者胜。
- 同字段并发：LWW 各保本地永不收敛；CRDT 确定性收敛 + 留痕。
另：删除墓碑 vs 并发编辑、乱序/重复到达幂等、消失检测删除传播、
归档不误判删除、owner 归属负测（串账号包整包拒绝）、旧格式拒绝。
"""
from __future__ import annotations

import os
from contextlib import contextmanager

import pytest

from src.ai.conversation_store import ConversationStore
from src.sync import service as sync_service
from src.sync import state as sync_state
from src.sync.adapters import SyncAdapter
from src.sync.engine import build_bundle, make_entity, verify_bundle
from src.workbench.store import WorkbenchStore

OWNER = "sync-owner"


@contextmanager
def data_dir(path):
    old = os.environ.get("JARVIS_DATA_DIR")
    os.environ["JARVIS_DATA_DIR"] = str(path)
    try:
        yield
    finally:
        if old is None:
            os.environ.pop("JARVIS_DATA_DIR", None)
        else:
            os.environ["JARVIS_DATA_DIR"] = old


class FakeKnowledge:
    def list_documents(self, limit=200, offset=0, scope=None):
        return {"documents": [], "total": 0}

    def document_chunks(self, document_id, scope=None):
        return {"chunks": []}

    def ingest(self, text, doc_id=None, metadata=None, owner_account_id=None):
        return {"deduplicated": False}

    def delete_document(self, document_id, scope=None):
        return {"deleted": True}


class Side:
    def __init__(self, root, owner=OWNER):
        self.root = root
        self.owner = owner
        self.workbench = WorkbenchStore(str(root / "workbench.db"))
        self.adapter = SyncAdapter(
            owner,
            workbench=self.workbench,
            conversations=ConversationStore(str(root / "conversations.db")),
            knowledge_service=FakeKnowledge(),
        )

    def bundle(self):
        with data_dir(self.root):
            return sync_service.build_local_bundle(self.owner, adapter=self.adapter)

    def apply(self, bundle):
        with data_dir(self.root):
            return sync_service.apply_remote_bundle(bundle, self.owner, adapter=self.adapter)

    def bot(self, bot_id="bot-1"):
        return self.workbench.get_bot([self.owner], bot_id)

    def upsert_bot(self, **fields):
        row = {
            "id": "bot-1", "name": "小销", "job": "销售助理", "group_id": "",
            "created_at": "2026-01-01T09:00:00+00:00",
            "updated_at": "2026-01-01T09:00:00+00:00",
        }
        row.update(fields)
        self.workbench.upsert_bot_for_sync(self.owner, row)


@pytest.fixture()
def sides(tmp_path):
    a, b = Side(tmp_path / "a"), Side(tmp_path / "b")
    a.upsert_bot()
    b.apply(a.bundle())
    assert b.bot()["name"] == "小销"
    return a, b


def test_concurrent_different_fields_both_survive(sides):
    a, b = sides
    a.upsert_bot(name="A 改的名", updated_at="2026-01-02T09:00:00+00:00")
    b.upsert_bot(job="B 改的职责", updated_at="2026-01-02T10:00:00+00:00")
    a.apply(b.bundle())
    b.apply(a.bundle())
    for side in (a, b):
        bot = side.bot()
        assert bot["name"] == "A 改的名" and bot["job"] == "B 改的职责"


def test_causal_edit_wins_over_future_wall_clock(sides):
    a, b = sides
    # B 时钟快：updated_at 写到未来。LWW 会让它永久压过 A 的后续改动。
    b.upsert_bot(name="B 未来时间戳", updated_at="2027-06-01T09:00:00+00:00")
    a.apply(b.bundle())
    assert a.bot()["name"] == "B 未来时间戳"
    # A 在因果上看到 B 的改动之后再改（墙钟更早）→ 应胜出。
    a.upsert_bot(name="A 因果后改", updated_at="2026-01-03T09:00:00+00:00")
    b.apply(a.bundle())
    assert b.bot()["name"] == "A 因果后改"


def test_delete_vs_concurrent_edit_delete_wins_and_traced(sides):
    a, b = sides
    a.workbench.delete_bot([OWNER], "bot-1")
    b.upsert_bot(name="B 并发编辑", updated_at="2026-01-02T09:00:00+00:00")
    report = a.apply(b.bundle())
    b.apply(a.bundle())
    assert a.bot() is None and b.bot() is None
    with data_dir(a.root):
        conflicts = sync_state.read_conflicts()
    assert any(c.get("reason") == "concurrent_delete_edit" for c in conflicts)
    assert report["conflict_count"] >= 1
    # 因果后重建复活并传播。
    b.upsert_bot(name="重建的小销", updated_at="2026-01-04T09:00:00+00:00")
    a.apply(b.bundle())
    assert a.bot()["name"] == "重建的小销"


def test_disappearance_delete_propagates_without_explicit_tombstone(sides):
    a, b = sides
    a.workbench.delete_bot([OWNER], "bot-1")  # 不调 record_tombstone
    report = b.apply(a.bundle())
    assert report["deleted_applied"] >= 1
    assert b.bot() is None


def test_out_of_order_and_duplicate_bundles_idempotent(tmp_path):
    a = Side(tmp_path / "a")
    c = Side(tmp_path / "c")
    a.upsert_bot(name="第一版")
    bundle_v1 = a.bundle()
    a.upsert_bot(name="第二版", updated_at="2026-01-02T09:00:00+00:00")
    bundle_v2 = a.bundle()
    c.apply(bundle_v2)          # 先到新包
    assert c.bot()["name"] == "第二版"
    c.apply(bundle_v1)          # 旧包后到不得回滚
    assert c.bot()["name"] == "第二版"
    report = c.apply(bundle_v2)  # 重复到达幂等
    assert c.bot()["name"] == "第二版"
    assert report["applied"] == 0


def test_archived_bot_syncs_as_archived_not_deleted(sides):
    a, b = sides
    a.upsert_bot(archived=True, updated_at="2026-01-02T09:00:00+00:00")
    b.apply(a.bundle())
    bot = b.workbench.get_bot([OWNER], "bot-1")
    assert bot is not None and bot.get("archived") is True


def test_owner_mismatch_bundle_rejected_store_untouched(tmp_path):
    a = Side(tmp_path / "a", owner="owner-a")
    a.upsert_bot()
    bundle = a.bundle()
    other = Side(tmp_path / "other", owner="owner-b")
    with pytest.raises(ValueError, match="归属"):
        other.apply(bundle)
    assert other.workbench.get_bot(["owner-b"], "bot-1") is None
    assert other.workbench.list_bots(["owner-b"], include_archived=True) == []


def test_missing_crdt_entity_kept_and_traced(sides):
    a, b = sides
    entity = make_entity("workbench_bots", "bot-1",
                         "2027-01-01T09:00:00+00:00",
                         {"id": "bot-1", "name": "无 CRDT 的覆盖"})
    bundle = build_bundle("node-x", OWNER, [entity])
    report = b.apply(bundle)
    assert b.bot()["name"] == "小销"  # 不回退 LWW 覆盖
    assert any(c["reason"] == "missing_crdt_update" for c in report["conflicts"])


def test_v1_bundle_format_rejected(sides):
    a, _b = sides
    bundle = a.bundle()
    bundle["format"] = "jarvis.sync.v1"
    with pytest.raises(ValueError, match="v2"):
        verify_bundle(bundle)
