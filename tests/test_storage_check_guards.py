"""Storage residual guards (storage-check 2026-12-27).

Cache/ttl/backup batches judged TTL and cache shapes; residual storage
surfaces still let one bad JSON row empty the whole store, let a
non-serializable put poison every later save, dropped entry tags,
crashed on container keys, let user dicts spoof the in-memory TTL
wrapper, echoed garbage backend types, ignored repository filters,
and (ORM) filtered active rows with ``not column``.
"""
import pytest

SECRET = {"token": "secret"}


def test_orm_active_limit_and_update_shapes():
    pytest.importorskip("sqlalchemy")
    from src.integrations.storage import OrmRepository

    # limit/offset judgement: bool/float/string never truncate-accept
    assert OrmRepository._clamp_limit(True) == 100
    assert OrmRepository._clamp_limit(2.9) == 100
    assert OrmRepository._clamp_limit("10") == 100
    assert OrmRepository._clamp_limit(-5) == 1
    assert OrmRepository._clamp_offset(1.5) == 0


def test_orm_manager_garbage_identity():
    pytest.importorskip("sqlalchemy")
    from src.integrations.storage import StorageManager

    manager = StorageManager.__new__(StorageManager)
    manager._session = None
    manager._repos = {}
    # Garbage identity reads empty, never crashes into SQL func.lower.
    assert manager.get_model(SECRET, "m") is None
    assert manager.get_model("p", ["m"]) is None
    assert manager.get_plugin_with_versions(SECRET) is None
    assert manager.get_user_goals(["u"]) == []
    assert manager.get_memories_by_user(SECRET) == []
    assert manager.list_recent_spans(limit="x") == []
