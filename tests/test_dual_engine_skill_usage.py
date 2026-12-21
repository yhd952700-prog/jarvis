"""Dual-engine 102A: skill usage aggregation TS sole authority."""

from __future__ import annotations

import json

import pytest


def _write_audit(tmp_path, monkeypatch, lines):
    from src.gateway import skill_library

    audit = tmp_path / "audit"
    audit.mkdir(exist_ok=True)
    (audit / "audit-2026-12-21.jsonl").write_text(
        "\n".join(lines) + "\n", encoding="utf-8")
    (audit / "other.jsonl").write_text(
        json.dumps({"skill_id": "ignored", "event": "start"}) + "\n",
        encoding="utf-8")
    monkeypatch.setattr(skill_library, "audit_dir", lambda: str(audit))
    return skill_library


def test_usage_stats_aggregates_through_ts_core(tmp_path, monkeypatch):
    skill_library = _write_audit(tmp_path, monkeypatch, [
        json.dumps({"skill_id": "b", "skill_name": "Bee",
                    "event": "start", "ts": "2026-12-21T01:00:00"}),
        json.dumps({"skill_id": "a", "skill_name": "Ay",
                    "event": "start", "ts": "2026-12-21T02:00:00"}),
        json.dumps({"skill_id": "a", "event": "start",
                    "ts": "2026-12-21T03:00:00"}),
        json.dumps({"skill_id": "b", "event": "finish", "status": "ok",
                    "ts": "2026-12-21T01:00:00"}),
        json.dumps({"skill_id": "b", "event": "finish", "status": "boom",
                    "ts": "2026-12-20T01:00:00"}),
        json.dumps({"skill_id": "b", "event": "approval_requested",
                    "ts": "2026-12-22T01:00:00"}),
        json.dumps({"skill_id": "c", "event": "mystery",
                    "ts": "2026-12-21T04:00:00"}),
        "{not json",
        json.dumps({"skill_id": "", "event": "start"}),
        json.dumps({"event": "start"}),
    ])
    out = skill_library.usage_stats()
    assert out["total_runs_started"] == 3
    assert out["total_runs_finished"] == 2
    assert [s["skill_id"] for s in out["skills"]] == ["a", "b", "c"]
    bee = out["skills"][1]
    assert bee["skill_name"] == "Bee"
    assert bee["runs_ok"] == 1
    assert bee["runs_failed"] == 1
    assert bee["approval_requests"] == 1
    assert bee["last_run_at"] == "2026-12-21T01:00:00"
    assert bee["last_status"] == "ok"
    assert out["skills"][2]["runs_started"] == 0
    assert out["skills"][2]["last_run_at"] == ""


def test_usage_stats_empty_and_non_dict_row_error(tmp_path, monkeypatch):
    skill_library = _write_audit(tmp_path, monkeypatch, [])
    assert skill_library.usage_stats()["skills"] == []
    audit = tmp_path / "audit"
    (audit / "audit-2026-12-21.jsonl").write_text(
        json.dumps(["not", "dict"]) + "\n", encoding="utf-8")
    with pytest.raises(AttributeError):
        skill_library.usage_stats()


def test_usage_stats_core_unavailable_fails_closed(tmp_path, monkeypatch):
    skill_library = _write_audit(tmp_path, monkeypatch, [
        json.dumps({"skill_id": "a", "event": "start", "ts": "t"}),
    ])
    import src.dual_engine.skill_usage as contract

    def boom():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(RuntimeError):
        skill_library.usage_stats()
