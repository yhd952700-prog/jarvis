"""Crawl scope judgement sole authority.

Design learned from Firecrawl (core AGPL-3.0, design only, no code
copied; audit 2026-12-29): a crawl is bounded by its seed host, a
maximum depth and a page budget, and leaving the seed host (external
links, subdomains) is opt-in, never the default. Jarvis had no
crawl-scope authority: nothing judged whether a discovered URL was
still inside the crawl the owner approved.

Judgement only, no fetching: fetching stays behind egress/net_guard
and approval gates. Garbage never widens scope: non-exact depth,
budget or opt-in values refuse instead of defaulting open.

Extraction strategy judgement (design learned from Crawl4AI,
Apache-2.0 + added attribution requirement, design only, no code
copied; audit 2026-12-29): deterministic CSS/XPath/regex extraction
needs no model, while LLM extraction sends page content to a model,
so it requires exact owner opt-in, a bounded schema and an
explicitly chosen model. Garbage never defaults to LLM and a failed
deterministic rule never silently escalates to a model.
"""
from __future__ import annotations

from typing import Any, Optional
from urllib.parse import urljoin, urlsplit, urlunsplit

__all__ = [
    "MAX_CRAWL_BUDGET",
    "MAX_CRAWL_DEPTH",
    "crawl_budget_or_none",
    "crawl_url_may_visit",
    "extraction_may_run",
    "judged_crawl_url",
    "judged_extraction_strategy",
]

MAX_CRAWL_BUDGET = 10000
MAX_CRAWL_DEPTH = 10
MAX_EXTRACTION_RULE_CHARS = 4096
MAX_EXTRACTION_SCHEMA_FIELDS = 64
_DETERMINISTIC_STRATEGIES = ("css", "xpath", "regex")


def _exact_int(value: Any) -> Optional[int]:
    if type(value) is not int:
        return None
    return value


def crawl_budget_or_none(value: Any) -> Optional[int]:
    """Page budget: exact int within bounds, else None (no crawl)."""
    budget = _exact_int(value)
    if budget is None or not 1 <= budget <= MAX_CRAWL_BUDGET:
        return None
    return budget


def _host_or_none(url: Any) -> Optional[str]:
    if type(url) is not str or not url or url != url.strip():
        return None
    try:
        parts = urlsplit(url)
    except ValueError:
        return None
    if parts.scheme not in ("http", "https"):
        return None
    if parts.username or parts.password:
        return None
    host = parts.hostname
    if not host:
        return None
    return host.lower()


def judged_crawl_url(
    seed: Any,
    candidate: Any,
    depth: Any,
    max_depth: Any,
    allow_subdomains: Any = False,
) -> Optional[str]:
    """Normalized URL if inside crawl scope, else None.

    Same host as the seed; subdomains only on exact True opt-in and
    only true subdomains (suffix lookalikes refuse). Depth must be an
    exact int within the exact-int cap. Relative candidates resolve
    against the seed. Fragments never identify a new page.
    """
    if allow_subdomains not in (True, False):
        return None
    depth_i = _exact_int(depth)
    cap_i = _exact_int(max_depth)
    if depth_i is None or cap_i is None:
        return None
    if not 0 <= depth_i <= cap_i <= MAX_CRAWL_DEPTH:
        return None
    seed_host = _host_or_none(seed)
    if seed_host is None or type(candidate) is not str or not candidate:
        return None
    if candidate != candidate.strip():
        return None
    try:
        absolute = urljoin(seed, candidate)
        parts = urlsplit(absolute)
    except ValueError:
        return None
    host = _host_or_none(absolute)
    if host is None:
        return None
    if host != seed_host:
        if not allow_subdomains or not host.endswith("." + seed_host):
            return None
    return urlunsplit((parts.scheme, parts.netloc, parts.path or "/",
                       parts.query, ""))


def crawl_url_may_visit(
    seed: Any,
    candidate: Any,
    depth: Any,
    max_depth: Any,
    allow_subdomains: Any = False,
) -> bool:
    return judged_crawl_url(
        seed, candidate, depth, max_depth, allow_subdomains
    ) is not None


def judged_extraction_strategy(
    strategy: Any,
    rule: Any,
    llm_opt_in: Any = False,
    model: Any = None,
) -> Optional[str]:
    """Strategy name if extraction may run exactly as named, else None.

    Deterministic strategies need a bounded non-empty text rule.
    LLM extraction needs exact True opt-in (page content leaves for a
    model), a bounded non-empty schema of text field types, and an
    explicitly chosen model name; there is no default model and no
    silent escalation from deterministic to LLM.
    """
    if strategy in _DETERMINISTIC_STRATEGIES:
        if type(rule) is not str or not rule.strip():
            return None
        if len(rule) > MAX_EXTRACTION_RULE_CHARS:
            return None
        return strategy
    if strategy != "llm":
        return None
    if llm_opt_in is not True:
        return None
    if type(model) is not str or not model.strip():
        return None
    if type(rule) is not dict or not rule:
        return None
    if len(rule) > MAX_EXTRACTION_SCHEMA_FIELDS:
        return None
    for field, field_type in rule.items():
        if type(field) is not str or not field.strip():
            return None
        if type(field_type) is not str or not field_type.strip():
            return None
    return "llm"


def extraction_may_run(
    strategy: Any,
    rule: Any,
    llm_opt_in: Any = False,
    model: Any = None,
) -> bool:
    return judged_extraction_strategy(
        strategy, rule, llm_opt_in, model
    ) is not None
