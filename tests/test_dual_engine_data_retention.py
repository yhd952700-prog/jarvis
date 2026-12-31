"""Dual-engine data retention core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import pathlib
import shutil

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _oneshot():
    from src.dual_engine.data_retention import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


def test_settings_via_ts_core(monkeypatch):
    from src.data_retention import retention_settings

    client = _oneshot()
    monkeypatch.setenv("JARVIS_RETENTION_ENABLED", "0")
    monkeypatch.setenv("JARVIS_RETENTION_CONVERSATION_DAYS", "30")
    monkeypatch.delenv("JARVIS_RETENTION_KNOWLEDGE_DAYS", raising=False)
    monkeypatch.delenv("JARVIS_RETENTION_WORKFLOW_DAYS", raising=False)
    monkeypatch.delenv("JARVIS_RETENTION_BRIEF_DAYS", raising=False)
    monkeypatch.setenv("JARVIS_RETENTION_MAX_DELETE", "5")
    cfg = retention_settings(client=client)
    assert cfg == {
        "enabled": False,
        "conversation_days": 30,
        "knowledge_days": 365,
        "workflow_days": 365,
        "brief_days": 365,
        "max_delete": 5,
    }
    monkeypatch.setenv("JARVIS_RETENTION_CONVERSATION_DAYS", "0")
    with pytest.raises(ValueError, match="must be >= 1 day"):
        retention_settings(client=client)


def test_prune_all_and_briefs_via_ts_core(tmp_path):
    from datetime import UTC, datetime

    from src.data_retention import prune_all, prune_briefs

    client = _oneshot()
    root = tmp_path / "morning_briefs"
    root.mkdir()
    (root / "2025-11-30.md").write_text("old", encoding="utf-8")
    (root / "2026-11-30.md").write_text("new", encoding="utf-8")
    (root / "not-a-date.md").write_text("keep", encoding="utf-8")
    (root / "runs.jsonl").write_text(
        '{"date": "2025-11-30"}\n{"date": "2026-11-30"}\nnot json\n',
        encoding="utf-8",
    )
    res = prune_briefs(root, "2025-12-01", client=client)
    assert res == {"skipped": False, "briefs": 1, "runs": 1}
    assert not (root / "2025-11-30.md").exists()
    assert (root / "not-a-date.md").exists()

    result = prune_all(
        tmp_path,
        settings={
            "enabled": True,
            "conversation_days": 365,
            "knowledge_days": 365,
            "workflow_days": 365,
            "brief_days": 365,
            "max_delete": 10000,
        },
        now=datetime(2026, 12, 1, 12, 0, 0, tzinfo=UTC),
        client=client,
    )
    assert result["enabled"] is True
    assert result["brief"] == {"skipped": False, "briefs": 0, "runs": 0}


def test_cross_space_claim_refused():
    from src.dual_engine.data_retention import DataRetentionRefusalError

    client = _oneshot()
    with pytest.raises(DataRetentionRefusalError) as caught:
        client.call(
            "settings", "global_legacy",
            {"env": {}, "retention_space_id": "space-b"})
    assert caught.value.reason == "space_mismatch"


def test_core_unavailable_fails_closed_nothing_deleted(tmp_path):
    from src.data_retention import prune_briefs, retention_settings
    from src.dual_engine.computer import SidecarUnavailableError
    from src.dual_engine.data_retention import DataRetentionClient

    def dead(request):
        raise SidecarUnavailableError("sidecar down")

    client = DataRetentionClient(dead)
    with pytest.raises(SidecarUnavailableError):
        retention_settings(client=client)
    root = tmp_path / "morning_briefs"
    root.mkdir()
    (root / "2020-01-01.md").write_text("old", encoding="utf-8")
    with pytest.raises(SidecarUnavailableError):
        prune_briefs(root, "2025-12-01", client=client)
    assert (root / "2020-01-01.md").exists()


def test_python_judgement_deleted():
    text = (ROOT / "src/data_retention.py").read_text(encoding="utf-8")
    body = text.split('"""', 2)[-1]
    for gone in ("def _env_flag(", "def _env_days(", "def _env_max_delete(",
                 "strptime", "timedelta"):
        assert gone not in body, gone
    assert "data-retention.ts" in text
