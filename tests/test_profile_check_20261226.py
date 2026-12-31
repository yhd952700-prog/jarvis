"""Profile check 2026-12-26 (docs/PROFILE-CHECK-20261226.md).

Registry profile fields beside the text profile (shape/model_id/
group_id/department/fallback/provider/company/space/system_prompt/
pinned/hidden/order_index) were str()/bool()/int()-ified in the
store: list shape stored as repr, unknown shape accepted, newline
model_id, unbounded system_prompt, pinned="false" read pinned,
order_index garbage crashed create and sync.
"""
from __future__ import annotations

import pytest

from src.common.profile_value import (
    AVATAR_SHAPES, REGISTRY_CAPS, registry_or_empty, registry_or_none,
    system_prompt_or_none)
from src.workbench.store import RegistryFieldError, WorkbenchStore


def test_registry_authority():
    assert "blob" in AVATAR_SHAPES and len(AVATAR_SHAPES) == 13
    assert REGISTRY_CAPS["shape"] == 32
    assert REGISTRY_CAPS["model_id"] == 128
    assert REGISTRY_CAPS["department"] == 100
    assert registry_or_none("shape", " blob ") == "blob"
    assert registry_or_none("shape", "") == ""
    assert registry_or_none("shape", "not-a-shape") is None
    assert registry_or_none("model_id", ["m"]) is None
    assert registry_or_none("model_id", "m\nx") is None
    assert registry_or_none("department", " 财务 ") == "财务"
    assert registry_or_none("provider_id", True) is None
    assert registry_or_empty("group_id", ["g"]) == ""
    assert system_prompt_or_none(" line1\nline2 ") == "line1\nline2"
    assert system_prompt_or_none("x" * 8001) is None
    assert system_prompt_or_none(["x"]) is None
    assert system_prompt_or_none("a\x00b") is None


@pytest.fixture
def store(tmp_path):
    return WorkbenchStore(str(tmp_path / "workbench.db"))


def test_store_create_rejects_bad_registry(store):
    for fields in (
            {"name": "b", "shape": ["blob"]},
            {"name": "b", "shape": "not-a-shape"},
            {"name": "b", "model_id": "m\nx"},
            {"name": "b", "department": ["财务"]},
            {"name": "b", "system_prompt": "x" * 8001},
            {"name": "b", "pinned": "false"},
            {"name": "b", "order_index": "garbage"},
            {"name": "b", "order_index": True}):
        with pytest.raises(RegistryFieldError):
            store.create_bot("alice", fields)
    assert store.list_bots(["alice"]) == []
    bot = store.create_bot("alice", {
        "name": "b", "shape": "blob", "model_id": " m1 ",
        "department": " 财务 ", "pinned": True, "order_index": 3,
        "system_prompt": "你是助手\n管账"})
    assert bot["shape"] == "blob" and bot["model_id"] == "m1"
    assert bot["department"] == "财务" and bot["pinned"] is True
    assert bot["order_index"] == 3


def test_store_update_registry(store):
    bot = store.create_bot("alice", {"name": "b", "shape": "blob"})
    updated = store.update_bot(["alice"], bot["id"], {
        "shape": "heart", "model_id": " m2 ", "hidden": True})
    assert updated["shape"] == "heart" and updated["model_id"] == "m2"
    assert updated["hidden"] is True
    for patch in ({"shape": "nope"}, {"model_id": ["m"]},
                  {"pinned": "false"}, {"order_index": "x"},
                  {"system_prompt": "x" * 8001},
                  {"department": ["财务"]}):
        with pytest.raises(RegistryFieldError):
            store.update_bot(["alice"], bot["id"], patch)
    assert store.get_bot(["alice"], bot["id"])["shape"] == "heart"


def test_sync_and_migrate_sanitize_registry(store):
    bot = store.upsert_bot_for_sync("alice", {
        "id": "bot-1", "name": "b", "shape": "evil\nshape",
        "model_id": ["m"], "department": " 财务 ",
        "system_prompt": "x" * 9000, "pinned": "false",
        "hidden": 1, "order_index": "garbage"})
    assert bot["shape"] == "" and bot["model_id"] == ""
    assert bot["department"] == "财务" and bot["system_prompt"] == ""
    assert bot["pinned"] is False and bot["hidden"] is True
    assert bot["order_index"] == 0
    counts = store.migrate_snapshot("alice", {"bots": [{
        "id": "bot-2", "name": "c", "shape": "star",
        "model_id": "m\nx", "pinned": "false", "order_index": "x",
        "updated_at": "2999-01-01T00:00:00+00:00"}]})
    assert counts["bots"] == 1
    migrated = store.get_bot(["alice"], "bot-2")
    assert migrated["shape"] == "star" and migrated["model_id"] == ""
    assert migrated["pinned"] is False and migrated["order_index"] == 0
