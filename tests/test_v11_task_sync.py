"""Tests for the general-task-sync skill (v1.1, roadmap 262).

General skill: merge task lists from several providers into one
canonical list keyed by normalized title; differing status or due
across sources becomes a conflict with a latest-updated_at
suggestion; nothing is written back to any provider.

Two honest layers on this Linux dev VM (same as tests/test_trade_skills.py):
1. Package layer: skill_packages.inspect_path (parse + registry).
2. Script layer: the entrypoint script executed with the exact runner
   command build_command() produces, stdin/stdout contract identical
   to the Windows side. run_package itself is NOT called here because
   it cannot launch on Linux.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = REPO_ROOT / "skills"

PACKAGE = "general-task-sync"
ENTRYPOINT = "sync"
SCRIPT = "scripts/sync.py"

# ---------------------------------------------------------------------- #
# Fixture: two sources, one shared title, one single-source task
# ---------------------------------------------------------------------- #

SYNC_FIXTURE = {
    "sources": [
        {"provider": "Todoist", "tasks": [
            {"id": "t1", "title": "Buy  milk", "status": "todo",
             "updated_at": "2026-12-08T10:00:00Z", "due": "2026-12-10"},
            {"id": "t2", "title": "Read report", "status": "todo",
             "updated_at": "2026-12-08T09:00:00Z"},
        ]},
        {"provider": "Google Tasks", "tasks": [
            {"id": "g7", "title": "buy milk", "status": "done",
             "updated_at": "2026-12-09T09:00:00Z", "due": "2026-12-10"},
        ]},
    ],
}


# ---------------------------------------------------------------------- #
# Helpers (same shape as tests/test_trade_skills.py)
# ---------------------------------------------------------------------- #

def _inspect(package_name):
    from src.gateway.skill_packages import inspect_path

    return inspect_path(str(SKILLS_DIR / package_name))


def _run_script(package_name, entrypoint_id, params, tmp_path):
    """Run an entrypoint script with the real runner command.

    Returns (returncode, stdout_text, stderr_text).
    """
    from src.gateway.skill_runtime import build_command

    run_dir = tmp_path / f"run-{package_name}"
    run_dir.mkdir(parents=True, exist_ok=True)
    input_path = run_dir / "input.json"
    input_path.write_text(json.dumps(params, ensure_ascii=False),
                          encoding="utf-8")
    script_path = SKILLS_DIR / package_name / SCRIPT
    argv = build_command("python", str(script_path), str(run_dir),
                         str(input_path))
    env = dict(os.environ)
    env["JARVIS_ALLOW_NETWORK"] = "0"
    proc = subprocess.run(argv, capture_output=True, text=True,
                          timeout=60, cwd=str(run_dir))
    return proc.returncode, proc.stdout, proc.stderr


def _run_ok(package_name, entrypoint_id, params, tmp_path):
    """Run a script and return its parsed JSON result (asserting ok)."""
    from src.gateway.skill_runtime import _parse_result

    rc, stdout, stderr = _run_script(package_name, entrypoint_id, params,
                                     tmp_path)
    assert rc == 0, f"{package_name} exit {rc}: {stderr[-500:]}"
    summary, payload, kind = _parse_result(stdout, rc)
    assert kind == "json", f"{package_name} stdout is not JSON: {stdout[:200]}"
    assert isinstance(payload, dict)
    return payload


# ---------------------------------------------------------------------- #
# 1. Package layer: inspect (parse) — zero unsupported fields
# ---------------------------------------------------------------------- #

def test_package_inspects_clean():
    summary = _inspect(PACKAGE)
    assert summary["name"] == PACKAGE
    assert summary["version"] == "1.0.0"
    assert summary["author"] == "Jarvis"
    assert summary["category"] == "general"
    assert summary["source_tier_declared"] == "own"
    assert summary["has_scripts"] is True
    entrypoints = summary["entrypoints"]
    assert [e["id"] for e in entrypoints] == [ENTRYPOINT]
    assert entrypoints[0]["interpreter"] == "python"
    unsupported = [r for r in summary["import_report"]
                   if r.get("status") == "unsupported"]
    assert unsupported == [], f"unsupported frontmatter: {unsupported}"
    assert summary["dependencies_satisfied"] is True


# ---------------------------------------------------------------------- #
# 2. Fixture: same title merges, status conflict, single-source kept
# ---------------------------------------------------------------------- #

def test_sync_fixture(tmp_path):
    result = _run_ok(PACKAGE, ENTRYPOINT, SYNC_FIXTURE, tmp_path)
    assert result["skill"] == PACKAGE
    assert result["version"] == "1.0.0"

    tasks = {t["normalized_title"]: t for t in result["tasks"]}
    assert sorted(tasks) == ["buy milk", "read report"]

    milk = tasks["buy milk"]
    # "Buy  milk" (Todoist) and "buy milk" (Google Tasks) normalize
    # to the same key and merge into one canonical task.
    assert milk["title"] == "Buy  milk".strip()
    assert milk["providers"] == {"Todoist": "t1", "Google Tasks": "g7"}
    assert milk["has_conflict"] is True
    # Suggestion follows the latest updated_at side (Google Tasks).
    assert milk["status"] == "done"
    assert milk["due"] == "2026-12-10"
    assert milk["updated_at"] == "2026-12-09T09:00:00Z"

    assert len(result["conflicts"]) == 1
    conflict = result["conflicts"][0]
    assert conflict["normalized_title"] == "buy milk"
    assert conflict["fields"] == ["status"]
    assert conflict["values"]["Todoist"]["status"] == "todo"
    assert conflict["values"]["Google Tasks"]["status"] == "done"
    assert conflict["suggestion"]["provider"] == "Google Tasks"
    assert conflict["suggestion"]["status"] == "done"
    assert "建议" in conflict["suggestion"]["note"]

    # Single-source task is kept as-is, no conflict.
    report = tasks["read report"]
    assert report["providers"] == {"Todoist": "t2"}
    assert report["has_conflict"] is False
    assert report["status"] == "todo"
    assert report["due"] is None

    summary = result["summary"]
    assert summary["per_source"] == {"Todoist": 2, "Google Tasks": 1}
    assert summary["total_input"] == 3
    assert summary["merged"] == 2
    assert summary["conflicts"] == 1
    assert summary["single_source"] == 1


def test_sync_due_conflict(tmp_path):
    params = {
        "sources": [
            {"provider": "A", "tasks": [
                {"id": "a1", "title": "File taxes", "status": "todo",
                 "updated_at": "2026-12-01T00:00:00Z", "due": "2026-12-15"},
            ]},
            {"provider": "B", "tasks": [
                {"id": "b1", "title": "file  taxes", "status": "todo",
                 "updated_at": "2026-12-05T00:00:00Z", "due": "2026-12-20"},
            ]},
        ],
    }
    result = _run_ok(PACKAGE, ENTRYPOINT, params, tmp_path)
    assert len(result["tasks"]) == 1
    task = result["tasks"][0]
    assert task["has_conflict"] is True
    # Status agrees; only due differs.
    assert result["conflicts"][0]["fields"] == ["due"]
    # Suggestion takes the latest updated_at side's due.
    assert task["due"] == "2026-12-20"
    assert result["conflicts"][0]["suggestion"]["provider"] == "B"


def test_sync_agreeing_sources_no_conflict(tmp_path):
    params = {
        "sources": [
            {"provider": "A", "tasks": [
                {"id": "a1", "title": "Water plants", "status": "done",
                 "updated_at": "2026-12-02T00:00:00Z", "due": "2026-12-03"},
            ]},
            {"provider": "B", "tasks": [
                {"id": "b1", "title": "water plants", "status": "done",
                 "updated_at": "2026-12-03T00:00:00Z", "due": "2026-12-03"},
            ]},
        ],
    }
    result = _run_ok(PACKAGE, ENTRYPOINT, params, tmp_path)
    assert len(result["tasks"]) == 1
    assert result["conflicts"] == []
    assert result["tasks"][0]["has_conflict"] is False
    assert result["summary"]["merged"] == 1
    assert result["summary"]["single_source"] == 0


# ---------------------------------------------------------------------- #
# 3. Boundary: empty sources list is not an error
# ---------------------------------------------------------------------- #

def test_sync_empty_sources(tmp_path):
    result = _run_ok(PACKAGE, ENTRYPOINT, {"sources": []}, tmp_path)
    assert result["tasks"] == []
    assert result["conflicts"] == []
    assert result["summary"] == {
        "per_source": {},
        "total_input": 0,
        "merged": 0,
        "conflicts": 0,
        "single_source": 0,
    }


# ---------------------------------------------------------------------- #
# 4. Invalid input: exit 1 + failed
# ---------------------------------------------------------------------- #

def test_sync_invalid_inputs(tmp_path):
    rc, stdout, _ = _run_script(
        PACKAGE, ENTRYPOINT, {"sources": "not-a-list"}, tmp_path)
    assert rc == 1
    assert json.loads(stdout)["status"] == "failed"
    rc, stdout, _ = _run_script(
        PACKAGE, ENTRYPOINT,
        {"sources": [{"provider": "A", "tasks": [
            {"id": "a1", "status": "todo"}]}]},  # title missing
        tmp_path)
    assert rc == 1
    assert json.loads(stdout)["status"] == "failed"
    rc, stdout, _ = _run_script(
        PACKAGE, ENTRYPOINT,
        {"sources": [{"tasks": [{"id": "a1", "title": "X",
                                 "status": "todo"}]}]},  # provider missing
        tmp_path)
    assert rc == 1
    assert json.loads(stdout)["status"] == "failed"


# ---------------------------------------------------------------------- #
# 5. SKILL.md body carries the playbook (steps / acceptance), not a stub
# ---------------------------------------------------------------------- #

def test_skill_md_body_is_a_playbook():
    text = (SKILLS_DIR / PACKAGE / "SKILL.md").read_text(encoding="utf-8")
    assert ENTRYPOINT in text
    assert "验收口径" in text
    assert "步骤" in text
    assert "真机所需" in text
    assert "sync" in text
