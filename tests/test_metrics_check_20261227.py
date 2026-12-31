"""metrics-check guards (20261227 residual): garbage rows/text/counters
never ride, crash, or fake a score. Prior batch (observability +
reliability metrics) not redone."""
import math

import pytest

from src.common.metrics_registry import _assignee_id, compute_metrics
from src.evaluation.metrics import (
    MetricCategory,
    MetricResult,
    bias_score,
    bleu_score,
    harmful_content_detection,
    meteor_score,
    rouge_l,
    toxicity_score,
)
from src.gateway import metrics_counters as mc


def test_assignee_container_id_never_rides():
    assert _assignee_id({"assignee": {"id": {"token": "mc-secret"}}}) == "unassigned"
    assert _assignee_id({"assignee": {"id": ["x"]}}) == "unassigned"
    assert _assignee_id({"assignee": {"id": "bot-a"}}) == "bot-a"
    assert _assignee_id("garbage") == "unassigned"


def test_compute_metrics_garbage_containers_fail_closed():
    for tasks, events in [("abc", []), ({"a": 1}, []), (None, []),
                          ([], "abc"), ([], {"a": 1}), ([], None)]:
        with pytest.raises(ValueError):
            compute_metrics(tasks, events)


def test_counters_tampered_globals_never_crash_snapshot():
    mc.reset_metrics_counters()
    mc._approval_approved = "5"
    mc._approval_rejected = {"token": "mc-secret"}
    mc._rate_limit_triggered = float("nan")
    assert mc.approval_decision_counts() == {
        "approved": 0, "rejected": 0, "total_decided": 0}
    assert mc.rate_limit_triggered_total() == 0
    mc.note_approval_decision("approved")
    mc.note_rate_limit_trigger()
    assert mc.approval_decision_counts()["approved"] == 1
    assert mc.rate_limit_triggered_total() == 1
    mc.reset_metrics_counters()


def test_text_metrics_garbage_reads_empty_never_crashes():
    assert bleu_score({"token": "mc-secret"}, "hi there") == 0.0
    assert bleu_score("hi there", None) == 0.0
    assert rouge_l(None, "hi") == {"precision": 0.0, "recall": 0.0, "f1": 0.0}
    assert meteor_score(None, "hi") == 0.0
    assert toxicity_score({"x": 1}) == 0.0
    assert harmful_content_detection(None)["is_harmful"] is False


def test_bias_groups_garbage_never_char_splits_or_crashes():
    assert bias_score("men women men", groups="men") == 0.0
    assert bias_score("men women men", groups=[{"t": 1}, "men", "women"]) >= 0.0
    assert bias_score("men women", groups=123) == 0.0
    assert bias_score(None, groups=["men"]) == 0.0


def test_metric_result_garbage_fields_judged_repr_safe():
    result = MetricResult({"token": "mc-secret"}, "not-a-category", "x",
                          confidence=float("nan"), details=["x"],
                          sample_size="3", metadata=None)
    text = repr(result)
    assert "mc-secret" not in text
    assert math.isfinite(result.value)
    assert result.sample_size == 0
    assert result.details == {} and result.metadata == {}
    ok = MetricResult("acc", MetricCategory.CLASSIFICATION, 0.5,
                      sample_size=4)
    assert repr(ok) == "MetricResult(acc=0.5000, n=4)"
