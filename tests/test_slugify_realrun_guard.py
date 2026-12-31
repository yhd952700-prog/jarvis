"""Guard: slug_text delegates to real python-slugify (MIT), fail-closed."""
import pytest

pytest.importorskip("slugify")

from src.common.slug_text import slug_text


def test_slug_real_library():
    assert slug_text("Héllo Wörld! 我的 文件 2026") == "hello-world-wo-de-wen-jian-2026"
    assert slug_text("  --Already--Slug-- ") == "already-slug"


def test_slug_garbage_none():
    assert slug_text("") is None
    assert slug_text("!!!") is None
    assert slug_text(None) is None
    assert slug_text(42) is None
