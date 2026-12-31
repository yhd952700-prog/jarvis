"""Understand Anything audit guard: codebase graph build admission."""
from src.common.graph_value import (
    codebase_graph_may_build,
    judged_codebase_graph_build,
)

GOOD = dict(
    space="jarvis",
    scope_approved=True,
    secrets_excluded=True,
    llm_egress_approved=True,
    spend_cap_usd=5,
    deterministic_extraction=True,
    summaries_labelled=True,
    node_count=1000,
    publish_approved=False,
    publishing=False,
)


def build(**over):
    kw = dict(GOOD)
    kw.update(over)
    return judged_codebase_graph_build(**kw)


def test_good_build_runs():
    assert build() == "build_codebase_graph"
    assert codebase_graph_may_build(**GOOD) is True


def test_scope_and_secrets_required():
    assert build(space="*") == "refuse_wildcard_space"
    assert build(space="") is None
    assert build(scope_approved=False) == "refuse_scope_not_approved"
    assert build(secrets_excluded=False) == "refuse_secrets_in_scope"


def test_llm_egress_and_spend_bounded():
    assert build(llm_egress_approved=False) == "refuse_llm_egress"
    assert build(spend_cap_usd=0) == "refuse_spend_unbounded"
    assert build(spend_cap_usd=10000) == "refuse_spend_unbounded"
    assert build(spend_cap_usd=True) is None


def test_extraction_honesty_and_bounds():
    assert build(deterministic_extraction=False) == \
        "refuse_no_deterministic_extraction"
    assert build(summaries_labelled=False) == \
        "refuse_unlabelled_summaries"
    assert build(node_count=0) == "refuse_node_unbounded"
    assert build(node_count=1000000) == "refuse_node_unbounded"
    assert build(node_count=100000) == "build_codebase_graph"


def test_publish_needs_approval_and_garbage_none():
    assert build(publishing=True) == "refuse_publish_not_approved"
    assert build(publishing=True, publish_approved=True) == \
        "build_codebase_graph"
    assert build(space=None) is None
    assert build(scope_approved=1) is None
    assert build(node_count="1000") is None
    assert codebase_graph_may_build(**{**GOOD, "space": None}) is False
