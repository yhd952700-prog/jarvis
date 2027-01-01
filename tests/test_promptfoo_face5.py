"""Face 5 guard: promptfoo whole official package is the eval face.

Hughes whole-set order: deterministic assertion evaluation runs
through promptfoo's official CLI + config shape as-is, pinned,
telemetry hard-off, echo provider only (no model, no grader
spend). The self-built weighted assertion-set judgement in
eval_value is deleted, not kept as a second authority; deepeval
stays a status-only preset (judge-model metrics, not chosen).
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


def test_poc_uses_single_authority_pin_and_telemetry():
    poc = (ROOT / "scripts/promptfoo_eval_poc.py").read_text(
        encoding="utf-8")
    assert "from src.common.promptfoo_status import" in poc
    assert "PRESET_ARGS" in poc
    assert "TELEMETRY_ENV" in poc
    assert '"eval"' in poc
    assert "promptfooconfig.yaml" in poc
    from src.common.promptfoo_status import (
        PINNED_VERSION,
        PRESET_ARGS,
        TELEMETRY_ENV,
        promptfoo_status,
    )
    assert f"promptfoo@{PINNED_VERSION}" in PRESET_ARGS
    assert TELEMETRY_ENV == {"PROMPTFOO_DISABLE_TELEMETRY": "1"}
    status = promptfoo_status()
    assert status["runs_evaluation"] is False
    assert status["telemetry_disabled"] is True


def test_ci_step_runs_official_package_poc():
    wf = (ROOT / ".github/workflows/tools-verify.yml").read_text(
        encoding="utf-8")
    assert "promptfoo_eval_poc.py" in wf
    assert "eval/promptfoo/promptfooconfig.yaml" in wf
