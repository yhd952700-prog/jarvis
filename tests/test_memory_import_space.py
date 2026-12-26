"""记忆回导 Space 归属（memory-system-next）负测。

导出条目带 space_id：成员原样落回、非成员降 global_legacy 并计数、
去重含 Space、空正文真跳过；a2a 导入同门且降级不被标签推导回。
"""
from __future__ import annotations

import pytest

from src.gateway.account_context import AccountContext
from src.kernels.identity._accounts import AccountNode


def _context(principal="owner1", *, root=False):
    node = AccountNode(
        principal=principal,
        parent_id=None if root else "root1",
        depth=0 if root else 1,
        root_id=principal if root else "root1",
    )
    return AccountContext(
        principal=principal, node=node, subtree=(principal,), standalone=False
    )


class _Recorder:
    def record_event(self, **kwargs):
        pass


@pytest.fixture()
def isolated(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_ACCOUNT_MEMORY_DB", str(tmp_path / "mem.sqlite3"))
    monkeypatch.setattr(
        "src.gateway.data_portability.get_identity_manager", lambda: _Recorder()
    )
    # 成员门：owner1 只在 space-a 是成员。
    monkeypatch.setattr(
        "src.gateway.space_guard.entity_space_member_ok",
        lambda principal, space_id, *, is_root=False: (
            is_root or not str(space_id or "").strip()
            or (principal == "owner1" and space_id == "space-a")
        ),
    )
    return tmp_path


def _rows():
    from src.gateway.account_memory import _connect

    with _connect() as connection:
        return [
            (r["text"], r["space_id"], r["legacy_registered_at"])
            for r in connection.execute(
                "SELECT text, space_id, legacy_registered_at "
                "FROM account_memory_entries ORDER BY text, space_id"
            ).fetchall()
        ]


def test_import_preserves_member_space_and_downgrades_foreign(isolated):
    from src.gateway.data_portability import import_memories

    result = import_memories(_context(), [
        {"text": "甲空间偏好", "source": "user",
         "created_at": "2026-12-01T09:00:00", "space_id": "space-a"},
        {"text": "乙空间私事", "source": "user",
         "created_at": "2026-12-01T09:00:00", "space_id": "space-b"},
        {"text": "无归属旧条", "source": "user",
         "created_at": "2026-12-01T09:00:00"},
        {"text": "  ", "source": "user",
         "created_at": "2026-12-01T09:00:00", "space_id": "space-a"},
    ])
    assert result["imported"] == 3
    assert result["skipped"] == 1
    assert result["space_downgraded"] == 1
    rows = {text: (space, legacy) for text, space, legacy in _rows()}
    assert rows["甲空间偏好"][0] == "space-a"
    assert rows["甲空间偏好"][1] is None
    assert rows["乙空间私事"][0] == ""
    assert rows["乙空间私事"][1] is not None
    assert rows["无归属旧条"][0] == ""


def test_import_dedup_includes_space(isolated):
    from src.gateway.data_portability import import_memories

    entry_a = {"text": "同文", "source": "user",
               "created_at": "2026-12-01T09:00:00", "space_id": "space-a"}
    entry_legacy = {"text": "同文", "source": "user",
                    "created_at": "2026-12-01T09:00:00"}
    first = import_memories(_context(), [entry_a, entry_legacy])
    second = import_memories(_context(), [entry_a, entry_legacy])
    assert first["imported"] == 2
    assert second["imported"] == 0
    assert second["skipped"] == 2
    assert sorted(space for _, space, _ in _rows()) == ["", "space-a"]


def test_import_root_keeps_space(isolated):
    from src.gateway.data_portability import import_memories

    result = import_memories(_context("root1", root=True), [
        {"text": "根导入", "source": "user",
         "created_at": "2026-12-01T09:00:00", "space_id": "space-b"},
    ])
    assert result["space_downgraded"] == 0
    assert _rows()[0][1] == "space-b"
