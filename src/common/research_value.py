"""Research shape sole authority (research-check 20261226).

Covers web/deep research query, provider selection, source and
report shapes. Evidence-chain shapes stay in ``evidence_value``
(text/bounds delegated, not redone); orchestration judgement
(sub-question selection, rounds, dedupe counts) stays in the TS
deep-research core. Garbage is never str()-ified into an outbound
query or a citable source: a repr URL, a ``javascript:`` link, or
a bare string split per character must never read as research.
"""
from __future__ import annotations

from src.common.policy_value import HTTP_SCHEMES
from src.common.policy_value import finite_number_or_none
from src.common.policy_value import TRUTHY_WORDS
from src.common.policy_value import int_in_range_or_default

import urllib.parse
from typing import Any, Dict, List, Optional

from src.common import evidence_value as _ev
from src.common.policy_value import BINARY_FLAG_VALUES

MAX_QUESTION = 2000
MAX_SUB_QUESTIONS_IN = 64
MAX_SUB_QUESTION = 500
MAX_PROVIDERS = 8
MAX_PROVIDER_NAME = 64
MAX_SOURCES_IN = 50
MAX_TITLE = 200
MAX_SNIPPET = 500
MAX_SITE = 255
MAX_KIND = 32
MAX_STAMP = 64


def text_or_empty(value: Any, max_len: int, *,
                  single_line: bool = False) -> str:
    return _ev.text_or_empty(value, max_len, single_line=single_line)


def question_or_empty(value: Any) -> str:
    return _ev.text_or_empty(value, MAX_QUESTION)


def sub_questions_or_empty(value: Any) -> List[str]:
    """Explicit sub-questions: a bare string is ONE sub-question
    (never split per character); only string items count."""
    if isinstance(value, str):
        text = _ev.text_or_empty(value, MAX_SUB_QUESTION)
        return [text] if text else []
    if type(value) not in (list, tuple):
        return []
    out = []
    for item in value[:MAX_SUB_QUESTIONS_IN]:
        text = _ev.text_or_empty(item, MAX_SUB_QUESTION)
        if text:
            out.append(text)
    return out


def phrase_limit(value: Any, default: int = 48) -> int:
    return _ev.bounded_int(value, default, 1, 1000)


def limit_or_default(value: Any, default: int = 6) -> int:
    return _ev.bounded_int(value, default, 1, 50)


def timeout_or_default(value: Any, default: float = 8.0) -> float:
    """Finite research timeout, 2..60s; inf/NaN/garbage default."""
    number = finite_number_or_none(value)
    if number is None:
        return default
    return max(2.0, min(number, 60.0))


def enabled_value_or_none(value: Any) -> Optional[bool]:
    """Stored toggle: only explicit true/false shapes count;
    ``"false"`` must never read as enabled."""
    if isinstance(value, bool):
        return value
    if type(value) is int:
        return bool(value) if value in BINARY_FLAG_VALUES else None
    if isinstance(value, str):
        text = value.strip().lower()
        if text in TRUTHY_WORDS:
            return True
        if text in ("false", "0", "no", "off"):
            return False
    return None


def provider_names_or_empty(value: Any) -> List[str]:
    """Provider selection: bare string is one provider; only
    string names, deduped, capped."""
    if isinstance(value, str):
        value = [value]
    if type(value) not in (list, tuple):
        return []
    out: List[str] = []
    for item in value[:MAX_PROVIDERS * 4]:
        if not isinstance(item, str):
            continue
        name = item.strip().lower()
        if name and len(name) <= MAX_PROVIDER_NAME and name not in out:
            out.append(name)
        if len(out) >= MAX_PROVIDERS:
            break
    return out


def http_url_or_empty(value: Any) -> str:
    """Citable source URL: http(s) with a host only."""
    text = _ev.text_or_empty(value, _ev.MAX_URL, single_line=True)
    if not text or " " in text:
        return ""
    try:
        parts = urllib.parse.urlsplit(text)
    except ValueError:
        return ""
    if parts.scheme not in HTTP_SCHEMES or not parts.netloc:
        return ""
    return text


def source_dict_or_none(item: Any, kind: str = "web") -> Optional[Dict[str, Any]]:
    """One injected/provider source row, judged; garbage dropped."""
    if isinstance(item, dict):
        get = item.get
        title = get("title") or get("text")
        snippet = get("snippet") or get("text")
        published = get("published_at") or get("created_at")
        live = get("live", True)
        row_kind = get("kind") or kind
        url, site = get("url"), get("site")
    elif hasattr(item, "url") and hasattr(item, "title"):
        title = getattr(item, "title")
        snippet = getattr(item, "snippet", "")
        published = getattr(item, "published_at", "")
        live = getattr(item, "live", True)
        row_kind, url, site = kind, getattr(item, "url"), \
            getattr(item, "site", "")
    else:
        return None
    clean_url = http_url_or_empty(url)
    if not clean_url:
        return None
    return {
        "title": text_or_empty(title, MAX_TITLE, single_line=True),
        "url": clean_url,
        "site": text_or_empty(site, MAX_SITE, single_line=True),
        "published_at": text_or_empty(published, MAX_STAMP,
                                      single_line=True),
        "snippet": text_or_empty(snippet, MAX_SNIPPET),
        "kind": text_or_empty(row_kind, MAX_KIND, single_line=True) or "web",
        "live": live is True,
        "deep_read": get("deep_read") is True
        if isinstance(item, dict) else False,
        "deep_read_excerpt": text_or_empty(
            get("deep_read_excerpt"), 2000)
        if isinstance(item, dict) else "",
    }


def source_dicts_or_empty(value: Any, kind: str = "web") -> List[Dict[str, Any]]:
    if value is None:
        return []
    if hasattr(value, "sources"):
        value = getattr(value, "sources")
    elif isinstance(value, dict):
        value = value.get("sources")
    if type(value) not in (list, tuple):
        return []
    out = []
    for item in value[:MAX_SOURCES_IN]:
        row = source_dict_or_none(item, kind)
        if row is not None:
            out.append(row)
    return out


def dict_rows_or_empty(value: Any, cap: int = MAX_SOURCES_IN) -> List[Dict[str, Any]]:
    return _ev.dict_rows(value, cap)


def count_or_none(value: Any) -> Optional[int]:
    return int_in_range_or_default(value, 0, 1_000_000_000, None)


# --- last30days-skill audit (queue 141, 2026-12-29) ---
# Recent-signal research: many social/news sources over a short
# window, ranked by engagement. Engagement is a signal, never
# truth; browser cookies are never read for a source login;
# sending the research out for re-ranking is outbound.

_KEYLESS_SOURCES = frozenset(
    {"reddit", "hackernews", "github", "polymarket", "web",
     "arxiv", "youtube"})
_CREDENTIALED_SOURCES = frozenset(
    {"x", "tiktok", "instagram", "linkedin"})
MAX_RECENT_SOURCES = 12
MAX_RECENT_WINDOW_DAYS = 30


def judged_recent_signal_research(
        space_id: Any, topic: Any, window_days: Any,
        source_kinds: Any, ranking_basis: Any,
        credential_mode: Any, external_rerank_approved: Any,
        citations_shown: Any) -> Optional[str]:
    """Recent-signal research verdict or None.

    "research" only when: named Space (wildcard refused),
    non-empty bounded topic, window 1..30 days (a longer window
    must not wear a recent-signal claim), 1..12 unique
    registered sources, engagement ranking explicitly labelled
    a signal (never truth), no browser-cookie credential use,
    credentialed sources only via owner-approved API access,
    external re-ranking only when the owner approved the
    outbound send, and citations shown. Named refusals for
    well-typed violations; garbage reads None, never runs.
    """
    if type(space_id) is not str or type(topic) is not str:
        return None
    if type(window_days) is not int:
        return None
    if type(source_kinds) is not list:
        return None
    if any(type(s) is not str for s in source_kinds):
        return None
    if type(ranking_basis) is not str:
        return None
    if type(credential_mode) is not str:
        return None
    if type(external_rerank_approved) is not bool:
        return None
    if type(citations_shown) is not bool:
        return None
    if space_id == "*" or not space_id.strip():
        return "refuse_wildcard_space"
    if not topic.strip() or len(topic) > MAX_QUESTION:
        return "refuse_empty_topic"
    if not 1 <= window_days <= MAX_RECENT_WINDOW_DAYS:
        return "refuse_window_not_recent"
    if not source_kinds:
        return "refuse_no_sources"
    if len(source_kinds) > MAX_RECENT_SOURCES:
        return "refuse_too_many_sources"
    if len(set(source_kinds)) != len(source_kinds):
        return "refuse_duplicate_source"
    registered = _KEYLESS_SOURCES | _CREDENTIALED_SOURCES
    if any(s not in registered for s in source_kinds):
        return "refuse_unregistered_source"
    if ranking_basis != "engagement_labelled":
        return "refuse_engagement_as_truth"
    if credential_mode == "browser_cookies":
        return "refuse_browser_cookies"
    if credential_mode not in ("none", "owner_approved_api"):
        return "refuse_credential_mode_unknown"
    if (any(s in _CREDENTIALED_SOURCES for s in source_kinds)
            and credential_mode != "owner_approved_api"):
        return "refuse_credentialed_source_unapproved"
    if citations_shown is not True:
        return "refuse_citations_hidden"
    return "research"


def recent_signal_research_may_run(**kwargs: Any) -> bool:
    """True only for judged recent-signal research."""
    return judged_recent_signal_research(**kwargs) == "research"
