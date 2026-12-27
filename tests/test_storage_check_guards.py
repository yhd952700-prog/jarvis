"""Storage residual guards (storage-check 2026-12-27).

Cache/ttl/backup batches judged TTL and cache shapes; residual storage
surfaces still let one bad JSON row empty the whole store, let a
non-serializable put poison every later save, dropped entry tags,
crashed on container keys, let user dicts spoof the in-memory TTL
wrapper, echoed garbage backend types, ignored repository filters,
and (ORM) filtered active rows with ``not column``.
"""
import json
import math

import pytest

SECRET = {"token": "secret"}


def test_entry_and_stats_garbage_never_rides():
    from src.storage.backends import StorageEntry, StorageStats

    with pytest.raises(ValueError):
        StorageEntry.from_dict([1])
    entry = StorageEntry.from_dict(
        {"key": SECRET, "value": 1, "created_at": "x",
         "updated_at": math.nan, "tags": "ab", "ttl": "soon"})
    assert entry.key == ""
    assert entry.tags == {}
    assert isinstance(entry.created_at, float) and entry.created_at > 0
    assert entry.is_expired() is True  # garbage ttl never immortal
    stats = StorageStats(current_size=-5, max_size=10,
                         hit_count=5, miss_count=-1)
    assert stats.utilization == 0.0
    assert 0.0 <= stats.hit_rate <= 1.0
    nan_stats = StorageStats(current_size=math.nan, max_size=10)
    assert nan_stats.utilization == 0.0


def test_json_one_bad_row_and_poison_put(tmp_path):
    from src.storage.backends import JSONFileBackend, StorageEntry

    path = tmp_path / "s.json"
    path.write_text(json.dumps({"entries": {
        "good": {"key": "good", "value": 1, "tags": {"a": "b"}},
        "bad": 42,
        "ride": {"key": SECRET, "value": 2, "tags": "ab"},
    }}), encoding="utf-8")
    backend = JSONFileBackend(str(path))
    assert backend.get("good").value == 1  # bad row does not nuke store
    assert backend.get("bad") is None
    ride = backend.get("ride")
    assert ride is None or ride.key == "ride"
    assert ride is None or ride.tags == {}

    entry = StorageEntry(key="k", value=1, created_at=0, updated_at=0,
                         tags={"a": "b"})
    backend.put("k", entry)
    assert backend.get("k").tags == {"a": "b"}  # tags preserved
    with pytest.raises(ValueError):
        backend.put("bad", object())  # rejected before insert
    backend.put("after", 2)  # later saves not poisoned
    assert backend.get("after").value == 2
    assert backend.get("bad") is None


def test_container_keys_and_wrapper_spoof(tmp_path):
    from src.storage.backends import JSONFileBackend, StorageInMemoryBackend

    for backend in (JSONFileBackend(str(tmp_path / "s.json")),
                    StorageInMemoryBackend()):
        assert backend.get(["x"]) is None
        assert backend.contains(SECRET) is False
        assert backend.delete(["x"]) is False
        with pytest.raises(ValueError) as exc:
            backend.put(SECRET, 1)
        assert "secret" not in str(exc.value)

    memory = StorageInMemoryBackend()
    spoof = {"__ttl_wrapper__": True, "value": "inner",
             "expiry": 9999999999}
    memory.put("spoof", spoof)
    assert memory.get("spoof") == spoof  # user dict is data, not wrapper
    user = {"expiry": 0, "data": 1}
    memory.put("exp", user)
    assert memory.get("exp") == user
    memory.put("timed", "v", ttl=60)
    assert memory.get("timed") == "v"


def test_create_backend_and_repository_filters():
    from src.storage.backends import (
        Repository, StorageEntry, StorageInMemoryBackend, create_backend)

    with pytest.raises(ValueError) as exc:
        create_backend(SECRET)
    assert "secret" not in str(exc.value)
    with pytest.raises(ValueError):
        create_backend("sqlalchemy")  # advertised but unbuilt: honest

    memory = StorageInMemoryBackend()
    repo = Repository(memory)
    repo.put("a", StorageEntry(key="a", value=1, created_at=0,
                               updated_at=0, tags={"kind": "x"}))
    repo.put("b", StorageEntry(key="b", value=2, created_at=0,
                               updated_at=0, tags={"kind": "y"}))
    assert [e.key for e in repo.list()] == ["a", "b"]
    assert [e.key for e in repo.list({"key": "zzz"})] == []
    assert [e.key for e in repo.list({"tags": {"kind": "y"}})] == ["b"]
    assert repo.count({"key": "a"}) == 1
    with pytest.raises(ValueError):
        repo.list({"nope": 1})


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
