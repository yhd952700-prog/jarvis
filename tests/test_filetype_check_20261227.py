"""filetype-check 20261227: extractor dispatch + image branch judging."""
import pytest

import src.ai.knowledge.text as T
from src.knowledge import extractors as E

S = {"api_key": "SECRET"}


class Evil(str):
    def __str__(self):
        raise RuntimeError("SECRET hook")
    __hash__ = str.__hash__


def test_extract_dispatch_filename_source_judged():
    for bad_name in (None, 123, S, b"a.txt", Evil("a.txt"),
                     "a" * 100000 + ".txt", "evil\n.txt"):
        with pytest.raises(Exception) as e:
            E.extract_document(b"hello", bad_name)
        assert "SECRET" not in str(e.value)
    for bad_src in (None, 123, S, ["x"], Evil("a.txt")):
        with pytest.raises(Exception) as e:
            E.extract_document(bad_src, "a.txt")
        assert "SECRET" not in str(e.value)
    # huge unsupported suffix never echoed unbounded
    with pytest.raises(Exception) as e:
        E.extract_document(b"hello", "a." + "y" * 5000)
    assert len(str(e.value)) < 500
    assert E.extract_document(b"hello", "a.txt").text == "hello"
    assert E.extract_document(bytearray(b"hi"), "a.md").text == "hi"


def test_extract_limits_and_flags_judged():
    for field, bad in (("max_file_bytes", float("inf")),
                       ("max_file_bytes", "false"),
                       ("max_file_bytes", -1),
                       ("max_file_bytes", True),
                       ("max_extracted_chars", float("nan")),
                       ("max_garbled_ratio", float("inf")),
                       ("pdf_page_timeout_seconds", "x")):
        lim = E.ExtractionLimits()
        object.__setattr__(lim, field, bad)
        # garbage cap reads the factory default, never crashes/opens
        assert E.extract_document(b"hello", "a.txt", limits=lim).text == "hello"
    with pytest.raises(Exception):
        E.extract_document(b"hello", "a.txt", limits=S)
    # explicit small cap still honoured
    with pytest.raises(Exception):
        E.extract_document(b"x" * 200, "a.txt",
                           limits=E.ExtractionLimits(max_file_bytes=100))
    # allow_low_quality only true True
    garbled = ("�" * 30 + "a" * 10).encode()
    with pytest.raises(Exception):
        E.extract_document(garbled, "a.txt", allow_low_quality="false")
    assert E.extract_document(garbled, "a.txt",
                              allow_low_quality=True).text
    # garbage callbacks never ride into dispatch
    assert E.extract_document(b"hello", "a.txt", on_page=S,
                              cancel_event=S).text == "hello"


def test_attachment_rows_judged():
    lim = E.ExtractionLimits()
    sections, records = E._attachment_sections(
        [(S, b"hello"), ("a" * 100000 + ".txt", b"hello"),
         (Evil("a.txt"), b"hello"), ("a.txt", S), "bare", ("ok.txt", b"hi")],
        lim, False, 0)
    blob = repr(sections) + repr(records)
    assert "SECRET" not in blob
    assert len(blob) < 5000
    assert any("hi" in s for s in sections)
    assert E._attachment_sections("a.txt", lim, False, 0) == ([], [])


def test_image_branch_bounded_and_neutral(tmp_path, monkeypatch):
    monkeypatch.setattr(T, "_filetype_verdict", lambda s: {
        "action": "image", "mime": "image/png",
        "supported": [".png"], "supported_types": ["png"]})
    big = tmp_path / "big.png"
    big.write_bytes(b"\x89PNG" + b"x" * (21 * 1024 * 1024))
    with pytest.raises(T.TextExtractionError) as e:
        T.extract_content(big, "big.png")
    assert e.value.status == 413
    for bad_path in (tmp_path, tmp_path / "nope.png"):
        with pytest.raises(T.TextExtractionError) as e:
            T.extract_content(bad_path, "x.png")
        assert str(tmp_path) not in str(e.value)
    small = tmp_path / "s.png"
    small.write_bytes(b"not an image")
    assert T.extract_content(small, "s.png").file_type == "png"


def test_text_extraction_error_shape_judged():
    err = T.TextExtractionError(S, code=S, status="false")
    assert "SECRET" not in str(err)
    assert err.code == "extraction_failed"
    assert err.status == 422
    ok = T.TextExtractionError("不支持", code="unsupported_file_type",
                               status=415)
    assert (str(ok), ok.code, ok.status) == ("不支持", "unsupported_file_type", 415)
