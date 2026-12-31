from src.common.agent_value import judged_code_review_run, code_review_may_run

GOOD = dict(space_id="jarvis", mode="native",
            deterministic_file_selection=True, coverage_complete=True,
            rules_registered=True, repo_rules_trusted=False,
            line_anchored=True, reflection_checked=True,
            secrets_excluded=True, llm_egress_approved=True,
            spend_cap_usd=5, files_count=20)


def test_good_runs():
    assert judged_code_review_run(**GOOD) == "run"
    assert code_review_may_run(**GOOD)


def test_coverage_and_selection():
    assert judged_code_review_run(**{**GOOD, "deterministic_file_selection": False}) == "refuse_llm_file_selection"
    assert judged_code_review_run(**{**GOOD, "coverage_complete": False}) == "refuse_incomplete_coverage"
    assert judged_code_review_run(**{**GOOD, "rules_registered": False}) == "refuse_unregistered_rules"
    assert judged_code_review_run(**{**GOOD, "repo_rules_trusted": True}) == "refuse_repo_rules_trusted"


def test_position_and_secrets():
    assert judged_code_review_run(**{**GOOD, "line_anchored": False}) == "refuse_position_drift"
    assert judged_code_review_run(**{**GOOD, "reflection_checked": False}) == "refuse_unreflected_comments"
    assert judged_code_review_run(**{**GOOD, "secrets_excluded": False}) == "refuse_secrets_in_diff"


def test_egress_and_bounds():
    assert judged_code_review_run(**{**GOOD, "llm_egress_approved": False}) == "refuse_llm_egress_unapproved"
    assert judged_code_review_run(**{**GOOD, "mode": "delegation", "llm_egress_approved": False}) == "run"
    assert judged_code_review_run(**{**GOOD, "files_count": 500}) == "run"
    assert judged_code_review_run(**{**GOOD, "files_count": 501}) == "refuse_unbounded"
    assert judged_code_review_run(**{**GOOD, "spend_cap_usd": 0}) == "refuse_spend_unbounded"
    assert judged_code_review_run(**{**GOOD, "space_id": "*"}) == "refuse_wildcard_space"


def test_garbage_none():
    assert judged_code_review_run(**{**GOOD, "mode": "bogus"}) is None
    assert judged_code_review_run(**{**GOOD, "files_count": True}) is None
    assert judged_code_review_run(**{**GOOD, "spend_cap_usd": "5"}) is None
    assert not code_review_may_run(**{**GOOD, "coverage_complete": 1})
