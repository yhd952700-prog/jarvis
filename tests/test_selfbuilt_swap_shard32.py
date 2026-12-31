"""shard32 guard: orphan crawl_value judgement deleted, not revived.

The Firecrawl/Crawl4AI audit crawl-scope judgement had zero
production callers (git grep integration: only its two dated audit
tests outside the module itself). Real fetching stays behind
egress/net_guard and approval gates, not an uncalled judgement.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_crawl_value_deleted():
    assert not (ROOT / "src/common/crawl_value.py").exists()


def test_no_production_reference():
    hits = []
    for base in ("src", "scripts", "sidecar", "packaging", "installer"):
        root = ROOT / base
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if path.is_file() and path.suffix in (".py", ".ts", ".js"):
                if "crawl_value" in path.read_text(errors="ignore"):
                    hits.append(str(path.relative_to(ROOT)))
    assert hits == []
