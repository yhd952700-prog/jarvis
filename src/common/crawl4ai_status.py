"""Crawl4AI status single exit (Hughes 2026-12-30 batch 10).

crawl4ai 0.9.7 (Apache-2.0, LICENSE read from the official PyPI
wheel; wheel 512,334 bytes, 54 declared dependencies incl.
unclecode-litellm and a Playwright browser stack) is the
LLM-friendly web crawler/scraper. It is a pinned dev preset, not
bundled or redistributed, and not a second runtime fetching
authority: the existing fetch/search exits stay sole authority
(Firecrawl stays AGPL-restricted, design only, never code). The
54-dependency tree conflicts with the locked set, so it is never
installed into the shipped environment; it only runs when Hughes
approves a crawl of his own/authorised targets. No telemetry code
was found in the shipped wheel's Python sources. This exit only
reports status via find_spec and package metadata: it never
imports crawl4ai (importing it would load the browser stack),
never crawls, never fetches a URL, and never echoes credentials.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from src.common.policy_value import installed_version_or_none, preset_status

__all__ = ["PINNED_VERSION", "PRESET_ARGS", "crawl4ai_status"]

PINNED_VERSION = "0.9.7"

PRESET_ARGS = (
    "pip",
    "install",
    f"crawl4ai=={PINNED_VERSION}",
)


def _installed_version() -> Optional[str]:
    return installed_version_or_none("crawl4ai", "crawl4ai")


def crawl4ai_status() -> Dict[str, Any]:
    return preset_status('crawl4ai', PINNED_VERSION, 'Apache-2.0',
                         _installed_version(), PRESET_ARGS,
                         'runs_crawl', 'status only; dev-time crawl preset pinned, not bundled, running a crawl needs Hughes approval and own/authorised targets only')
