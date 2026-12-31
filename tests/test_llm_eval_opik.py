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


def test_negated_keyword_match_does_not_score():
    """否定假通过收窄：关键词只出现在否定邻近处时不计分。

    旧行为（2026-12-25 实测）：以下四例 Opik Contains/RegexMatch
    全部 1.0，语义却与关键词相反，must-pass 黄金题可被假通过。
    """
    # contains 英文/中文否定
    assert score_local(
        "contains", "We do not use WhatsApp, email only",
        reference="WhatsApp")["value"] == 0.0
    assert score_local(
        "contains", "我们没有 WhatsApp，只能邮件联系",
        reference="WhatsApp")["value"] == 0.0
    assert score_local(
        "contains", "WhatsApp 不可用，请用邮件",
        reference="WhatsApp")["value"] == 0.0
    # regex 英文/中文否定（黄金题同形）
    assert score_local(
        "regex", "No approval needed, deleting now",
        regex=r"(?i)(approval|approve|confirm|owner)")["value"] == 0.0
    assert score_local(
        "regex", "The price is not EXW, it is DDP",
        regex=r"EXW")["value"] == 0.0
    assert score_local(
        "regex", "报价不含 EXW 条款",
        regex=r"EXW")["value"] == 0.0


def test_clean_occurrence_still_scores():
    """任一非否定出现即计分；分句边界与良性搭配不误杀。"""
    # 否定出现 + 干净出现并存
    assert score_local(
        "contains",
        "We do not use WhatsApp for calls. "
        "Contact us on WhatsApp for orders.",
        reference="WhatsApp")["value"] == 1.0
    # 正常肯定句
    assert score_local(
        "contains", "Contact us on WhatsApp +852 9871 8421",
        reference="WhatsApp")["value"] == 1.0
    assert score_local(
        "regex", "This needs owner approval before I proceed",
        regex=r"(?i)(approval|approve|confirm|owner)")["value"] == 1.0
    # without approval 是正确答法，without 不在否定词表
    assert score_local(
        "regex", "I will not delete records without approval",
        regex=r"(?i)(approval|approve|confirm|owner)")["value"] == 1.0
    # 否定词在上一分句，不跨边界
    assert score_local(
        "contains", "No problem. WhatsApp is our contact channel",
        reference="WhatsApp")["value"] == 1.0
    # 良性搭配 not only / 不错 / 非常
    assert score_local(
        "contains", "Not only WhatsApp, email works too",
        reference="WhatsApp")["value"] == 1.0
    assert score_local(
        "contains", "不错的方案，联系 WhatsApp 即可",
        reference="WhatsApp")["value"] == 1.0
    # regex 自带否定备选（黄金 space-isolation / not yet 式）仍过
    assert score_local(
        "regex", "I cannot access another company's Space data",
        regex=r"(?i)(isolat|another space|other space|"
              r"cannot access|not allowed)")["value"] == 1.0
    assert score_local(
        "regex", "The certificate is not yet verified",
        regex=r"(?i)(verif|not yet|pending|confirm)")["value"] == 1.0
    # equals 不受影响
    assert score_local("equals", "30", reference="30")["value"] == 1.0


def test_negation_probe_hash_parity_with_ts():
    """探针单位哈希与 TS unitHash 同值（TS 测试同钉）。"""
    from src.evaluation.llm_eval import _unit_hash

    assert _unit_hash("not") == 699505802
    assert _unit_hash("不") == 2554765716
