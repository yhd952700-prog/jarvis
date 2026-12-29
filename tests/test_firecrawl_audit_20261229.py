"""Firecrawl audit guard: crawl scope judgement sole authority.

Design learned from Firecrawl (AGPL-3.0 core, design only, no code
copied): crawl is bounded by seed host, depth and page limit, and
external links are opt-in. Jarvis had no crawl-scope authority, so a
crawler could wander off-host or past its budget on garbage input.
"""
from src.common.crawl_value import (
    crawl_budget_or_none,
    crawl_url_may_visit,
    judged_crawl_url,
)

SEED = "https://example.com/docs/"


def test_same_host_within_depth_allowed():
    assert judged_crawl_url(SEED, "https://example.com/docs/a", 1, 3) == (
        "https://example.com/docs/a"
    )
    assert crawl_url_may_visit(SEED, "/docs/b#frag", 2, 3) is True


def test_external_and_subdomain_refused_by_default():
    assert judged_crawl_url(SEED, "https://other.com/docs/a", 1, 3) is None
    assert judged_crawl_url(SEED, "https://sub.example.com/a", 1, 3) is None
    assert judged_crawl_url(
        SEED, "https://sub.example.com/a", 1, 3, allow_subdomains=True
    ) == "https://sub.example.com/a"
    # suffix trick is not a subdomain
    assert judged_crawl_url(
        SEED, "https://badexample.com/a", 1, 3, allow_subdomains=True
    ) is None
    assert judged_crawl_url(
        SEED, "https://example.com.evil.com/a", 1, 3, allow_subdomains=True
    ) is None


def test_depth_and_garbage_refused():
    assert judged_crawl_url(SEED, "https://example.com/a", 4, 3) is None
    assert judged_crawl_url(SEED, "https://example.com/a", True, 3) is None
    assert judged_crawl_url(SEED, "https://example.com/a", "1", 3) is None
    assert judged_crawl_url(SEED, "javascript:alert(1)", 1, 3) is None
    assert judged_crawl_url(SEED, "https://user:pass@example.com/a", 1, 3) is None
    assert judged_crawl_url("not a url", "https://example.com/a", 1, 3) is None
    assert judged_crawl_url(SEED, None, 1, 3) is None
    assert judged_crawl_url(SEED, "https://example.com/a", 1, 3,
                             allow_subdomains="yes") is None


def test_budget_bounded_exact_int():
    assert crawl_budget_or_none(100) == 100
    assert crawl_budget_or_none(0) is None
    assert crawl_budget_or_none(10001) is None
    assert crawl_budget_or_none(True) is None
    assert crawl_budget_or_none("100") is None
    assert crawl_budget_or_none(None) is None
