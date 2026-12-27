"""text-check 20261227: text extraction verdict/result + html sanitize judging."""
from unittest import mock

import pytest

import src.ai.knowledge.text as T
from src.common import html_sanitize as H

S = {"api_key": "SECRET"}
GOOD = {"action": "delegated", "mime": "application/pdf",
        "supported": [".pdf", ".png"], "supported_types": ["pdf", "png"]}


def test_filetype_verdict_backfill_judged(monkeypatch):
    for bad in ("delegated", None, {}, dict(GOOD, api_key="SECRET"),
                dict(GOOD, action=["delegated"]),
                dict(GOOD, mime=S), dict(GOOD, mime="x" * 5000),
                dict(GOOD, supported="pdf"),
                dict(GOOD, supported=[S]),
                dict(GOOD, supported_types=["pdf"]),
                # action inconsistent with staged suffix facts
                dict(GOOD, action="unsupported",
                     mime="application/octet-stream")):
        monkeypatch.setattr(T, "_filetype_verdict", lambda s, b=bad: b)
        with pytest.raises(Exception) as e:
            T.filetype_action("a.pdf")
        assert "SECRET" not in str(e.value)
    monkeypatch.setattr(T, "_filetype_verdict", lambda s: dict(GOOD))
    assert T.filetype_action("a.pdf") == "delegated"
    assert T.mime_for("a.pdf") == "application/pdf"
    T.validate_suffix("a.pdf")


def test_supported_types_judged(monkeypatch):
    import src.dual_engine.knowledge_filetype_judgement as J
    for bad in ({"supported_types": "pdf"},
                {"supported": [".pdf"], "supported_types": [S]},
                {"supported": [".pdf"], "supported_types": ["png"]},
                {"supported": [".pdf"], "supported_types": ["pdf"],
                 "api_key": "SECRET"}):
        monkeypatch.setattr(J, "judge", lambda m, p, b=bad: b)
        with pytest.raises(Exception) as e:
            T.supported_types()
        assert "SECRET" not in str(e.value)
    monkeypatch.setattr(J, "judge", lambda m, p: {
        "supported": [".pdf", ".png"], "supported_types": ["pdf", "png"]})
    assert T.supported_types() == ["pdf", "png"]


def test_filename_and_suffix_judged():
    for bad in (None, 123, S, b"a.pdf", "a" * 100000 + ".pdf",
                "evil\n.pdf", "evil\x00.pdf"):
        with pytest.raises(Exception) as e:
            T.suffix_of(bad)
        assert "SECRET" not in str(e.value)
    assert T.suffix_of("a.PDF") == ".pdf"
    assert T.suffix_of("noext") == ""


def test_extract_content_shapes_judged(tmp_path, monkeypatch):
    p = tmp_path / "x.png"
    p.write_bytes(b"notpng")
    monkeypatch.setattr(T, "_filetype_verdict", lambda s: {
        "action": "image", "mime": "image/png",
        "supported": [".png"], "supported_types": ["png"]})
    for kwargs in ({"description": S}, {"description": "d" * 100000}):
        with pytest.raises(Exception) as e:
            T.extract_content(p, "x.png", **kwargs)
        assert "SECRET" not in str(e.value)
    with pytest.raises(Exception):
        T.extract_content(S, "x.png")
    out = T.extract_content(p, "x.png", description="说明")
    assert "说明" in out.text


def test_delegated_result_and_error_judged(tmp_path, monkeypatch):
    p = tmp_path / "a.pdf"
    p.write_bytes(b"x")
    monkeypatch.setattr(T, "_filetype_verdict", lambda s: dict(GOOD))
    fake = mock.Mock(text=S, file_type=["pdf"], title=S,
                     page_count="false", metadata=dict(S))
    seen = {}
    def fake_extract(path, filename, *, allow_low_quality=False):
        seen["alq"] = allow_low_quality
        return fake
    monkeypatch.setattr(T, "extract_document", fake_extract)
    with pytest.raises(Exception) as e:
        T.extract_content(p, "a.pdf", allow_low_quality="false")
    assert "SECRET" not in str(e.value)
    assert seen["alq"] is False
    fake2 = mock.Mock(text="正文", file_type="pdf", title="题",
                      page_count=2, metadata=dict(S, pages=2))
    monkeypatch.setattr(T, "extract_document",
                        lambda *a, **k: fake2)
    out = T.extract_content(p, "a.pdf", allow_low_quality=True)
    assert out.text == "正文" and out.page_count == 2
    assert "SECRET" not in repr(out.metadata)
    from src.knowledge.extractors import ExtractionError
    err = ExtractionError("SECRET detail")
    err.code = S
    err.http_status = "false"
    def boom(*a, **k):
        raise err
    monkeypatch.setattr(T, "extract_document", boom)
    with pytest.raises(T.TextExtractionError) as e:
        T.extract_content(p, "a.pdf")
    assert "SECRET" not in str(e.value)
    assert e.value.code == "extraction_failed"
    assert e.value.status == 422


def test_html_sanitize_exact_text_judged():
    class EvilStr(str):
        def __str__(self):
            raise RuntimeError("SECRET")
    for bad in (S, 123, EvilStr("<p>hi</p>"), None):
        with pytest.raises(H.HtmlSanitizeError) as e:
            H.clean_html_fragment(bad)
        assert "SECRET" not in str(e.value)
    class EvilType:
        pass
    EvilType.__name__ = "SECRET" * 100
    with pytest.raises(H.HtmlSanitizeError) as e:
        H.escape_html_text(EvilType())
    assert "SECRET" not in str(e.value)
    assert H.escape_html_text("<b>") == "&lt;b&gt;"
