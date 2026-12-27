"""Retention-check-d: disabled/verdict/settings/briefs residual faces."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone

import pytest

from src.data_retention import prune_all, prune_briefs, retention_settings

NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)
SETTINGS = {"enabled": True, "conversation_days": 365,
            "knowledge_days": 365, "workflow_days": 365,
            "brief_days": 365, "max_delete": 10}
# 2026-01-01 minus 365 days = 2025-01-01
PLAN = {"enabled": True, "max_delete": 10,
        "conversation_epoch_cutoff": NOW.timestamp() - 365 * 86400,
        "workflow_epoch_cutoff": NOW.timestamp() - 365 * 86400,
        "knowledge_text_cutoff": "2025-01-01 00:00:00",
        "brief_date_cutoff": "2025-01-01"}


class Fake:
    def __init__(self, plan=None, briefs=None, settings=None):
        self.plan, self.briefs, self.settings = plan, briefs, settings
        self.calls = []

    def call(self, method, space, params):
        self.calls.append((method, params))
        return dict(getattr(self, method))


def _conv_db(root):
    db = root / "conversation_store.db"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE conversation_turns"
                 "(seq INTEGER, principal_id TEXT, created_at REAL)")
    conn.execute("INSERT INTO conversation_turns VALUES(1,'a',1000)")
    conn.commit(); conn.close()
    return db


def _rows(db):
    conn = sqlite3.connect(db)
    try:
        return conn.execute("SELECT seq FROM conversation_turns").fetchall()
    finally:
        conn.close()


def test_disabled_settings_delete_nothing_and_skip_core(tmp_path):
    db = _conv_db(tmp_path)
    fake = Fake(plan=dict(PLAN, enabled=False))
    res = prune_all(tmp_path, settings=dict(SETTINGS, enabled=False),
                    now=NOW, client=fake)
    assert res["enabled"] is False
    assert res["conversation"]["turns"] == 0
    assert _rows(db) == [(1,)]
    assert fake.calls == []


def test_tampered_plan_verdict_deletes_nothing(tmp_path):
    db = _conv_db(tmp_path)
    for plan in (dict(PLAN, conversation_epoch_cutoff=9999999999),
                 dict(PLAN, brief_date_cutoff="2999-01-01"),
                 dict(PLAN, max_delete=1000000),
                 dict(PLAN, enabled=False),
                 dict(PLAN, api_key="SECRET")):
        with pytest.raises(ValueError):
            prune_all(tmp_path, settings=dict(SETTINGS), now=NOW,
                      client=Fake(plan=plan))
    assert _rows(db) == [(1,)]


def test_settings_shape_secret_and_false_string(tmp_path):
    db = _conv_db(tmp_path)
    for settings in (dict(SETTINGS, enabled="false"),
                     dict(SETTINGS, api_key="SECRET"),
                     dict(SETTINGS, conversation_days="365"),
                     dict(SETTINGS, conversation_days=365.9),
                     dict(SETTINGS, max_delete=True)):
        with pytest.raises(ValueError):
            prune_all(tmp_path, settings=settings, now=NOW,
                      client=Fake(plan=dict(PLAN)))
    assert _rows(db) == [(1,)]


def test_legit_plan_still_prunes(tmp_path):
    db = _conv_db(tmp_path)
    res = prune_all(tmp_path, settings=dict(SETTINGS), now=NOW,
                    client=Fake(plan=dict(PLAN)))
    assert res["conversation"]["turns"] == 1
    assert _rows(db) == []


def test_briefs_verdict_must_match_expiry_facts(tmp_path):
    (tmp_path / "2999-01-01.md").write_text("future")
    (tmp_path / "runs.jsonl").write_text('{"date":"2999-01-01"}\n')
    fake = Fake(briefs={"expired_file_indexes": [0],
                        "expired_run_indexes": [0]})
    with pytest.raises(ValueError):
        prune_briefs(tmp_path, "2025-01-01", 10, client=fake)
    assert (tmp_path / "2999-01-01.md").exists()
    assert "2999" in (tmp_path / "runs.jsonl").read_text()


def test_briefs_duplicate_keys_and_bad_utf8_kept(tmp_path):
    (tmp_path / "runs.jsonl").write_bytes(
        b'{"date":"2999-01-01","date":"2020-01-01"}\n\xff\xfe\n')
    fake = Fake(briefs={"expired_file_indexes": [],
                        "expired_run_indexes": []})
    res = prune_briefs(tmp_path, "2025-01-01", 10, client=fake)
    assert res == {"skipped": False, "briefs": 0, "runs": 0}
    assert fake.calls[0][1]["run_dates"] == [None, None]


def test_briefs_runs_symlink_not_replaced(tmp_path):
    target = tmp_path / "victim.jsonl"
    target.write_text('{"date":"2999-01-01"}\n{"date":"2020-01-01"}\n')
    briefs = tmp_path / "briefs"; briefs.mkdir()
    (briefs / "runs.jsonl").symlink_to(target)
    fake = Fake(briefs={"expired_file_indexes": [],
                        "expired_run_indexes": [1]})
    res = prune_briefs(briefs, "2025-01-01", 10, client=fake)
    assert res["runs"] == 0
    assert (briefs / "runs.jsonl").is_symlink()
    assert target.read_text().count("date") == 2


def test_settings_verdict_canonical_strings_only():
    good = {"enabled": True, "conversation_days": "365",
            "knowledge_days": "365", "workflow_days": "365",
            "brief_days": "365", "max_delete": "10"}
    assert retention_settings(client=Fake(settings=good))["max_delete"] == 10
    for bad in ("1_0", "+10", " 10 ", "١٠", 10, "010"):
        with pytest.raises(ValueError):
            retention_settings(
                client=Fake(settings=dict(good, max_delete=bad)))
    with pytest.raises(ValueError):
        retention_settings(client=Fake(settings=dict(good, api_key="S")))


def test_refusal_message_neutral_and_evil_shapes(tmp_path):
    from src.dual_engine.data_retention import DataRetentionRefusalError

    class Refusing:
        def call(self, method, space, params):
            raise DataRetentionRefusalError(
                "invalid_settings", "bad SECRET value")

    with pytest.raises(ValueError) as caught:
        retention_settings(client=Refusing())
    assert "SECRET" not in str(caught.value)

    class EvilDT(datetime):
        def timestamp(self):
            raise RuntimeError("SECRET hook")

    with pytest.raises(ValueError):
        prune_all(tmp_path, settings=dict(SETTINGS),
                  now=EvilDT(2026, 1, 1, tzinfo=timezone.utc),
                  client=Fake(plan=dict(PLAN)))
