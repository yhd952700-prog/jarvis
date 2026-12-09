"""Tests for the general-secretary skill (Jarvis v1.1, roadmap 221).

General-purpose secretary: given one day's events/tasks/reminders,
produce a sorted agenda, overlap conflicts, overdue tasks and a
top-3 focus list. Pure computation on given data: no network, no
calendar access, nothing invented.

Two layers, same pattern as tests/test_trade_skills.py:
1. Package layer: skill_packages.inspect_path (parse + registry).
2. Script layer: the entrypoint script executed with the exact runner
   command build_command() produces, stdin/stdout contract identical
   to the Windows side.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = REPO_ROOT / "skills"

PACKAGE = "general-secretary"
ENTRYPOINT = "brief"
SCRIPT = "scripts/brief.py"

# ---------------------------------------------------------------------- #
# Fixture (deterministic, hand-computed expectations)
# ---------------------------------------------------------------------- #

BRIEF_FIXTURE = {
    "date": "2026-12-09",
    "events": [
        {"title": "午餐", "start": "12:00", "end": "13:00"},
        {"title": "晨会", "start": "09:00", "end": "09:30",
         "attendees": ["小王"]},
        {"title": "项目评审", "start": "09:15", "end": "10:00"},
        {"title": "电话", "start": "15:00", "end": "15:30"},
        {"title": "收尾", "start": "15:30", "end": "16:00"},
    ],
    "tasks": [
        {"title": "交周报", "priority": "high", "due": "2026-12-08",
         "status": "todo"},
        {"title": "订机票", "priority": "medium", "due": "2026-12-09",
         "status": "todo"},
        {"title": "读完报告", "priority": "low", "due": "2026-12-09",
         "status": "todo"},
        {"title": "买礼物", "priority": "high", "due": "2026-12-10",
         "status": "todo"},
        {"title": "已做完的事", "priority": "high", "due": "2026-12-07",
         "status": "done"},
        {"title": "准备演示", "priority": "high", "due": "2026-12-09",
         "status": "in_progress"},
    ],
    "reminders": [
        {"text": "喝水"},
        {"text": "带伞", "time": "08:00"},
    ],
}


# ---------------------------------------------------------------------- #
# Helpers (same shape as tests/test_trade_skills.py)
# ---------------------------------------------------------------------- #

def _inspect(package_name):
    from src.gateway.skill_packages import inspect_path

    return inspect_path(str(SKILLS_DIR / package_name))


def _run_script(params, tmp_path):
    """Run the brief entrypoint with the real runner command.

    Returns (returncode, stdout_text, stderr_text).
    """
    from src.gateway.skill_runtime import build_command

    run_dir = tmp_path / f"run-{PACKAGE}"
    run_dir.mkdir(parents=True, exist_ok=True)
    input_path = run_dir / "input.json"
    input_path.write_text(json.dumps(params, ensure_ascii=False),
                          encoding="utf-8")
    script_path = SKILLS_DIR / PACKAGE / SCRIPT
    argv = build_command("python", str(script_path), str(run_dir),
                         str(input_path))
    env = dict(os.environ)
    env["JARVIS_ALLOW_NETWORK"] = "0"
    proc = subprocess.run(argv, capture_output=True, text=True,
                          timeout=60, cwd=str(run_dir))
    return proc.returncode, proc.stdout, proc.stderr


def _run_ok(params, tmp_path):
    """Run the script and return its parsed JSON result (asserting ok)."""
    from src.gateway.skill_runtime import _parse_result

    rc, stdout, stderr = _run_script(params, tmp_path)
    assert rc == 0, f"{PACKAGE} exit {rc}: {stderr[-500:]}"
    summary, payload, kind = _parse_result(stdout, rc)
    assert kind == "json", f"{PACKAGE} stdout is not JSON: {stdout[:200]}"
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
# 2. Fixture: agenda sort, conflict, overdue, focus top 3
# ---------------------------------------------------------------------- #

def test_brief_fixture(tmp_path):
    result = _run_ok(BRIEF_FIXTURE, tmp_path)
    assert result["skill"] == PACKAGE
    assert result["version"] == "1.0.0"
    assert result["date"] == "2026-12-09"
    assert "输入给定" in result["data_source"]

    # Agenda sorted by start, even though input was out of order.
    assert [e["title"] for e in result["agenda"]] == [
        "晨会", "项目评审", "午餐", "电话", "收尾"]
    assert result["agenda"][0]["attendees"] == ["小王"]

    # Exactly one conflict: 晨会 09:00-09:30 vs 项目评审 09:15-10:00.
    # Back-to-back 电话 15:00-15:30 / 收尾 15:30-16:00 is NOT one.
    assert len(result["conflicts"]) == 1
    conflict = result["conflicts"][0]
    assert conflict["event_a"] == "晨会"
    assert conflict["event_b"] == "项目评审"
    assert conflict["overlap_start"] == "09:15"
    assert conflict["overlap_end"] == "09:30"

    # Overdue: due < date and not done. The done task due 12-07 is out.
    assert [t["title"] for t in result["overdue"]] == ["交周报"]

    # Focus top 3: overdue first, then due today by priority.
    assert [t["title"] for t in result["focus"]] == [
        "交周报", "准备演示", "订机票"]

    # Reminders: timed first, untimed last.
    assert [r["text"] for r in result["reminders"]] == ["带伞", "喝水"]
    assert "5 场" in result["summary"]
    assert "1 组" in result["summary"]
    assert "1 项" in result["summary"]


def test_brief_back_to_back_is_not_a_conflict(tmp_path):
    params = {
        "date": "2026-12-09",
        "events": [
            {"title": "甲", "start": "10:00", "end": "11:00"},
            {"title": "乙", "start": "11:00", "end": "12:00"},
        ],
        "tasks": [],
        "reminders": [],
    }
    result = _run_ok(params, tmp_path)
    assert result["conflicts"] == []
    assert [e["title"] for e in result["agenda"]] == ["甲", "乙"]


# ---------------------------------------------------------------------- #
# 3. Boundary: empty events / empty tasks do not error
# ---------------------------------------------------------------------- #

def test_brief_empty_inputs(tmp_path):
    result = _run_ok({"date": "2026-12-09", "events": [], "tasks": [],
                      "reminders": []}, tmp_path)
    assert result["agenda"] == []
    assert result["conflicts"] == []
    assert result["overdue"] == []
    assert result["focus"] == []
    assert result["reminders"] == []
    assert "0 场" in result["summary"]


def test_brief_missing_lists_default_to_empty(tmp_path):
    result = _run_ok({"date": "2026-12-09"}, tmp_path)
    assert result["agenda"] == []
    assert result["overdue"] == []
    assert result["focus"] == []


# ---------------------------------------------------------------------- #
# 4. Invalid input: exit 1 + failed
# ---------------------------------------------------------------------- #

def test_brief_invalid_inputs(tmp_path):
    # Missing date.
    rc, stdout, _ = _run_script({"events": [], "tasks": []}, tmp_path)
    assert rc == 1
    assert json.loads(stdout)["status"] == "failed"
    # Bad date format.
    rc, stdout, _ = _run_script({"date": "12/09/2026"}, tmp_path)
    assert rc == 1
    assert json.loads(stdout)["status"] == "failed"
    # Bad time format.
    rc, stdout, _ = _run_script(
        {"date": "2026-12-09",
         "events": [{"title": "甲", "start": "9:00", "end": "10:00"}]},
        tmp_path)
    assert rc == 1
    assert json.loads(stdout)["status"] == "failed"
    # End not after start.
    rc, stdout, _ = _run_script(
        {"date": "2026-12-09",
         "events": [{"title": "甲", "start": "10:00", "end": "10:00"}]},
        tmp_path)
    assert rc == 1
    assert json.loads(stdout)["status"] == "failed"
    # Events not a list.
    rc, stdout, _ = _run_script(
        {"date": "2026-12-09", "events": {"title": "甲"}}, tmp_path)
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
    assert "1688" not in text
    assert "LIUHAO" not in text
