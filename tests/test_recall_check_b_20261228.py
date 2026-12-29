"""recall-check-b 20261228 guards: shadow enum recall, garbage
tag filter widening, scope_filter tampered rows, episodic/working
shadow recall, meta accuracy fabrication."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone


def _kernel():
    from src.kernels.memory import (
        MemoryEntry, MemoryKernel, MemoryScope, MemoryTier)
    kernel = MemoryKernel(db_path=":memory:")
    now = datetime.now(timezone.utc).replace(tzinfo=None) \
        - timedelta(minutes=5)
    entry = MemoryEntry(
        id="e1", key="gpu-note", value="v1",
        tier=MemoryTier.LONG_TERM, scope=MemoryScope.L7,
        created_at=now, expires_at=None,
        tags={"ｓｅｍａｎｔｉｃ", "gpu"}, space_id="")
    kernel._entries["long_term:gpu-note"] = entry
    return kernel, entry, now


def test_kernel_shadow_enum_and_garbage_tags_fail_closed():
    from src.kernels.memory import MemoryScope, MemoryType
    kernel, entry, _now = _kernel()
    # Shadow spellings of scope/tier/type recall the same entry.
    assert kernel.recall("gpu-note", scope="ｌ7") is entry
    assert kernel.recall(
        "gpu-note", scope=MemoryScope.L7,
        tier_filter=["ｌｏｎｇ＿ｔｅｒｍ"]) is entry
    assert kernel.recall_type(
        "ｓｅｍａｎｔｉｃ", "gpu-note", scope=MemoryScope.L7) is entry
    assert kernel.recall_type(
        MemoryType.SEMANTIC, "gpu-note", scope=MemoryScope.L7) is entry
    # A garbage/empty/secret tag filter never silently widens.
    for bad in (123, [""], ["sk-abcdefghijklmnopqrstuvwx"],
                {"gpu", 123}, object()):
        assert kernel.recall(
            "gpu-note", scope=MemoryScope.L7, tags=bad) is None
    # Legit tag filter still works, shadow spelling included.
    assert kernel.recall(
        "gpu-note", scope=MemoryScope.L7, tags={"ＧＰＵ"}) is entry
    assert kernel.recall(
        "gpu-note", scope=MemoryScope.L7, tags=set()) is entry


def test_scope_filter_tampered_rows_and_ages():
    from src.kernels.memory import MemoryScope
    kernel, entry, now = _kernel()
    entry.expires_at = "tomorrow"
    kernel._entries["junk"] = {"not": "entry"}
    # Tampered expiry row is skipped, never crashes the filter.
    assert kernel.scope_filter(MemoryScope.L0) == []
    entry.expires_at = None
    entry.created_at = "yesterday"
    assert kernel.scope_filter(MemoryScope.L0) == [entry]
    entry.created_at = now
    # Huge/negative/evil ages never crash or widen.
    assert kernel.scope_filter(
        MemoryScope.L0, min_age=timedelta(days=999999999)) == []
    assert kernel.scope_filter(
        MemoryScope.L0, min_age=timedelta(days=-1)) == []
    evil = type("EvilDelta", (timedelta,), {})(days=1)
    assert kernel.scope_filter(MemoryScope.L0, min_age=evil) == []
    assert kernel.scope_filter(
        MemoryScope.L0, max_access_count=-1) == []
    assert kernel.scope_filter("ｌ0") == [entry]


def test_episodic_shadow_outcome_query_and_lessons():
    from src.ai.memory.episodic import EpisodicMemory, EpisodeOutcome
    em = EpisodicMemory()
    ep = em.start_episode("fix GPU driver crash")
    em.finish_episode(
        ep.id, EpisodeOutcome.SUCCESS, lessons=["GPU lesson"])
    assert [e.goal for e in em.find_similar(
        "GPU", outcome="ｓｕｃｃｅｓｓ")] == [ep.goal]
    assert [e.goal for e in em.get_by_outcome("ＳＵＣＣＥＳＳ")] \
        == [ep.goal]
    # Tampered shadow outcome on the stored row still recalls.
    ep.outcome = "ｓｕｃｃｅｓｓ"
    assert [e.goal for e in em.find_similar(
        "GPU", outcome=EpisodeOutcome.SUCCESS)] == [ep.goal]
    assert [e.goal for e in em.get_by_outcome(
        EpisodeOutcome.SUCCESS)] == [ep.goal]
    ep.outcome = EpisodeOutcome.SUCCESS

    class EvilStr(str):
        def lower(self):
            return "gpu driver"

    assert em.find_similar(EvilStr("zzz")) == []
    # Garbage lesson prefix never hides the real lesson, and
    # shadow-duplicate lessons across episodes count once.
    ep.lessons = [""] * 500 + ["GPU lesson", "ｇｐｕ lesson"]
    assert em.get_all_lessons() == [("GPU lesson", ep.importance)]


def test_working_search_shadow_query():
    from src.ai.memory.working_memory import WorkingMemory
    wm = WorkingMemory()
    wm.add("GPU driver note")
    assert [i.content for i in wm.search("ＧＰＵ")] == ["GPU driver note"]
    assert [i.content for i in wm.search("gpu")] == ["GPU driver note"]


def test_meta_accuracy_never_fabricates():
    from src.ai.memory.meta_memory import MetaMemory
    mm = MetaMemory()
    mm._total_recalls = 2
    mm._correct_recalls = 5
    assert mm.recall_accuracy == 1.0
    mm._total_recalls = "x"
    assert mm.recall_accuracy == 0.0
    mm._total_judgments = 1
    mm._accurate_judgments = 9
    assert mm.metacognitive_accuracy == 1.0
    mm2 = MetaMemory()
    mm2.record_recall_attempt("false")
    mm2.record_judgment(1)
    assert mm2._total_recalls == 0
    assert mm2._total_judgments == 0
    mm2.record_recall_attempt(True)
    assert mm2.recall_accuracy == 1.0
