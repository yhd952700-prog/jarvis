"""Scrapling status single exit (OSS face 7, 2026-12-31).

Scrapling 0.5.4 (BSD-3-Clause, D4Vinci/Karim Shoair) won the
browser-crawl face over Crawl4AI by whole-package fit: official
Fetcher + adaptive Selector relocation replaces the deleted
self-built judged_element_relocation verdict; Crawl4AI 0.9.7
(54 deps incl. unclecode-litellm + its own Playwright stack)
would be a second browser authority bypassing the approval /
egress guards and duplicates Trafilatura/MarkItDown markdown.
This exit only reports status: it never imports scrapling,
never fetches, never echoes credentials. Real crawls run only
on Hughes-approved own/authorised targets behind existing
egress/approval gates; stealth/anti-bot fetchers stay off.
"""
from __future__ import annotations

from typing import Any

from src.common.policy_value import installed_version_or_none, preset_status

__all__ = ["PINNED_VERSION", "PRESET_ARGS", "scrapling_status"]

PINNED_VERSION = "0.5.4"

PRESET_ARGS = (
    "pip",
    "install",
    f"scrapling[fetchers]=={PINNED_VERSION}",
)


def _installed_version() -> str | None:
    return installed_version_or_none("scrapling", "scrapling")


def scrapling_status() -> dict[str, Any]:
    return preset_status(
        'scrapling', PINNED_VERSION, 'BSD-3-Clause',
        _installed_version(), PRESET_ARGS,
        'runs_crawl',
        'status only; pinned preset, not bundled, running a crawl '
        'needs Hughes approval and own/authorised targets only, '
        'stealth fetchers off')
