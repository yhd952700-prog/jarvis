"""Model failure description: TS sole authority (dual132 A)."""
from __future__ import annotations

import pytest

from src.ai.llm_support import _retry_advice, describe_model_failure
from src.dual_engine import model_failure as contract


def test_contract_methods_and_envelope():
    assert frozenset({"describe", "retry_advice"}) == contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp ") == "sp"


def test_describe_priority_order():
    # quota beats key/timeout/rate/config markers all present
    assert describe_model_failure(
        "insufficient quota 401 timeout 429 not configured")[0] == "额度不足"
    assert describe_model_failure(
        "401 unauthorized timeout 429")[0] == "密钥无效"
    assert describe_model_failure("timeout 429 rate limit")[0] == "调用超时"
    assert describe_model_failure(
        "429 too many requests not configured")[0] == "请求被限流"
    assert describe_model_failure("mockprovider 未配置") == (
        "模型未配置",
        "请先到「设置 → 模型与 Key」配置并启用一个真实模型。")
    assert describe_model_failure("余额不足，请充值")[0] == "额度不足"
    assert describe_model_failure("鉴权失败")[0] == "密钥无效"
    assert describe_model_failure("请求超时，未返回")[0] == "调用超时"
    assert describe_model_failure("触发限流")[0] == "请求被限流"


def test_describe_unknown_and_empty():
    unknown = ("原因未知", "请检查模型配置与网络后重试，或补充更明确的需求。")
    assert describe_model_failure("something else entirely") == unknown
    assert describe_model_failure("") == unknown
    assert describe_model_failure(None) == unknown
    assert describe_model_failure(RuntimeError("boom")) == unknown


def test_retry_advice_transient_vs_fix_first():
    transient = "这类错误通常是临时故障，建议直接重试失败的任务。"
    fix_first = "这类错误需要先修正配置或目标描述，直接重试大概率仍会失败。"
    assert _retry_advice([{"error": "read timeout"}]) == transient
    assert _retry_advice([{"error": "429 rate limit"}]) == transient
    assert _retry_advice([{"error": "空内容"}]) == transient
    assert _retry_advice([{"error": "invalid api key"}]) == fix_first
    assert _retry_advice([]) == fix_first
    assert _retry_advice([{"error": None}, {}]) == fix_first


def test_core_unavailable_fails_closed(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(RuntimeError):
        describe_model_failure("insufficient quota")
    with pytest.raises(RuntimeError):
        _retry_advice([{"error": "timeout"}])
