"""Tests for the general-meeting-notes skill (v1.1, roadmap 261).

One general skill package under skills/:
- general-meeting-notes: verbatim transcript -> marker extraction ->
  structured minutes (decisions / action items / open questions / summary)

Two honest layers on this Linux dev VM (the skill runtime executes
scripts only on Windows, skill_runtime.py non-Windows _launch raises):
1. Package layer: skill_packages.inspect_path (parse + registry,
   fully runnable here).
2. Script layer: the entrypoint script is executed with the exact
   runner command build_command() produces (python -I -X utf8 -c
   _PY_RUNNER), stdin/stdout contract identical to the Windows side.
   run_package itself is NOT called here because it cannot launch on
   Linux; the Windows path (install -> approve -> run_skill) is
   documented in docs/TRADE-SKILLS.md.

The extraction rules asserted here are the ones defined in
skills/general-meeting-notes/scripts/minutes.py (marker lists, owner
and due extraction, low_confidence flags); no speech content is
invented beyond the fixture transcript.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = REPO_ROOT / "skills"

PACKAGE = "general-meeting-notes"
ENTRYPOINT = "minutes"
SCRIPT = "scripts/minutes.py"

# ---------------------------------------------------------------------- #
# Fixture: 8-turn Chinese transcript — 2 decisions (1 weak), 2 action
# items (with owner + due), 2 open questions (1 without ？).
# ---------------------------------------------------------------------- #

MEETING_FIXTURE = {
    "title": "下季度产品发布计划讨论会",
    "date": "2026-12-09",
    "attendees": ["主持人", "李明", "王芳", "陈强", "小张"],
    "transcript": [
        {"speaker": "主持人", "text": "今天讨论下季度产品发布计划，大家先同步进展。"},
        {"speaker": "李明", "text": "决定：新品发布会定在12月20日举行，场地就这么定在会议中心。"},
        {"speaker": "王芳", "text": "我负责联系场地和供应商，12月15日之前完成确认。"},
        {"speaker": "李明", "text": "宣传物料由小张去做，下周三前交初稿。"},
        {"speaker": "王芳", "text": "预算是否需要再增加？"},
        {"speaker": "陈强", "text": "同意把预算上调到5万元。"},
        {"speaker": "主持人", "text": "发布会邀请名单需确认，待定。"},
        {"speaker": "李明", "text": "散会前把分工表发出来。"},
    ],
}


# ---------------------------------------------------------------------- #
# Helpers (same pattern as tests/test_trade_skills.py)
# ---------------------------------------------------------------------- #

def _inspect(package_name):
    from src.gateway.skill_packages import inspect_path

    return inspect_path(str(SKILLS_DIR / package_name))


def _run_script(params, tmp_path):
    """Run the entrypoint script with the real runner command.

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
# 2. Fixture: decisions / action items / open questions / summary
# ---------------------------------------------------------------------- #

def test_minutes_fixture(tmp_path):
    result = _run_ok(MEETING_FIXTURE, tmp_path)
    assert result["skill"] == PACKAGE
    assert result["version"] == "1.0.0"
    assert result["title"] == "下季度产品发布计划讨论会"
    assert result["date"] == "2026-12-09"

    summary = result["summary"]
    assert summary["speaker_count"] == 4
    assert summary["turn_count"] == 8
    assert summary["decision_count"] == 2
    assert summary["action_item_count"] == 2
    assert summary["open_question_count"] == 2

    decisions = result["decisions"]
    assert "12月20日" in decisions[0]["text"]
    assert decisions[0]["low_confidence"] is False
    # Weak marker only ("同意") -> low confidence.
    assert "同意" in decisions[1]["text"]
    assert decisions[1]["low_confidence"] is True

    items = result["action_items"]
    assert items[0]["owner"] == "王芳"
    assert items[0]["due"] == "12月15日"
    assert items[0]["low_confidence"] is False
    # Owner named in the line (小张), not the speaker (李明).
    assert items[1]["owner"] == "小张"
    assert items[1]["due"] == "下周三"
    assert items[1]["low_confidence"] is False

    questions = result["open_questions"]
    assert questions[0]["text"].endswith("？")
    assert questions[0]["low_confidence"] is False
    # No ？, only 待定 -> low confidence.
    assert "待定" in questions[1]["text"]
    assert questions[1]["low_confidence"] is True

    # Nothing invented: every extracted line is verbatim from the fixture.
    fixture_texts = {turn["text"] for turn in MEETING_FIXTURE["transcript"]}
    for item in decisions + items + questions:
        assert item["text"] in fixture_texts
    # Honest boundary is stated in the output.
    assert any("模型" in note for note in result["notes"])


# ---------------------------------------------------------------------- #
# 3. Boundary: empty transcript does not error, all counts are 0
# ---------------------------------------------------------------------- #

def test_minutes_empty_transcript(tmp_path):
    result = _run_ok(
        {"title": "空会", "date": "2026-12-09", "attendees": [],
         "transcript": []},
        tmp_path)
    assert result["decisions"] == []
    assert result["action_items"] == []
    assert result["open_questions"] == []
    assert result["summary"] == {
        "speaker_count": 0,
        "turn_count": 0,
        "decision_count": 0,
        "action_item_count": 0,
        "open_question_count": 0,
    }


def test_minutes_action_without_due_is_null(tmp_path):
    result = _run_ok(
        {"title": "t", "date": "2026-12-09", "attendees": ["王芳"],
         "transcript": [
             {"speaker": "王芳", "text": "这个报告我负责整理。"},
         ]},
        tmp_path)
    assert len(result["action_items"]) == 1
    assert result["action_items"][0]["owner"] == "王芳"
    assert result["action_items"][0]["due"] is None


# ---------------------------------------------------------------------- #
# 4. Invalid inputs: exit 1 + failed
# ---------------------------------------------------------------------- #

def test_minutes_invalid_inputs(tmp_path):
    rc, stdout, _ = _run_script(
        {"title": "t", "date": "2026-12-09", "attendees": [],
         "transcript": "不是列表"},
        tmp_path)
    assert rc == 1
    assert json.loads(stdout)["status"] == "failed"
    rc, stdout, _ = _run_script(
        {"title": "t", "date": "2026-12-09", "attendees": [],
         "transcript": [{"speaker": "王芳"}]},
        tmp_path)
    assert rc == 1
    assert json.loads(stdout)["status"] == "failed"
    rc, stdout, _ = _run_script(
        {"title": "t", "date": "2026-12-09", "attendees": [],
         "transcript": [{"speaker": "王芳", "text": 123}]},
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
    # General skill: no trade-only content.
    assert "1688" not in text
    assert "LIUHAO" not in text
    assert "外贸" not in text
