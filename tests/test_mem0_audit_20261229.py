"""Mem0 audit guard: memory write operation judgement."""
from src.common.memory_update_value import (
    judged_memory_operation,
    memory_write_may_apply,
)

SCOPE = ("space-a", "owner-1")


def test_exact_operations_only():
    for op in ("ADD", "UPDATE", "DELETE", "NOOP"):
        assert judged_memory_operation(op) == op
    for bad in ("add", "Add", "ＡＤＤ", " ADD", "ADD ", "", None, 1, True):
        assert judged_memory_operation(bad) is None


def test_add_scope_bound_and_dedup_noop():
    assert memory_write_may_apply("ADD", scope=SCOPE,
                                  content_hash="abc123",
                                  existing_hashes=["def456"])
    # duplicate content hash must not re-add (Mem0 md5 dedup lesson)
    assert not memory_write_may_apply("ADD", scope=SCOPE,
                                      content_hash="abc123",
                                      existing_hashes=["abc123"])
    # garbage scope / hash never applies
    assert not memory_write_may_apply("ADD", scope=("", "owner-1"),
                                      content_hash="abc123",
                                      existing_hashes=[])
    assert not memory_write_may_apply("ADD", scope=SCOPE,
                                      content_hash=None,
                                      existing_hashes=[])


def test_update_delete_target_same_scope_only():
    assert memory_write_may_apply("UPDATE", scope=SCOPE,
                                  target_scope=SCOPE, target_id="m1")
    # cross-space target refused: scope is not advisory metadata
    assert not memory_write_may_apply(
        "UPDATE", scope=SCOPE,
        target_scope=("space-b", "owner-1"), target_id="m1")
    assert not memory_write_may_apply("UPDATE", scope=SCOPE,
                                      target_scope=SCOPE, target_id=None)
    # DELETE is destructive: exact True confirmation only
    assert memory_write_may_apply("DELETE", scope=SCOPE,
                                  target_scope=SCOPE, target_id="m1",
                                  confirmed=True)
    for bad in (None, False, "true", 1):
        assert not memory_write_may_apply("DELETE", scope=SCOPE,
                                          target_scope=SCOPE,
                                          target_id="m1", confirmed=bad)


def test_noop_and_garbage_never_apply():
    assert not memory_write_may_apply("NOOP", scope=SCOPE)
    assert not memory_write_may_apply("add", scope=SCOPE,
                                      content_hash="abc123",
                                      existing_hashes=[])
    assert not memory_write_may_apply(None, scope=SCOPE)
