"""document-check 续批 b guards: evil subclasses/sensitive variants/bounds."""
from __future__ import annotations

import pytest

from src.common.document_value import (
    clean_document_chunk,
    clean_document_row,
    judged_document_cell,
    judged_document_id,
    judged_document_sequence,
    judged_document_text,
    judged_document_title,
)
from src.documents.generate import generate_pdf, generate_pptx, generate_xlsx
from src.gateway.documents import PdfRequest, _filename, _validated_space_id


class EvilStr(str):
    def strip(self, *a):
        raise RuntimeError("secret-strip-hook")

    def __len__(self):
        raise RuntimeError("secret-len-hook")


class EvilDict(dict):
    def get(self, *a):
        raise RuntimeError("secret-get-hook")


class EvilList(list):
    def __iter__(self):
        raise RuntimeError("secret-iter-hook")


class EvilInt(int):
    def __str__(self):
        raise RuntimeError("secret-int-hook")


def test_evil_subclasses_never_run_hooks():
    for fn in (judged_document_title, judged_document_text,
               judged_document_cell):
        with pytest.raises((TypeError, ValueError)) as ei:
            fn(EvilStr("hi"))
        assert "secret" not in str(ei.value)
    with pytest.raises((TypeError, ValueError)):
        judged_document_cell(EvilInt(5))
    with pytest.raises((TypeError, ValueError)):
        judged_document_sequence(EvilList([1]), "x")
    assert judged_document_id(EvilStr("d1")) is None
    assert clean_document_row(EvilDict(document_id="d1")) is None
    assert clean_document_chunk(EvilDict(text="hi")) is None
    assert _filename(EvilStr("hi"), "pdf") == "document.pdf"
    with pytest.raises(ValueError):
        _validated_space_id(None, EvilStr("global"))
    with pytest.raises((TypeError, ValueError)) as ei:
        generate_xlsx([EvilDict(name="s", rows=[[1]])])
    assert "secret" not in str(ei.value)
    with pytest.raises((TypeError, ValueError)) as ei:
        generate_pdf("T", EvilList(["p"]))
    assert "secret" not in str(ei.value)
    with pytest.raises((TypeError, ValueError)) as ei:
        generate_xlsx(EvilList([{"name": "s", "rows": [[1]]}]))
    assert "secret" not in str(ei.value)
    with pytest.raises((TypeError, ValueError)) as ei:
        generate_pptx("T", EvilList([{"title": "s"}]))
    assert "secret" not in str(ei.value)


def test_sensitive_key_variants_never_ride():
    row = clean_document_row({
        "document_id": "d1", "accessToken": "S1", "Api-Key": "S2",
        "APIKEY": "S3", "refreshToken": "S4", "keep": 1,
        "nested": {"access_token": "S5", "ok": 2},
    })
    assert "S1" not in str(row) and "S5" not in str(row)
    assert row["keep"] == 1 and row["nested"] == {"ok": 2}
    chunk = clean_document_chunk({"text": "hi", "Password": "S6"})
    assert "S6" not in str(chunk)


def test_huge_numbers_rejected_not_crash_500():
    with pytest.raises(ValueError):
        judged_document_cell(10 ** 100000)
    with pytest.raises(ValueError):
        judged_document_cell(10 ** 400)
    with pytest.raises(ValueError):
        judged_document_text(10 ** 100000)
    with pytest.raises(ValueError):
        judged_document_title(10 ** 100000)
    with pytest.raises(ValueError):
        generate_xlsx([{"name": "s", "rows": [[10 ** 400]]}])
    # Normal numbers still work.
    assert judged_document_cell(123456789) == 123456789
    assert judged_document_text(42) == "42"


def test_read_cleaning_bounded_and_id_judged():
    row = clean_document_row({"document_id": "d1", "title": "x" * 500000})
    assert len(str(row)) <= 110000
    chunk = clean_document_chunk({"text": "x" * 500000})
    assert len(str(chunk)) <= 110000
    assert judged_document_id("x" * 500000) is None
    assert judged_document_id("a\nb") is None
    assert judged_document_id(" d1 ") == "d1"


def test_gateway_request_string_bounds():
    with pytest.raises(Exception):
        PdfRequest(title="t", paragraphs=["x" * 5001])
    with pytest.raises(Exception):
        PdfRequest(title="t", table=[["x" * 5001]])
    with pytest.raises(Exception):
        PdfRequest(title="t", table=[["a"] * 33])
    ok = PdfRequest(title="t", paragraphs=["x" * 5000],
                    table=[["a"] * 32])
    assert len(ok.paragraphs[0]) == 5000
