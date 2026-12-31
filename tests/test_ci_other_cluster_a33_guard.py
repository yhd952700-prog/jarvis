"""ci-other-cluster-a33 guard: real-caller shapes the judgement faces
refused in CI 52920303145 (butler 2 + upgrade rollback 2 +
deployment-gate refs 2).

* A model plan carrying a secret-shaped note was rejected as
  not-JSON (parse judgement refuses secret values), so the retry
  got the wrong error and the redacted-log contract never fired.
  The decomposer now redacts the parse copy.
* An unscoped runtime binds the global_legacy bucket; passing it
  as expected_space_id was refused as a shape error, so every
  model plan fell back to keyword. The bucket maps to blank.
* Compat finding titles naming ``integrity.key`` /
  ``model_config.key`` read secret-shaped, so constructing any
  finding raised and every rollback failed.
* AUDIT_DB_PATH CI refs were line anchors into ci.yml and drifted
  on every workflow edit; they are job symbol anchors now, and
  the posture table-driven ref points at the current read line.
"""
from __future__ import annotations

import ast
import importlib.util
import json
import logging
import pathlib

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_compat_titles_pass_finding_text_judgement():
    from src.common.compat_value import judged_required_field

    tree = ast.parse(
        (REPO_ROOT / "src/upgrade/compat.py").read_text(encoding="utf-8"))
    titles = [
        node.value.value
        for node in ast.walk(tree)
        if isinstance(node, ast.keyword) and node.arg == "title"
        and isinstance(node.value, ast.Constant)
        and isinstance(node.value.value, str)
    ]
    assert len(titles) >= 15
    for title in titles:
        assert judged_required_field(title) is not None, title


def test_deployment_gate_refs_resolve():
    spec = importlib.util.spec_from_file_location(
        "_jarvis_gate_vars_a33",
        REPO_ROOT / "scripts" / "verify_deployment_gate_vars.py")
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    assert gate.drifted_refs(
        "AUDIT_DB_PATH",
        [".github/workflows/ci.yml::guardrails",
         ".github/workflows/ci.yml::guardrails-extended",
         ".github/workflows/ci.yml::console-readability"], ()) == []
    consts = gate.constant_aliases(["JARVIS_POSTURE_STRICT"])
    assert gate.drifted_refs(
        "JARVIS_POSTURE_STRICT", ["src/security/posture.py:141"], (),
        consts.get("JARVIS_POSTURE_STRICT", ())) == []


class _Inner:
    agent_ids = None

    def decompose(self, goal):
        return []


def test_secret_note_plan_reports_contract_error_not_json(caplog):
    from src.ai.llm_decomposer import LLMTaskDecomposer
    from src.kernels.execution import Goal

    raw = json.dumps([{
        "name": "写报告", "capability": "file_write", "inputs": {},
        "note": "Bearer sk-supersecretvalue123456",
    }], ensure_ascii=False)
    decomposer = LLMTaskDecomposer(
        _Inner(), generator=lambda prompt: raw,
        capability_provider=lambda: {"file_write"})
    goal = Goal(id="goal-a33", natural_language="写周报", scope="L1")
    with caplog.at_level(logging.WARNING, logger="jarvis.ai.llm_decomposer"):
        decomposer.decompose(goal)
    assert "缺少能力 file_write 的必需输入" in caplog.text
    assert "不是合法 JSON" not in caplog.text
    assert "sk-supersecret" not in caplog.text


def test_global_legacy_bucket_accepts_model_plan():
    from src.ai.llm_decomposer import LLMTaskDecomposer
    from src.kernels.execution import Goal

    plan = json.dumps([{
        "name": "调研", "capability": "network_bus",
        "inputs": {"query": "AI 开源项目"}, "depends_on": [],
    }], ensure_ascii=False)
    decomposer = LLMTaskDecomposer(
        _Inner(), generator=lambda prompt: plan,
        capability_provider=lambda: {"network_bus"},
        space_id="global_legacy")
    goal = Goal(id="goal-a33b", natural_language="调研", scope="L1")
    tasks = decomposer.decompose(goal)
    assert [t.capability_id for t in tasks] == ["network_bus"]
    assert goal.metadata["decomposition_source"] == "model"
