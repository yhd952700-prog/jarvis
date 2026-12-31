"""Backend A11 guard: three-param Any faces fail closed on evil
subclasses (membership/isinstance evaluated before exact-type let
hooks crash judgement); benign exact values retained."""
from enum import Enum

import pytest

from src.common.billing_value import reconcile_metering_savings
from src.common.browser_value import judged_browser_task_outcome
from src.common.chat_connect_value import evaluate_reply
from src.common.eval_value import aggregator_entry
from src.common.expiry_value import expires_at_within_or_none
from src.common.github_value import choice, names, nested_text
from src.common.gitlab_value import gitlab_choice_or_raise
from src.common.graph_value import judged_impact_query
from src.common.ingest_value import judged_document_ingest
from src.common.login_value import login_event_or_empty
from src.common.monitor_value import enum_or
from src.common.pagerduty_value import (
    pagerduty_choice_or_raise, pagerduty_choice_value)
from src.common.planner_value import plan_payload_tasks_or_none
from src.common.quality_value import identity_text
from src.common.quit_value import label_config_quietly
from src.common.radar_value import outcome_code
from src.common.rbac_value import abac_compare, condition_holds
from src.common.render_value import pdf_verdict_or_none
from src.common.salesforce_value import sf_post_payload_or_raise


class EvilStr(str):
    def _boom(self, *a, **k):
        raise RuntimeError("evil")
    __eq__ = _boom
    __bool__ = _boom
    __hash__ = _boom
    __len__ = _boom
    lower = _boom
    strip = _boom


class EvilDict(dict):
    def _boom(self, *a, **k):
        raise RuntimeError("evil")
    get = _boom
    __iter__ = _boom
    __len__ = _boom
    __bool__ = _boom
    __contains__ = _boom


class _Severity(Enum):
    HIGH = "high"


def test_evil_three_param_faces_fail_closed():
    e, d = EvilStr("x"), EvilDict(x=1)
    assert reconcile_metering_savings(e, 1.0, 2.0)[1] == "unknown_price"
    assert judged_browser_task_outcome(None, [], e) is None
    assert evaluate_reply(e, [], False) == ("hold", "")
    with pytest.raises(ValueError):
        aggregator_entry(e, 1.0, {})
    with pytest.raises(TypeError):
        aggregator_entry("m", 1.0, d)
    assert expires_at_within_or_none(e, 900, 200) is None
    with pytest.raises(ValueError):
        choice("a", e, "what")
    assert nested_text({"k": {"f": "v"}}, e, "f") == ""
    assert names({"k": []}, "k", e) == []
    with pytest.raises(ValueError):
        gitlab_choice_or_raise("a", e, "what")
    assert judged_impact_query(e, 2, "fresh") is None
    assert judged_impact_query("both", 2, e) is None
    assert judged_document_ingest(e, "a" * 64, None) is None
    assert login_event_or_empty(e, "s3cret-pass", "tok")["principal"] == ""
    assert enum_or("high", d, None) is None
    with pytest.raises(ValueError):
        pagerduty_choice_or_raise("a", e, "what")
    assert pagerduty_choice_value("a", e, "dflt") == "dflt"
    assert plan_payload_tasks_or_none({"tasks": [1]}, d, "s1") is None
    label_config_quietly(d, "k", "t")
    assert outcome_code(d, "k", range(5)) is None
    assert condition_holds(e, "eq", "x") is False
    assert condition_holds(5, e, 3) is False
    assert abac_compare(5, e, 3) is False
    assert abac_compare(e, "gt", 3) is False
    assert pdf_verdict_or_none(e, {}, {"action": "proceed"}) is None
    with pytest.raises(ValueError):
        sf_post_payload_or_raise("001ABC123456789", "hi", e)
    assert identity_text(e) == ""


def test_benign_exact_values_retained():
    assert reconcile_metering_savings(False, 1.0, 2.0) == (1.0, "priced")
    assert judged_browser_task_outcome(None, [], "passed") == "validated"
    assert evaluate_reply("hello", [], False) == ("hold", "")
    assert aggregator_entry("m", 1.0, {}) == ("m", 1.0, {})
    assert expires_at_within_or_none(1000, 900, 200) == 1000.0
    assert choice("a", ["a", "b"], "what") == "a"
    assert nested_text({"k": {"f": "v"}}, "k", "f") == "v"
    assert gitlab_choice_or_raise("a", ("a",), "what") == "a"
    assert judged_impact_query("both", 2, "fresh") == "run_impact_query"
    assert judged_document_ingest("doc", "a" * 64, None) == "ingest_new"
    assert login_event_or_empty(
        "alice", "s3cret-pass", "tok123")["principal"] == "alice"
    assert enum_or("high", _Severity, None) is _Severity.HIGH
    assert pagerduty_choice_or_raise("a", ["a"], "what") == "a"
    assert pagerduty_choice_value("a", ["a"], "dflt") == "a"
    assert plan_payload_tasks_or_none({"tasks": [1]}, ["space_id"], "s1") == [1]
    assert outcome_code({"k": 2}, "k", range(5)) == 2
    assert condition_holds(5, "gt", 3) is True
    assert abac_compare(5, "gt", 3) is True
    assert pdf_verdict_or_none(
        "scale_gate", {}, {"action": "proceed"}) == {"action": "proceed"}
    assert sf_post_payload_or_raise(
        "001ABC123456789", "hi", "news")["subjectId"] == "001ABC123456789"
    assert identity_text(" alice ") == "alice"
