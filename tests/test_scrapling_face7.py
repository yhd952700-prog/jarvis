"""Face 7 guard: crawl face is official Scrapling whole package.

Scrapling 0.5.4 (BSD-3-Clause) chosen over Crawl4AI 0.9.7:
Crawl4AI carries 54 deps incl. unclecode-litellm and its own
Playwright stack (second browser authority bypassing approval /
egress guards) and duplicates Trafilatura/MarkItDown markdown.
Scrapling official Fetcher + adaptive Selector relocation
replaces the deleted self-built judged_element_relocation
verdict (zero production callers); stealth fetchers stay off,
crawls need Hughes approval on own/authorised targets.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_self_built_relocation_deleted():
    import src.common.browser_value as bv
    assert not hasattr(bv, "judged_element_relocation")
    assert not hasattr(bv, "relocated_element_may_use")


def test_status_pinned_no_fetch_no_import():
    from src.common.scrapling_status import PINNED_VERSION, PRESET_ARGS, scrapling_status
    out = scrapling_status()
    assert out["provider"] == "scrapling"
    assert out["pinned_version"] == PINNED_VERSION == "0.5.4"
    assert out["licence"] == "BSD-3-Clause"
    assert out["bundled"] is False
    assert out["runs_crawl"] is False
    assert "scrapling[fetchers]==0.5.4" in PRESET_ARGS
    assert "scrapling" not in sys.modules


def test_poc_official_usage_local_only():
    poc = (ROOT / "scripts/scrapling_crawl_poc.py").read_text()
    assert "from scrapling.fetchers import Fetcher" in poc
    assert "auto_save=True" in poc
    assert "adaptive=True" in poc
    assert "127.0.0.1" in poc
    assert "StealthyFetcher" not in poc
    assert "css_first" not in poc  # removed upstream v0.4 (QG P1)
    assert "impersonate=None" in poc
    assert "stealthy_headers=False" in poc
    assert "https://" not in poc


def test_entry_notice_registry_workflow_same_batch():
    gw = (ROOT / "src/gateway/text_tools_api.py").read_text()
    assert gw.count("scrapling-check") >= 4
    assert "Scrapling (scrapling 0.5.4, BSD-3-Clause" in (
        ROOT / "NOTICE.md").read_text()
    assert "name: scrapling" in (ROOT / "oss-registry.yaml").read_text()
    wf = (ROOT / ".github/workflows/tools-verify.yml").read_text()
    assert "scrapling_crawl_poc.py" in wf
    assert ("scrapling[fetchers]==0.5.4" in wf
            or "ci-scrapling-poc-requirements" in wf)


def test_loser_entry_deleted_audit_superseded():
    gw = (ROOT / "src/gateway/text_tools_api.py").read_text()
    assert "crawl4ai-check" not in gw
    assert not (ROOT / "src/common/crawl4ai_status.py").exists()
    audit = (ROOT / "docs/CRAWL4AI-AUDIT-20261229.md").read_text()
    assert "SUPERSEDED 2026-12-31" in audit
    assert "face-7 loser" in (ROOT / "oss-registry.yaml").read_text()
