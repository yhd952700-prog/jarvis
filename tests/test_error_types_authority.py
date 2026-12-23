"""error_types single authority: gateway must import (2026-12-23 defect)."""
import pathlib

from src.common.error_types import ProviderEmptyResponseError, ProviderError


def test_provider_error_fields():
    e = ProviderError("x", provider="p", error_code="EMPTY_EMBEDDING", severity="high")
    assert (e.provider, e.error_code, e.severity) == ("p", "EMPTY_EMBEDDING", "high")


def test_empty_response_is_provider_error():
    e = ProviderEmptyResponseError("deepseek", detail="blank")
    assert isinstance(e, ProviderError) and e.error_code == "EMPTY_RESPONSE"


def test_no_bare_error_types_imports():
    root = pathlib.Path(__file__).resolve().parents[1] / "src"
    bad = [str(p) for p in root.rglob("*.py")
           if "from error_types import" in p.read_text(errors="ignore")]
    assert bad == []
