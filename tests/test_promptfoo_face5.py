"""Face 5 guard: promptfoo whole official package is the eval face.

Hughes whole-set order: deterministic assertion evaluation runs
through promptfoo's official CLI + config shape as-is, pinned,
telemetry hard-off, echo provider only (no model, no grader
spend). The self-built weighted assertion-set judgement in
eval_value is deleted, not kept as a second authority. deepeval
lost the choose-one (judge-model default, posthog, cloud default;
metric face overlaps opik + promptfoo llm-rubric): batch 10
deleted its preset module and entry, it is not installed.
The clickable promptfoo-check entry runs the same fixed suite as
the CI POC through the single exit (batch 10 entry closure).
"""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "eval" / "promptfoo" / "promptfooconfig.yaml"


def test_suite_is_deterministic_echo_only_no_grader():
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    assert cfg["providers"] == ["echo"]
    kinds = {a["type"] for t in cfg["tests"] for a in t["assert"]}
    assert kinds <= {"is-json", "contains", "icontains", "regex",
                     "equals"}
    assert {"is-json", "contains", "equals"} <= kinds
    assert len(cfg["tests"]) >= 3


def test_self_built_assertion_set_judgement_deleted():
    src = (ROOT / "src/common/eval_value.py").read_text(
        encoding="utf-8")
    assert "def judged_assertion_set" not in src
    assert "def assertion_set_may_pass" not in src
    assert "promptfoo" in src


def test_single_exit_pin_telemetry_and_runner():
    from src.common.promptfoo_status import (
        PINNED_VERSION,
        PRESET_ARGS,
        SUITE_CONFIG,
        TELEMETRY_ENV,
        promptfoo_status,
        run_promptfoo_suite,
    )
    assert f"promptfoo@{PINNED_VERSION}" in PRESET_ARGS
    assert TELEMETRY_ENV == {"PROMPTFOO_DISABLE_TELEMETRY": "1"}
    assert SUITE_CONFIG == CONFIG
    status = promptfoo_status()
    assert status["runs_evaluation"] is False
    assert status["telemetry_disabled"] is True
    assert status["suite_available"] is True
    assert callable(run_promptfoo_suite)
    src = (ROOT / "src/common/promptfoo_status.py").read_text(
        encoding="utf-8")
    assert '"eval"' in src
    assert "promptfooconfig.yaml" in src


def test_poc_and_entry_share_single_runner():
    poc = (ROOT / "scripts/promptfoo_eval_poc.py").read_text(
        encoding="utf-8")
    assert "run_promptfoo_suite" in poc
    gw = (ROOT / "src/gateway/text_tools_api.py").read_text(
        encoding="utf-8")
    assert '"promptfoo-check": _run_promptfoo_check' in gw
    assert "run_promptfoo_suite()" in gw
    assert '"run"' in gw.split("_run_promptfoo_check")[1][:600]


def test_deepeval_loser_preset_deleted_not_second_authority():
    assert not (ROOT / "src/common/deepeval_status.py").exists()
    gw = (ROOT / "src/gateway/text_tools_api.py").read_text(
        encoding="utf-8")
    assert "deepeval-check" not in gw
    assert "deepeval_status" not in gw


def test_ci_step_runs_official_package_poc():
    wf = (ROOT / ".github/workflows/tools-verify.yml").read_text(
        encoding="utf-8")
    assert "promptfoo_eval_poc.py" in wf
    assert "eval/promptfoo/promptfooconfig.yaml" in wf
    assert "src/common/promptfoo_status.py" in wf
