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

import importlib.util
from importlib import metadata
from typing import Any, Dict, Optional

__all__ = ["PINNED_VERSION", "PRESET_ARGS", "crawl4ai_status"]

PINNED_VERSION = "0.9.7"

PRESET_ARGS = (
    "pip",
    "install",
    f"crawl4ai=={PINNED_VERSION}",
)


def _installed_version() -> Optional[str]:
    if importlib.util.find_spec("crawl4ai") is None:
        return None
    try:
        return metadata.version("crawl4ai")
    except metadata.PackageNotFoundError:
        return None


def crawl4ai_status() -> Dict[str, Any]:
    version = _installed_version()
    return {
        "provider": "crawl4ai",
        "pinned_version": PINNED_VERSION,
        "licence": "Apache-2.0",
        "installed": version is not None,
        "installed_version": version,
        "preset_args": list(PRESET_ARGS),
        "bundled": False,
        "runs_crawl": False,
        "note": "status only; dev-time crawl preset pinned, "
                "not bundled, running a crawl needs Hughes "
                "approval and own/authorised targets only",
    }
