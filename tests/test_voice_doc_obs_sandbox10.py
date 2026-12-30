"""Crawl4AI status entry guard, Hughes 2026-12-30 batch 10."""
import sys

from src.common.crawl4ai_status import (
    PINNED_VERSION, PRESET_ARGS, crawl4ai_status)


def test_crawl4ai_status_shape_pinned_no_crawl():
    out = crawl4ai_status()
    assert out["provider"] == "crawl4ai"
    assert out["pinned_version"] == PINNED_VERSION == "0.9.7"
    assert out["licence"] == "Apache-2.0"
    assert f"crawl4ai=={PINNED_VERSION}" in PRESET_ARGS
    assert out["runs_crawl"] is False
    assert out["bundled"] is False
    assert isinstance(out["installed"], bool)
    assert "crawl4ai" not in sys.modules


def test_crawl4ai_status_note_honest_dev_only():
    out = crawl4ai_status()
    assert "approval" in out["note"]
    assert "not bundled" in out["note"]
