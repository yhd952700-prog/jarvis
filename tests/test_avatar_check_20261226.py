"""Avatar check 2026-12-26 (docs/AVATAR-CHECK-20261226.md)."""
from __future__ import annotations

import sqlite3

import pytest

from src.common.profile_value import avatar_url_or_empty
from src.workbench.store import WorkbenchStore, _safe_avatar_stem


def test_avatar_url_authority():
    good = "/v1/workbench/bots/bot-1/avatar"
    assert avatar_url_or_empty(good, "bot-1") == good
    assert avatar_url_or_empty(good) == good
    for bad in ("https://evil.example/x.png", "javascript:alert(1)",
                "data:image/png;base64,AAAA", "//evil.example/x",
                "/v1/workbench/bots/other/avatar", "/v1/workbench/bots/bot-1/avatar?x=1",
                " /v1/workbench/bots/bot-1/avatar", [good], b"x", True, 123):
        assert avatar_url_or_empty(bad, "bot-1") == "", bad
    assert avatar_url_or_empty("", "bot-1") == ""
    assert avatar_url_or_empty(None, "bot-1") == ""


@pytest.fixture
def store(tmp_path):
    return WorkbenchStore(str(tmp_path / "workbench.db"))


def test_legacy_bad_avatar_row_reads_clean(store, tmp_path):
    bot = store.create_bot("alice", {"name": "b"})
    conn = sqlite3.connect(str(tmp_path / "workbench.db"))
    conn.execute("UPDATE bots SET avatar_url=?, avatar_id=? WHERE id=?",
                 ("https://evil.example/track.png", "garbage\nid", bot["id"]))
    conn.commit()
    conn.close()
    got = store.get_bot(["alice"], bot["id"])
    assert got["avatar_url"] == ""
    # 垃圾 avatar_id 读空后 get_bot 既有迁移补家族款, 不原样骑行
    assert got["avatar_id"].startswith("jarvis-family-")
    assert got["avatar_id"] != "jarvis-family-99"


def test_migrate_snapshot_avatar_url_judged(store):
    snap = {"bots": [{
        "id": "bot-imported", "name": "imp",
        "avatar_url": "https://evil.example/track.png",
        "avatar_id": "jarvis-family-99",
        "updated_at": "2026-12-26T00:00:00+00:00",
        "created_at": "2026-12-26T00:00:00+00:00"}]}
    store.migrate_snapshot("alice", snap)
    got = store.get_bot(["alice"], "bot-imported")
    assert got["avatar_url"] == ""
    # 垃圾 avatar_id 读空后 get_bot 既有迁移补家族款, 不原样骑行
    assert got["avatar_id"].startswith("jarvis-family-")
    assert got["avatar_id"] != "jarvis-family-99"


def test_avatar_stem_no_collision():
    assert _safe_avatar_stem("bot-abc_1") == "bot-abc_1"
    assert _safe_avatar_stem("a/b") != _safe_avatar_stem("a-b")
    assert _safe_avatar_stem("a b") != _safe_avatar_stem("a-b")
    assert "/" not in _safe_avatar_stem("../../etc/passwd")
    assert _safe_avatar_stem("") == "bot"
