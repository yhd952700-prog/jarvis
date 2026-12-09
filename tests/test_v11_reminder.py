"""Tests for the general-reminder-tasks skill (v1.1, roadmap 56).

One V7 skill package under skills/:
- general-reminder-tasks: one Chinese reminder sentence -> a task with
  a due date/datetime and a recurrence rule (parse only, never fires).

Two honest layers on this Linux dev VM (same as test_trade_skills.py):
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

PACKAGE = "general-reminder-tasks"
ENTRYPOINT = "remind"
SCRIPT = "scripts/remind.py"

# Fixed reference time: Wednesday 2026-12-09 07:00 (all fixture due
# dates below are computed from this, never from the wall clock).
NOW = "2026-12-09T07:00:00"


@pytest.fixture
def isolated_data(monkeypatch, tmp_path):
    """Point the skill store / runtime data dirs at tmp_path.

    Same pattern as tests/gateway/test_skill_runtime.py::_isolate.
    """
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    return tmp_path


def _inspect(package_name):
    from src.gateway.skill_packages import inspect_path

    return inspect_path(str(SKILLS_DIR / package_name))


def _run_script(params, tmp_path):
    """Run the remind entrypoint with the real runner command.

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


def _task(params, tmp_path):
    result = _run_ok(params, tmp_path)
    assert result["skill"] == PACKAGE
    return result["task"]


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
# 2. Fixtures: four required classes, fixed now, deterministic dues
# ---------------------------------------------------------------------- #

def test_remind_tomorrow_afternoon(tmp_path):
    task = _task({"text": "明天下午 3 点开会", "now": NOW}, tmp_path)
    assert task["title"] == "开会"
    assert task["due"] == "2026-12-10T15:00:00"
    assert task["recurrence"] == {"type": "none", "detail": None}
    assert task["source_text"] == "明天下午 3 点开会"
    assert task["needs_clarification"] == []


def test_remind_daily_morning(tmp_path):
    task = _task({"text": "每天早上 8 点吃药", "now": NOW}, tmp_path)
    assert task["title"] == "吃药"
    assert task["due"] == "2026-12-09T08:00:00"
    assert task["recurrence"]["type"] == "daily"
    assert task["recurrence"]["detail"] == {"time": "08:00"}
    assert task["needs_clarification"] == []


def test_remind_next_monday(tmp_path):
    task = _task({"text": "下周一交报告", "now": NOW}, tmp_path)
    assert task["title"] == "交报告"
    assert task["due"] == "2026-12-14"
    assert task["recurrence"] == {"type": "none", "detail": None}
    assert task["needs_clarification"] == []


def test_remind_days_later(tmp_path):
    task = _task({"text": "3 天后提醒我", "now": NOW}, tmp_path)
    assert task["title"] == "提醒我"
    assert task["due"] == "2026-12-12"
    assert task["recurrence"] == {"type": "none", "detail": None}
    assert task["needs_clarification"] == []


def test_remind_weekly_monthly_and_hours(tmp_path):
    task = _task({"text": "每周三下午 2 点开会", "now": NOW}, tmp_path)
    assert task["due"] == "2026-12-09T14:00:00"
    assert task["recurrence"]["type"] == "weekly"
    assert task["recurrence"]["detail"]["weekday"] == 2
    assert task["recurrence"]["detail"]["time"] == "14:00"
    task = _task({"text": "每月 15 日交房租", "now": NOW}, tmp_path)
    assert task["due"] == "2026-12-15"
    assert task["recurrence"]["type"] == "monthly"
    assert task["recurrence"]["detail"]["day"] == 15
    task = _task({"text": "5 小时后喝水", "now": NOW}, tmp_path)
    assert task["due"] == "2026-12-09T12:00:00"
    assert task["recurrence"] == {"type": "none", "detail": None}


def test_remind_daily_rolls_over_when_time_passed(tmp_path):
    task = _task({"text": "每天早上 8 点吃药",
                  "now": "2026-12-09T09:00:00"}, tmp_path)
    assert task["due"] == "2026-12-10T08:00:00"
    assert task["recurrence"]["type"] == "daily"


def test_remind_date_only_when_no_time(tmp_path):
    task = _task({"text": "明天开会", "now": NOW}, tmp_path)
    assert task["due"] == "2026-12-10"
    assert task["needs_clarification"] == []


# ---------------------------------------------------------------------- #
# 3. Boundaries: no time expression / ambiguous time -> due null
# ---------------------------------------------------------------------- #

def test_remind_no_time_expression(tmp_path):
    task = _task({"text": "开会", "now": NOW}, tmp_path)
    assert task["due"] is None
    assert task["needs_clarification"]
    assert "没说哪天" in task["needs_clarification"]


def test_remind_ambiguous_time_not_guessed(tmp_path):
    task = _task({"text": "明天 3 点开会", "now": NOW}, tmp_path)
    assert task["due"] is None
    assert "没说上午还是下午" in task["needs_clarification"]
    task = _task({"text": "下周交报告", "now": NOW}, tmp_path)
    assert task["due"] is None
    assert "没说星期几" in task["needs_clarification"]
    task = _task({"text": "明天下午开会", "now": NOW}, tmp_path)
    assert task["due"] is None
    assert "没说几点" in task["needs_clarification"]
    task = _task({"text": "下午 3 点开会", "now": NOW}, tmp_path)
    assert task["due"] is None
    assert "没说哪天" in task["needs_clarification"]


# ---------------------------------------------------------------------- #
# 4. Invalid inputs: exit 1 + failed
# ---------------------------------------------------------------------- #

@pytest.mark.parametrize("params", [
    {"text": "", "now": NOW},
    {"text": "   ", "now": NOW},
    {"text": 123, "now": NOW},
    {"now": NOW},
    {"text": "明天开会", "now": "不是日期"},
    {"text": "明天开会", "now": 20261209},
])
def test_remind_invalid_inputs(params, tmp_path):
    rc, stdout, _ = _run_script(params, tmp_path)
    assert rc == 1
    assert json.loads(stdout)["status"] == "failed"


# ---------------------------------------------------------------------- #
# 5. Registry: install lands the skill, disabled by default
# ---------------------------------------------------------------------- #

def test_install_registers_skill_disabled(isolated_data):
    from src.gateway.skill_packages import install_from_path
    from src.gateway.skill_store import SkillStore

    install_from_path(str(SKILLS_DIR / PACKAGE), principal="chat")
    records = {r["name"]: r for r in SkillStore().list_records()}
    assert PACKAGE in records
    assert records[PACKAGE]["enabled"] is False
    assert records[PACKAGE]["category"] == "general"


# ---------------------------------------------------------------------- #
# 6. SKILL.md body carries the playbook (steps / acceptance), not a stub
# ---------------------------------------------------------------------- #

def test_skill_md_body_is_a_playbook():
    text = (SKILLS_DIR / PACKAGE / "SKILL.md").read_text(encoding="utf-8")
    assert ENTRYPOINT in text
    assert "验收口径" in text
    assert "步骤" in text
    assert "真机所需" in text
    # General skill: no trade-only content.
    assert "1688" not in text
    assert "LIUHAO" not in text
    assert "外贸" not in text
