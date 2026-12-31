"""Repay item 4 next3: deprecated prompt_cache face truly deleted.

src/model_gateway/prompt_cache.py (1207 lines) admitted deprecated /
unwired since S3-5; vendor prompt caching authority is
src/ai/providers.py (cache_control / prompt_cache_key). Zero imports
and zero test references measured 2026-12-30. Legacy
/v1/spaces|team|employees still have live callers, not touched.
"""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_prompt_cache_file_gone():
    assert not (ROOT / "src/model_gateway/prompt_cache.py").exists()


def test_prompt_cache_not_importable():
    assert importlib.util.find_spec("src.model_gateway.prompt_cache") is None


def test_no_runtime_references():
    hits = []
    for base in ("src", "scripts"):
        for p in (ROOT / base).rglob("*.py"):
            t = p.read_text(encoding="utf-8", errors="ignore")
            if "model_gateway.prompt_cache" in t or "model_gateway import prompt_cache" in t:
                hits.append(str(p.relative_to(ROOT)))
    assert hits == []


def test_vendor_cache_authority_still_present():
    t = (ROOT / "src/ai/providers.py").read_text(encoding="utf-8", errors="ignore")
    assert "prompt_cache_key" in t
