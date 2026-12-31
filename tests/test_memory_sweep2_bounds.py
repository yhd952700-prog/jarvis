"""记忆面扫查第二批（memory-sweep2）负测。

tags/q/scope/import/a2a/tool 上限；a2a parse 保留 space_id 使
Space 成员门在该路径真触发。
"""
from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from src.gateway.account_context import AccountContext
from src.kernels.identity._accounts import AccountNode


def _context(principal="owner1"):
    node = AccountNode(principal=principal, parent_id="root1",
                       depth=1, root_id="root1")
    return AccountContext(principal=principal, node=node,
                          subtree=(principal,), standalone=False)


class _Recorder:
    def record_event(self, **kwargs):
        pass


@pytest.fixture()
def isolated(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_ACCOUNT_MEMORY_DB",
                       str(tmp_path / "mem.sqlite3"))
    monkeypatch.setattr(
        "src.gateway.data_portability.get_identity_manager",
        lambda: _Recorder())
    monkeypatch.setattr(
        "src.gateway.space_guard.entity_space_member_ok",
        lambda principal, space_id, *, is_root=False: (
            is_root or not str(space_id or "").strip()
            or (principal == "owner1" and space_id == "space-a")))
    monkeypatch.setattr(
        "src.gateway.space_guard.principal_is_root",
        lambda principal: False)
    return tmp_path


def test_write_patch_tags_bounded():
    from src.gateway.account_memory import (
        MemoryPatchRequest, MemoryWriteRequest)

    ok = MemoryWriteRequest(text="偏好", tags=[" 茶 ", "咖啡"])
    assert ok.tags == ["茶", "咖啡"]
    with pytest.raises(ValidationError):
        MemoryWriteRequest(text="x", tags=["t"] * 51)
    with pytest.raises(ValidationError):
        MemoryWriteRequest(text="x", tags=["t" * 257])
    with pytest.raises(ValidationError):
        MemoryWriteRequest(text="x", tags=["  "])
    with pytest.raises(ValidationError):
        MemoryPatchRequest(tags=["bad\x00tag"])
    assert MemoryPatchRequest(tags=None).tags is None


def test_import_bounds_and_tag_caps(isolated):
    from src.gateway.account_memory import _connect
    from src.gateway.data_portability import import_memories

    result = import_memories(_context(), [
        {"text": "正常",
         "tags": [(f"t{i}" + "t" * 300) for i in range(60)],
         "created_at": "2026-12-01T09:00:00" + "x" * 100},
        {"text": "x" * 100001},
    ])
    assert result["imported"] == 1
    assert result["skipped"] == 1
    with _connect() as connection:
        row = connection.execute(
            "SELECT tags, created_at FROM account_memory_entries"
        ).fetchone()
    tags = json.loads(row["tags"])
    assert len(tags) == 50 and all(len(t) == 256 for t in tags)
    # 垃圾 created_at 不截断落盘：严格判定后回落导入时刻（合法 ISO）。
    assert len(row["created_at"]) <= 64 and "x" not in row["created_at"]


def test_import_too_many_rejected(isolated):
    from src.gateway.data_portability import import_memories

    with pytest.raises(Exception) as exc:
        import_memories(_context(), [{"text": "x"}] * 10001)
    assert "10000" in str(getattr(exc.value, "detail", exc.value))


def test_a2a_parse_preserves_space_and_caps():
    from src.gateway.a2a import parse_memory_import

    payload = json.dumps({"entries": [
        {"text": "甲", "space_id": "space-a", "source": "s" * 100,
         "tags": ["t" * 300] * 60},
        {"text": "y" * 100001, "space_id": "space-a"},
    ]}).encode()
    entries, fmt, errors = parse_memory_import(payload, "m.json")
    assert fmt == "json"
    assert len(entries) == 1
    assert entries[0]["space_id"] == "space-a"
    assert len(entries[0]["source"]) == 64
    assert len(entries[0]["tags"]) == 50
    assert errors


def test_a2a_import_space_gate_now_triggers(isolated, monkeypatch):
    from src.gateway.a2a import import_memories
    from src.gateway.account_memory import _connect

    monkeypatch.setattr(
        "src.gateway.account_memory.get_identity_manager",
        lambda: _Recorder())
    payload = json.dumps({"entries": [
        {"text": "甲空间条", "space_id": "space-a"},
        {"text": "乙空间条", "space_id": "space-b"},
    ]}).encode()
    result = import_memories(payload, "m.json", "owner1",
                             existing_texts=[])
    assert result["imported"] == 2
    assert result["space_downgraded"] == 1
    with _connect() as connection:
        rows = {r["text"]: r["space_id"] for r in connection.execute(
            "SELECT text, space_id FROM account_memory_entries")}
    assert rows == {"甲空间条": "space-a", "乙空间条": ""}
