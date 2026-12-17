"""Tests for the general-mail-triage skill (Jarvis v1.1, roadmap 263).

One V11 skill package under skills/:
- general-mail-triage: emails + rules -> first matching rule wins ->
  category / priority / action per email, with the rule and keyword
  named in the reason.

Two honest layers on this Linux dev VM (the skill runtime executes
scripts only on Windows, skill_runtime.py non-Windows _launch raises):
1. Package layer: skill_packages.inspect_path (parse + registry,
   fully runnable here).
2. Script layer: the entrypoint script is executed with the exact
   runner command build_command() produces (python -I -X utf8 -c
   _PY_RUNNER), stdin/stdout contract identical to the Windows side.
   run_package itself is NOT called here because it cannot launch on
   Linux.

Same helper pattern as tests/test_trade_skills.py.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = REPO_ROOT / "skills"

PACKAGE = "general-mail-triage"
ENTRYPOINT = "triage"

# ---------------------------------------------------------------------- #
# Fixture: deterministic rule triage (no semantics, only substrings)
# ---------------------------------------------------------------------- #

TRIAGE_FIXTURE = {
    "emails": [
        {"id": "m1", "from": "boss@example.com",
         "subject": "Q3 Budget Approval", "body": "Please review."},
        {"id": "m2", "from": "newsletter@shop.com",
         "subject": "INVOICE #1234 due", "body": "payment due this week"},
        {"id": "m3", "from": "friend@example.com",
         "subject": "Weekend plans", "body": "let us meet on Saturday"},
        {"id": "m4", "from": "support@vendor.com",
         "subject": "Your ticket", "body": "URGENT: payment failed"},
    ],
    "rules": [
        {"match": {"from_contains": "boss@"},
         "category": "领导来信", "priority": "高", "action": "优先处理"},
        {"match": {"subject_contains": "invoice"},
         "category": "账单", "priority": "中", "action": "归档待付"},
        {"match": {"body_contains": "payment"},
         "category": "账单", "priority": "低", "action": "稍后处理"},
    ],
}


# ---------------------------------------------------------------------- #
# Helpers (same pattern as tests/test_trade_skills.py)
# ---------------------------------------------------------------------- #

def _inspect(package_name):
    from src.gateway.skill_packages import inspect_path

    return inspect_path(str(SKILLS_DIR / package_name))


def _run_script(package_name, entrypoint_id, params, tmp_path):
    """Run an entrypoint script with the real runner command.

    Returns (returncode, stdout_text, stderr_text).
    """
    from src.gateway.skill_runtime import build_command

    script_map = {PACKAGE: "scripts/triage.py"}
    run_dir = tmp_path / f"run-{package_name}"
    run_dir.mkdir(parents=True, exist_ok=True)
    input_path = run_dir / "input.json"
    input_path.write_text(json.dumps(params, ensure_ascii=False),
                          encoding="utf-8")
    script_path = SKILLS_DIR / package_name / script_map[package_name]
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
# 2. Fixture: first match wins, unclassified, case-insensitive
# ---------------------------------------------------------------------- #

def test_triage_fixture(tmp_path):
    result = _run_ok(PACKAGE, ENTRYPOINT, TRIAGE_FIXTURE, tmp_path)
    assert result["skill"] == PACKAGE
    assert result["total"] == 4
    assert result["classified"] == 3
    assert result["unclassified"] == 1
    assert "不是语义理解" in result["method"]
    assert "规则分拣" in result["method"]
    assert "共 4 封：3 封已分类，1 封未分类。" in result["summary"]

    by_id = {r["id"]: r for r in result["results"]}
    assert [r["id"] for r in result["results"]] == ["m1", "m2", "m3", "m4"]

    m1 = by_id["m1"]
    assert m1["category"] == "领导来信"
    assert m1["priority"] == "高"
    assert m1["action"] == "优先处理"
    assert m1["rule_index"] == 1
    assert "规则 #1" in m1["reason"]
    assert "boss@" in m1["reason"]

    # m2 matches rule #2 (subject "INVOICE") AND rule #3 (body "payment"):
    # first match wins, so rule #2 decides.
    m2 = by_id["m2"]
    assert m2["category"] == "账单"
    assert m2["priority"] == "中"
    assert m2["action"] == "归档待付"
    assert m2["rule_index"] == 2
    assert "规则 #2" in m2["reason"]
    assert "invoice" in m2["reason"]

    # No rule matches m3.
    m3 = by_id["m3"]
    assert m3["category"] == "未分类"
    assert m3["priority"] == "中"
    assert m3["action"] == "人工复核"
    assert m3["rule_index"] is None
    assert "无规则命中" in m3["reason"]

    # m4 matches only rule #3, via the body.
    m4 = by_id["m4"]
    assert m4["category"] == "账单"
    assert m4["priority"] == "低"
    assert m4["action"] == "稍后处理"
    assert m4["rule_index"] == 3
    assert "payment" in m4["reason"]


def test_triage_case_insensitive_from_and_body(tmp_path):
    params = {
        "emails": [
            {"id": "a", "from": "BOSS@EXAMPLE.COM", "subject": "hi",
             "body": "nothing"},
            {"id": "b", "from": "x@y.z", "subject": "hi",
             "body": "Please PAYMENT now"},
        ],
        "rules": [
            {"match": {"from_contains": "boss@"},
             "category": "领导来信", "priority": "高", "action": "优先处理"},
            {"match": {"body_contains": "payment"},
             "category": "账单", "priority": "低", "action": "稍后处理"},
        ],
    }
    result = _run_ok(PACKAGE, ENTRYPOINT, params, tmp_path)
    by_id = {r["id"]: r for r in result["results"]}
    assert by_id["a"]["rule_index"] == 1
    assert by_id["b"]["rule_index"] == 2


def test_triage_catch_all_rule_matches_everything(tmp_path):
    params = {
        "emails": [
            {"id": "a", "from": "x@y.z", "subject": "hello", "body": ""},
        ],
        "rules": [
            {"match": {"subject_contains": "invoice"},
             "category": "账单", "priority": "中", "action": "归档待付"},
            {"match": {}, "category": "其他", "priority": "低",
             "action": "稍后处理"},
        ],
    }
    result = _run_ok(PACKAGE, ENTRYPOINT, params, tmp_path)
    only = result["results"][0]
    assert only["category"] == "其他"
    assert only["rule_index"] == 2
    assert "兜底规则" in only["reason"]


# ---------------------------------------------------------------------- #
# 3. Boundary: empty email list does not error
# ---------------------------------------------------------------------- #

def test_triage_empty_email_list(tmp_path):
    result = _run_ok(PACKAGE, ENTRYPOINT,
                     {"emails": [], "rules": TRIAGE_FIXTURE["rules"]},
                     tmp_path)
    assert result["total"] == 0
    assert result["classified"] == 0
    assert result["unclassified"] == 0
    assert result["results"] == []
    assert "共 0 封" in result["summary"]


def test_triage_empty_rules_all_unclassified(tmp_path):
    result = _run_ok(PACKAGE, ENTRYPOINT,
                     {"emails": TRIAGE_FIXTURE["emails"], "rules": []},
                     tmp_path)
    assert result["total"] == 4
    assert result["classified"] == 0
    assert result["unclassified"] == 4
    assert all(r["category"] == "未分类" for r in result["results"])


# ---------------------------------------------------------------------- #
# 4. Illegal inputs: exit 1 + {"status": "failed"}
# ---------------------------------------------------------------------- #

def test_triage_invalid_inputs(tmp_path):
    rc, stdout, _ = _run_script(
        PACKAGE, ENTRYPOINT, {"emails": "not-a-list", "rules": []}, tmp_path)
    assert rc == 1
    assert json.loads(stdout)["status"] == "failed"

    rc, stdout, _ = _run_script(
        PACKAGE, ENTRYPOINT,
        {"emails": [{"id": "a", "subject": "x"}],
         "rules": [{"match": {}, "priority": "高"}]},
        tmp_path)
    assert rc == 1
    assert json.loads(stdout)["status"] == "failed"

    rc, stdout, _ = _run_script(
        PACKAGE, ENTRYPOINT,
        {"emails": [{"id": "a", "subject": "x"}],
         "rules": [{"match": {}, "category": "其他", "priority": "紧急",
                    "action": "处理"}]},
        tmp_path)
    assert rc == 1
    assert "priority" in json.loads(stdout)["error"]

    rc, stdout, _ = _run_script(
        PACKAGE, ENTRYPOINT,
        {"emails": [{"subject": "no id here"}], "rules": []}, tmp_path)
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
    assert "general-mail-triage" in text
    assert "1688" not in text
    assert "LIUHAO" not in text
    assert "外贸" not in text
