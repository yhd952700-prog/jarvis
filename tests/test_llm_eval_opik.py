"""Opik 本地 LLM 评估面：本地出分、单一账本、Space fail-closed。

负测要点：未知指标/缺 reference/缺 space_id 一律拒绝不编分；
他 Space 分数不进本 Space 汇总；成员可见清单为空即零行；
追踪/分析上报开关在导入前写死（不造第二追踪权威）。
"""
import os

import pytest

pytest.importorskip("opik")

from src.evaluation.llm_eval import (  # noqa: E402
    LlmEvalError,
    eval_summary,
    record_score,
    score_local,
)


@pytest.fixture(autouse=True)
def _ledger(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "JARVIS_ACCOUNT_USAGE_DB", str(tmp_path / "usage.sqlite3"))


def test_local_metrics_score_without_server():
    assert score_local("equals", "hi", reference="hi")["value"] == 1.0
    assert score_local("equals", "hi", reference="yo")["value"] == 0.0
    assert score_local("contains", "hello world", reference="world")["value"] == 1.0
    lev = score_local("levenshtein", "kitten", reference="sitting")["value"]
    assert 0.0 < lev < 1.0
    assert score_local("is_json", '{"a": 1}')["value"] == 1.0
    assert score_local("is_json", "not json")["value"] == 0.0
    assert score_local("regex", "abc123", regex=r"\d+")["value"] == 1.0


def test_tracking_and_analytics_disabled():
    assert os.environ.get("OPIK_TRACK_DISABLE") == "true"
    assert os.environ.get("OPIK_ANALYTICS_ENABLE") == "false"
    assert os.environ.get("OPIK_SENTRY_ENABLE") == "false"


def test_preset_env_cannot_reenable_reporting():
    """预设环境把上报打开时，导入 llm_eval 必须强写关掉。"""
    import subprocess
    import sys

    env = {**os.environ, "OPIK_TRACK_DISABLE": "false",
           "OPIK_ANALYTICS_ENABLE": "true",
           "OPIK_SENTRY_ENABLE": "true"}
    proc = subprocess.run(
        [sys.executable, "-c",
         "import os; import src.evaluation.llm_eval; "
         "print(os.environ['OPIK_TRACK_DISABLE'], "
         "os.environ['OPIK_ANALYTICS_ENABLE'], "
         "os.environ['OPIK_SENTRY_ENABLE'])"],
        capture_output=True, text=True, env=env, timeout=120)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "true false false"


def test_empty_reference_and_invalid_regex_rejected():
    with pytest.raises(LlmEvalError):
        score_local("equals", "", reference="")
    with pytest.raises(LlmEvalError):
        score_local("contains", "x", reference="  ")
    with pytest.raises(LlmEvalError):
        score_local("regex", "x", regex="[")


def test_rejects_unknown_metric_and_missing_reference():
    with pytest.raises(LlmEvalError):
        score_local("hallucination", "x", reference="y")
    with pytest.raises(LlmEvalError):
        score_local("equals", "x")
    with pytest.raises(LlmEvalError):
        score_local("regex", "x")


def test_record_requires_space_and_summary_is_space_scoped():
    with pytest.raises(LlmEvalError):
        record_score(space_id="", metric="equals", output="a", reference="a")
    record_score(space_id="space-a", metric="equals",
                 output="a", reference="a")
    record_score(space_id="space-b", metric="equals",
                 output="a", reference="b")
    a = eval_summary(space_id="space-a")
    assert a["total"] == 1
    assert a["by_metric"][0]["avg"] == 1.0
    b = eval_summary(space_id="space-b")
    assert b["total"] == 1
    assert b["by_metric"][0]["avg"] == 0.0


def test_visible_space_ids_fail_closed():
    record_score(space_id="space-a", metric="contains",
                 output="hello", reference="hell")
    assert eval_summary(visible_space_ids=[])["total"] == 0
    assert eval_summary(visible_space_ids=["space-b"])["total"] == 0
    assert eval_summary(
        space_id="space-a", visible_space_ids=["space-b"])["total"] == 0
    assert eval_summary(visible_space_ids=["space-a"])["total"] == 1


def test_usage_endpoints_llm_eval_and_space_fail_closed():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from src.gateway.ai_management import GoalViewer
    from src.gateway.usage_summary import build_router

    record_score(space_id="space-a", metric="equals",
                 output="a", reference="a")
    viewer = GoalViewer(principal="root1", subtree=("root1",), is_root=True)
    app = FastAPI()
    app.include_router(build_router(viewer_dependency=lambda: viewer))
    client = TestClient(app)
    got = client.get("/v1/usage/llm-eval")
    assert got.status_code == 200
    assert got.json()["total"] == 1
    summary = client.get("/v1/usage/summary")
    assert summary.status_code == 200
    assert summary.json()["llm_eval"]["total"] == 1
    # 不属于调用者的 Space：404 且不落账（fail-closed）。
    bad = client.post("/v1/usage/llm-eval/score", json={
        "space_id": "no-such-space", "metric": "equals",
        "output": "a", "reference": "a"})
    assert bad.status_code == 404
    assert eval_summary()["total"] == 1
