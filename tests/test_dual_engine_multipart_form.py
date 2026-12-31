"""Multipart-form judgement sole authority is the TS core
(dual205 A): src/common/multipart_form.py judges through
sidecar/src/multipart-form-judgement.ts via the resident
test transport injected in conftest; only typed facts
(phase, presence/kind facts, content-type character-class
skeleton) cross IPC -- field names, filenames, values and
content-type text never do -- and a core outage fails
closed. requests-toolbelt encoding stays local.
"""
from __future__ import annotations

import pytest

import src.dual_engine.multipart_form_judgement as contract
from src.common.multipart_form import (
    MultipartField,
    content_disposition_header,
    encode_multipart_form,
)


def test_encode_plain_and_file_fields():
    body, ctype = encode_multipart_form([
        MultipartField("title", "hello"),
        MultipartField("file", b"data", filename="a.txt",
                       content_type="text/plain; charset=utf-8"),
    ])
    assert b"hello" in body
    assert b"data" in body
    assert ctype.startswith("multipart/form-data; boundary=")


def test_refusals_verbatim():
    with pytest.raises(ValueError, match="multipart 字段集为空"):
        encode_multipart_form([])
    with pytest.raises(ValueError, match="非法 multipart 字段名"):
        encode_multipart_form([MultipartField('a"b', "x")])
    with pytest.raises(ValueError, match="必须是 str/bytes"):
        encode_multipart_form([MultipartField("a", 42)])  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="非法 multipart filename"):
        encode_multipart_form([
            MultipartField("a", "x", filename="a\x00b")])
    with pytest.raises(ValueError, match="非法 multipart content_type"):
        encode_multipart_form([
            MultipartField("a", "x", content_type="text/plain\r\nX: y")])
    with pytest.raises(ValueError, match="非法 filename"):
        content_disposition_header("a\x00b")
    assert content_disposition_header('a"b%c') == \
        'form-data; filename="a%22b%25c"'


def test_core_unavailable_fails_closed(monkeypatch):
    def down(*args, **kw):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(contract.SidecarUnavailableError):
        encode_multipart_form([MultipartField("a", "x")])
    with pytest.raises(contract.SidecarUnavailableError):
        content_disposition_header("a.txt")
