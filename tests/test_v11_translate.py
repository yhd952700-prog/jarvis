"""Tests for the general-translate skill (v1.1 general skills, roadmap 219).

Universal translation: language detection, sentence segmentation,
glossary hits, and QA on a model-produced draft. The script itself
never translates: without a draft it returns needs_model=true; with
a draft it checks numbers/dates, glossary terms, placeholders,
length ratio and untranslated fragments.

Two honest layers on this Linux dev VM (same pattern as
tests/test_trade_skills.py):
1. Package layer: skill_packages.inspect_path (parse + registry).
2. Script layer: the entrypoint script is executed with the exact
   runner command build_command() produces (python -I -X utf8 -c
   _PY_RUNNER), stdin/stdout contract identical to the Windows side.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = REPO_ROOT / "skills"

PACKAGE = "general-translate"
ENTRYPOINT = "translate"
SCRIPT = "scripts/translate.py"

# ---------------------------------------------------------------------- #
# Fixtures (deterministic expectations, never invented translations)
# ---------------------------------------------------------------------- #

ZH_FIXTURE = {
    "source_text": "你好世界。今天天气很好。",
    "target_lang": "en",
    "glossary": [{"term": "你好", "translation": "Hello"},
                 {"term": "天气", "translation": "weather"}],
}

EN_FIXTURE = {
    "source_text": "Hello world. This is a test.",
    "target_lang": "zh",
}

# Draft drops the number 99 and leaves one Chinese segment untranslated.
QA_BAD_FIXTURE = {
    "source_text": "价格是 99 美元。今天天气很好。",
    "target_lang": "en",
    "glossary": [{"term": "美元", "translation": "USD"}],
    "draft": "The price is USD. 今天天气很好。",
}

QA_GOOD_FIXTURE = {
    "source_text": "价格是 99 美元。今天天气很好。",
    "target_lang": "en",
    "glossary": [{"term": "美元", "translation": "USD"}],
    "draft": "The price is 99 USD. The weather is great today.",
}

PLACEHOLDER_FIXTURE = {
    "source_text": "请在 {date} 前确认，共 {count} 件。",
    "target_lang": "en",
    "draft": "Please confirm before {date}, total {count} items.",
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
# 2. Fixtures: detection, segmentation, glossary, needs_model
# ---------------------------------------------------------------------- #

def test_translate_zh_fixture(tmp_path):
    result = _run_ok(PACKAGE, ENTRYPOINT, ZH_FIXTURE, tmp_path)
    assert result["skill"] == PACKAGE
    assert result["version"] == "1.0.0"
    assert result["detected_lang"] == "zh"
    assert result["source_lang"] == "zh"
    assert result["target_lang"] == "en"
    assert result["segments"] == ["你好世界。", "今天天气很好。"]
    assert result["glossary_hits"] == [
        {"term": "你好", "translation": "Hello", "count": 1},
        {"term": "天气", "translation": "weather", "count": 1},
    ]
    assert result["needs_model"] is True
    assert "模型调用" in result["note"]
    assert "不自行翻译" in result["note"]
    assert "qa" not in result


def test_translate_en_fixture(tmp_path):
    result = _run_ok(PACKAGE, ENTRYPOINT, EN_FIXTURE, tmp_path)
    assert result["detected_lang"] == "en"
    assert result["segments"] == ["Hello world.", "This is a test."]
    assert result["glossary_hits"] == []
    assert result["needs_model"] is True


def test_source_lang_given_is_adopted(tmp_path):
    params = {"source_text": "Bonjour le monde.",
              "target_lang": "en", "source_lang": "fr"}
    result = _run_ok(PACKAGE, ENTRYPOINT, params, tmp_path)
    assert result["detected_lang"] == "fr"
    assert result["source_lang"] == "fr"
    assert result["segments"] == ["Bonjour le monde."]


def test_glossary_term_absent_is_not_a_hit(tmp_path):
    params = {"source_text": "今天天气很好。",
              "target_lang": "en",
              "glossary": [{"term": "美元", "translation": "USD"}]}
    result = _run_ok(PACKAGE, ENTRYPOINT, params, tmp_path)
    assert result["glossary_hits"] == []


# ---------------------------------------------------------------------- #
# 3. QA on a draft: catches number loss + untranslated fragment
# ---------------------------------------------------------------------- #

def test_qa_catches_number_loss_and_untranslated(tmp_path):
    result = _run_ok(PACKAGE, ENTRYPOINT, QA_BAD_FIXTURE, tmp_path)
    assert result["needs_model"] is False
    qa = result["qa"]
    assert qa["passed"] is False
    checks = {c["name"]: c for c in qa["checks"]}
    assert checks["numbers_dates"]["passed"] is False
    assert checks["numbers_dates"]["missing"] == ["99"]
    # Glossary term IS translated per the table (USD present, 美元 absent).
    assert checks["glossary"]["passed"] is True
    assert checks["placeholders"]["passed"] is True
    assert qa["untranslated_fragments"] == ["今天天气很好。"]


def test_qa_passes_clean_draft(tmp_path):
    result = _run_ok(PACKAGE, ENTRYPOINT, QA_GOOD_FIXTURE, tmp_path)
    qa = result["qa"]
    assert qa["passed"] is True
    assert all(c["passed"] for c in qa["checks"])
    assert qa["untranslated_fragments"] == []


def test_qa_placeholders_preserved(tmp_path):
    result = _run_ok(PACKAGE, ENTRYPOINT, PLACEHOLDER_FIXTURE, tmp_path)
    qa = result["qa"]
    checks = {c["name"]: c for c in qa["checks"]}
    assert checks["placeholders"]["passed"] is True
    assert checks["placeholders"]["missing"] == []
    assert qa["passed"] is True


def test_qa_catches_length_ratio_out_of_range(tmp_path):
    params = {"source_text": "这是一段很长的原文，需要完整翻译，不能只剩两个字。",
              "target_lang": "en", "draft": "OK."}
    result = _run_ok(PACKAGE, ENTRYPOINT, params, tmp_path)
    checks = {c["name"]: c for c in result["qa"]["checks"]}
    assert checks["length_ratio"]["passed"] is False
    assert result["qa"]["passed"] is False


def test_qa_catches_glossary_violation(tmp_path):
    params = {"source_text": "价格是 99 美元。",
              "target_lang": "en",
              "glossary": [{"term": "美元", "translation": "USD"}],
              "draft": "The price is 99 美元。"}
    result = _run_ok(PACKAGE, ENTRYPOINT, params, tmp_path)
    checks = {c["name"]: c for c in result["qa"]["checks"]}
    assert checks["glossary"]["passed"] is False
    assert checks["glossary"]["violations"] == ["美元"]


# ---------------------------------------------------------------------- #
# 4. Boundary: empty source text does not error
# ---------------------------------------------------------------------- #

def test_empty_source_text_ok(tmp_path):
    result = _run_ok(PACKAGE, ENTRYPOINT,
                     {"source_text": "", "target_lang": "en"}, tmp_path)
    assert result["detected_lang"] == "unknown"
    assert result["segments"] == []
    assert result["glossary_hits"] == []
    assert result["needs_model"] is True


# ---------------------------------------------------------------------- #
# 5. Invalid inputs: exit 1 + failed
# ---------------------------------------------------------------------- #

def test_invalid_inputs(tmp_path):
    # Missing target_lang.
    rc, stdout, _ = _run_script(
        PACKAGE, ENTRYPOINT, {"source_text": "你好"}, tmp_path)
    assert rc == 1
    assert json.loads(stdout)["status"] == "failed"
    # source_text is not a string.
    rc, stdout, _ = _run_script(
        PACKAGE, ENTRYPOINT,
        {"source_text": 123, "target_lang": "en"}, tmp_path)
    assert rc == 1
    assert json.loads(stdout)["status"] == "failed"
    # glossary is not a list.
    rc, stdout, _ = _run_script(
        PACKAGE, ENTRYPOINT,
        {"source_text": "你好", "target_lang": "en",
         "glossary": "美元"}, tmp_path)
    assert rc == 1
    assert json.loads(stdout)["status"] == "failed"
    # draft is not a string.
    rc, stdout, _ = _run_script(
        PACKAGE, ENTRYPOINT,
        {"source_text": "你好", "target_lang": "en", "draft": 5}, tmp_path)
    assert rc == 1
    assert json.loads(stdout)["status"] == "failed"


# ---------------------------------------------------------------------- #
# 6. SKILL.md body carries the playbook, and stays trade-free
# ---------------------------------------------------------------------- #

def test_skill_md_body_is_a_playbook():
    text = (SKILLS_DIR / PACKAGE / "SKILL.md").read_text(encoding="utf-8")
    assert ENTRYPOINT in text
    assert "验收口径" in text
    assert "步骤" in text
    assert "真机所需" in text
    assert "needs_model" in text
    assert "不自行翻译" in text
    # General skill: no trade-only content.
    assert "1688" not in text
    assert "LIUHAO" not in text
    assert "外贸" not in text
