"""Dual-engine 250A: artifacts CLI judgement TS sole authority."""
from __future__ import annotations

from types import SimpleNamespace

from src.artifacts import cli as mod
from src.dual_engine.artifacts_cli_judgement import build_request


def test_contract_shape():
    request = build_request("cli", "global_legacy", {"phase": "dispatch"})
    assert request["method"] == "cli"
    assert request["space_id"] == "global_legacy"


def test_fmt_bytes_and_missing_db(capsys, tmp_path):
    assert mod._fmt_bytes(None) == "-"
    assert mod._fmt_bytes(2048) != "-"
    missing = tmp_path / "nope.db"
    assert mod.main(["--db", str(missing), "usage"]) == 0
    assert "索引库不存在" in capsys.readouterr().out
    assert mod.main(["--db", str(missing), "--json", "goal", "g1"]) == 0
    assert '"exists": false' in capsys.readouterr().out


def test_by_key_empty_and_table(capsys, monkeypatch):
    state = SimpleNamespace(
        path="a.txt", size=10, status="present",
        record=SimpleNamespace(version=1, recorded_at="t", task_name="job"),
        as_dict=lambda: {"path": "a.txt"})
    index = SimpleNamespace(
        artifacts_for_goal=lambda key, latest_only: [state],
        artifacts_for_execution=lambda key, latest_only: [])
    monkeypatch.setattr(mod, "states_for_records", lambda idx, records: list(records))
    monkeypatch.setattr(mod, "render_text_table", lambda head, rows: "TABLE")
    args = SimpleNamespace(goal_id="g1", execution_id="e1",
                           all_versions=False, as_json=False)
    assert mod._cmd_goal(index, args) == 0
    assert "目标 g1：1 个产物" in capsys.readouterr().out
    assert mod._cmd_execution(index, args) == 0
    assert "没有产物记录" in capsys.readouterr().out
