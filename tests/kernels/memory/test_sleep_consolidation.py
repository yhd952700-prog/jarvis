"""记忆睡眠整理（V3-V10 前五项之二）测试。

判定走 regex 分词 + numpy 余弦唯一权威；落盘归 kernels/memory。
覆盖：近重复合并、偏好沉淀、过期删除、Space/scope 负测、
provenance 可追溯、状态计数不摊内容、阈值 fail-closed。
"""
from datetime import timedelta

import pytest

from src.kernels.memory import MemoryKernel, MemoryScope, MemoryTier
from src.kernels.memory.sleep import SleepJudgementError, duplicate_clusters


@pytest.fixture
def mk() -> MemoryKernel:
    return MemoryKernel(db_path=":memory:")


def test_duplicate_clusters_threshold_fail_closed():
    with pytest.raises(SleepJudgementError):
        duplicate_clusters(["a b", "a b"], threshold=0)
    with pytest.raises(SleepJudgementError):
        duplicate_clusters(["a b", "a b"], threshold=1.5)
    with pytest.raises(SleepJudgementError):
        duplicate_clusters(["a b", "a b"], threshold=True)


def test_near_duplicates_merge_with_provenance(mk):
    a = mk.store("n1", "贸易询盘要先核利润率再报价",
                 tier=MemoryTier.MID_TERM, space_id="sp-a")
    b = mk.store("n2", "贸易询盘要先核利润率再报价。",
                 tier=MemoryTier.MID_TERM, space_id="sp-a")
    mk.store("n3", "完全不同的另一件事：周末去爬山",
             tier=MemoryTier.MID_TERM, space_id="sp-a")
    result = mk.sleep_consolidate(space_id="sp-a")
    assert result["merged_clusters"] == 1
    assert result["merged_away"] == 1
    survivors = [mk.recall(k, space_id="sp-a") for k in ("n1", "n2")]
    alive = [e for e in survivors if e is not None]
    assert len(alive) == 1
    assert "sleep-consolidated" in alive[0].tags
    gone_id = (a.id if alive[0].id == b.id else b.id)
    assert gone_id in alive[0].provenance["consolidated_from"]
    assert mk.recall("n3", space_id="sp-a") is not None


def test_preference_duplicates_sediment_to_persistent(mk):
    mk.store("p1", "用户喜欢用中文回复，简洁直接",
             tier=MemoryTier.MID_TERM, tags={"preference"}, space_id="sp-a")
    mk.store("p2", "用户喜欢用中文回复简洁直接",
             tier=MemoryTier.MID_TERM, tags={"preference"}, space_id="sp-a")
    result = mk.sleep_consolidate(space_id="sp-a")
    assert result["preference_sedimented"] == 1
    assert mk.recall("p1", space_id="sp-a") is None
    assert mk.recall("p2", space_id="sp-a") is None
    sediment = mk.recall(
        "sleep:preference:p2", tier_filter=MemoryTier.PERSISTENT,
        space_id="sp-a",
    ) or mk.recall(
        "sleep:preference:p1", tier_filter=MemoryTier.PERSISTENT,
        space_id="sp-a",
    )
    assert sediment is not None
    assert sediment.tier is MemoryTier.PERSISTENT
    assert sediment.expires_at is None
    assert len(sediment.provenance["consolidated_from"]) == 2
    assert sediment.value["kind"] == "consolidation"


def test_expired_removed_and_status_counts_only(mk):
    mk.store("old", "过期内容", tier=MemoryTier.SHORT_TERM,
             ttl=timedelta(seconds=-1), space_id="sp-a")
    mk.store("keep", "保留内容", tier=MemoryTier.PERSISTENT,
             space_id="sp-a")
    before = mk.sleep_status(space_id="sp-a")
    assert before["ran"] is False
    result = mk.sleep_consolidate(space_id="sp-a")
    assert result["expired_removed"] == 1
    assert mk.recall("old", space_id="sp-a") is None
    status = mk.sleep_status(space_id="sp-a")
    assert status["ran"] is True
    assert status["expired_removed"] == 1
    # 状态只回计数，不摊记忆内容。
    assert "保留内容" not in str(status)
    # 状态条本身可删（来源可追溯可删）。
    assert mk.delete_by_key("sleep:last-run", space_id="sp-a") == 1
    assert mk.sleep_status(space_id="sp-a")["ran"] is False


def test_cross_space_never_merged(mk):
    mk.store("x1", "用户喜欢用中文回复，简洁直接",
             tier=MemoryTier.MID_TERM, tags={"preference"}, space_id="sp-a")
    mk.store("x2", "用户喜欢用中文回复，简洁直接",
             tier=MemoryTier.MID_TERM, tags={"preference"}, space_id="sp-b")
    result = mk.sleep_consolidate(space_id="sp-a")
    assert result["merged_clusters"] == 0
    assert mk.recall("x1", space_id="sp-a") is not None
    assert mk.recall("x2", space_id="sp-b") is not None
    # 别的 Space 状态计数不混入。
    assert mk.sleep_status(space_id="sp-b")["ran"] is False
    assert mk.sleep_status(space_id="sp-b")["total_entries"] == 1


def test_cross_scope_never_merged(mk):
    mk.store("s1", "同一句话重复出现在这里",
             tier=MemoryTier.MID_TERM, scope=MemoryScope.L1,
             space_id="sp-a")
    mk.store("s2", "同一句话重复出现在这里",
             tier=MemoryTier.MID_TERM, scope=MemoryScope.L5,
             space_id="sp-a")
    result = mk.sleep_consolidate(space_id="sp-a")
    assert result["merged_clusters"] == 0
    assert mk.recall("s1", scope=MemoryScope.L1, space_id="sp-a") is not None
    assert mk.recall("s2", scope=MemoryScope.L5, space_id="sp-a") is not None


def test_scheduler_manifest_registers_nightly_sleep_job():
    from src.tasks.local_handlers import (
        MEMORY_SLEEP_JOB,
        local_job_manifest,
        next_daily_memory_sleep_run,
    )
    from datetime import datetime, timezone

    specs = {s.name: s for s in local_job_manifest()}
    assert MEMORY_SLEEP_JOB in specs
    assert specs[MEMORY_SLEEP_JOB].seed == "_seed_memory_sleep"
    run_at = next_daily_memory_sleep_run(
        datetime(2026, 12, 19, 12, 0, tzinfo=timezone.utc)
    )
    assert (run_at.hour, run_at.minute) == (3, 45)
