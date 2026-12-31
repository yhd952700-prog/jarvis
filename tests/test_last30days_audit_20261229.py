"""last30days-skill audit guard (queue 141, 2026-12-29).

Recent-signal research admission: engagement ranking is a
signal, never truth; browser cookies never read; external
re-ranking is outbound and needs owner approval.
"""
from src.common.research_value import (
    judged_recent_signal_research,
    recent_signal_research_may_run,
)

GOOD = dict(
    space_id="space-1",
    topic="agent skills",
    window_days=30,
    source_kinds=["reddit", "hackernews", "github", "polymarket"],
    ranking_basis="engagement_labelled",
    credential_mode="none",
    external_rerank_approved=False,
    citations_shown=True,
)


def test_good_run():
    assert judged_recent_signal_research(**GOOD) == "research"
    assert recent_signal_research_may_run(**GOOD) is True


def test_window_and_sources_bounded():
    assert judged_recent_signal_research(
        **{**GOOD, "window_days": 31}) == "refuse_window_not_recent"
    assert judged_recent_signal_research(
        **{**GOOD, "window_days": 0}) == "refuse_window_not_recent"
    assert judged_recent_signal_research(
        **{**GOOD, "source_kinds": []}) == "refuse_no_sources"
    assert judged_recent_signal_research(
        **{**GOOD, "source_kinds": ["reddit", "reddit"]}
    ) == "refuse_duplicate_source"
    assert judged_recent_signal_research(
        **{**GOOD, "source_kinds": ["darkweb"]}
    ) == "refuse_unregistered_source"


def test_engagement_is_not_truth():
    assert judged_recent_signal_research(
        **{**GOOD, "ranking_basis": "truth"}
    ) == "refuse_engagement_as_truth"
    assert judged_recent_signal_research(
        **{**GOOD, "citations_shown": False}
    ) == "refuse_citations_hidden"


def test_credentials_and_rerank():
    assert judged_recent_signal_research(
        **{**GOOD, "credential_mode": "browser_cookies"}
    ) == "refuse_browser_cookies"
    assert judged_recent_signal_research(
        **{**GOOD, "source_kinds": ["x"], "credential_mode": "none"}
    ) == "refuse_credentialed_source_unapproved"
    assert judged_recent_signal_research(
        **{**GOOD, "source_kinds": ["x"],
           "credential_mode": "owner_approved_api"}) == "research"
    assert judged_recent_signal_research(
        **{**GOOD, "external_rerank_approved": True}) == "research"


def test_garbage_none():
    assert judged_recent_signal_research(
        **{**GOOD, "window_days": True}) is None
    assert judged_recent_signal_research(
        **{**GOOD, "space_id": "*"}) == "refuse_wildcard_space"
    assert judged_recent_signal_research(
        **{**GOOD, "topic": "  "}) == "refuse_empty_topic"
    assert judged_recent_signal_research(
        **{**GOOD, "source_kinds": "reddit"}) is None
    assert judged_recent_signal_research(
        **{**GOOD, "citations_shown": 1}) is None
    assert recent_signal_research_may_run(
        **{**GOOD, "credential_mode": "browser_cookies"}) is False
