"""DOCX XML negative tests (R11-A acceptance matrix, implemented).

Scope and honesty notes
=======================
* These tests exercise the real JARVIS extractor path
  (``extract_document`` -> ``_extract_docx`` -> python-docx -> lxml)
  with crafted ``word/document.xml`` parts inside otherwise valid
  DOCX (zip) containers.
* ``resolve_entities=False`` (python-docx parser definition) is
  expected to keep entity *references* unexpanded; the parser may
  succeed and retain an entity-reference node.  These tests therefore
  do NOT presuppose ``XMLSyntaxError``: success without the sentinel
  in the extracted output, or a controlled ``CorruptedDocument``,
  both satisfy the assertion.  The security assertion is that the
  sentinel content never enters the extracted output (and, for
  http://, that no network request is made).
* Internal-entity coverage asserts only "entity text not expanded
  into output" with a finite, controlled sample.  It does not claim
  entity-expansion / DoS resource limits are proven; declaration
  parsing and parser resource consumption are separate concerns.
* Limits: 20MB is the input file size cap; 150MB is the ZIP
  uncompressed-total cap.  They are tested separately and both must
  reject before XML parsing.
"""

from __future__ import annotations

import io
import socket
import threading
import zipfile

import pytest

from src.knowledge.extractors import (
    DEFAULT_LIMITS,
    CorruptedDocument,
    FileTooLarge,
    extract_document,
)

_W_NS = (
    'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
)
_NORMAL_TEXT = "正常正文段落"


def _docx_with_document_xml(document_xml: bytes) -> bytes:
    """Valid DOCX container whose word/document.xml is replaced."""
    from docx import Document

    document = Document()
    document.add_paragraph("placeholder")
    buffer = io.BytesIO()
    document.save(buffer)
    source = zipfile.ZipFile(io.BytesIO(buffer.getvalue()))
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        for item in source.infolist():
            data = source.read(item.filename)
            if item.filename == "word/document.xml":
                data = document_xml
            archive.writestr(item.filename, data)
    return out.getvalue()


def _document_xml(doctype: str, body_inner: str) -> bytes:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        + doctype
        + f"<w:document {_W_NS}><w:body>"
        + f"<w:p><w:r><w:t>{_NORMAL_TEXT}</w:t></w:r></w:p>"
        + body_inner
        + "</w:body></w:document>"
    ).encode("utf-8")


def _entity_paragraph(entity_ref: str) -> str:
    return f"<w:p><w:r><w:t>{entity_ref}</w:t></w:r></w:p>"


def _extract_or_corrupted(payload: bytes):
    """Return extracted text, or None on controlled CorruptedDocument.

    Any other exception propagates and fails the test: the extractor
    contract is success or CorruptedDocument, never a raw parser
    exception or a crash.
    """
    try:
        return extract_document(payload, "evil.docx").text
    except CorruptedDocument:
        return None


class _LoopbackListener:
    """Counts inbound connections; serves sentinel content if hit."""

    def __init__(self, sentinel: str) -> None:
        self.sentinel = sentinel
        self.hits = 0
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind(("127.0.0.1", 0))
        self._sock.listen(5)
        self._sock.settimeout(0.2)
        self.port = self._sock.getsockname()[1]
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._serve, daemon=True)

    def _serve(self) -> None:
        while not self._stop.is_set():
            try:
                conn, _ = self._sock.accept()
            except (socket.timeout, OSError):
                continue
            self.hits += 1
            try:
                conn.recv(4096)
                body = self.sentinel.encode("utf-8")
                conn.sendall(
                    b"HTTP/1.1 200 OK\r\nContent-Length: "
                    + str(len(body)).encode()
                    + b"\r\n\r\n"
                    + body
                )
            except OSError:
                pass
            finally:
                conn.close()

    def __enter__(self) -> "_LoopbackListener":
        self._thread.start()
        return self

    def __exit__(self, *exc) -> None:
        self._stop.set()
        self._thread.join(timeout=2)
        self._sock.close()


class TestExternalEntities:
    def test_file_entity_sentinel_never_enters_output(self, tmp_path):
        sentinel = "FILE-CANARY-SENTINEL-7f3a9c"
        canary = tmp_path / "canary.txt"
        canary.write_text(sentinel, encoding="utf-8")
        doctype = (
            '<!DOCTYPE w:document ['
            f'<!ENTITY xxe SYSTEM "file://{canary}">'
            "]>"
        )
        payload = _docx_with_document_xml(
            _document_xml(doctype, _entity_paragraph("&xxe;"))
        )
        text = _extract_or_corrupted(payload)
        if text is not None:
            assert sentinel not in text
            assert _NORMAL_TEXT in text

    def test_http_entity_makes_zero_requests(self):
        sentinel = "HTTP-CANARY-SENTINEL-51bd02"
        with _LoopbackListener(sentinel) as listener:
            doctype = (
                '<!DOCTYPE w:document ['
                f'<!ENTITY xxe SYSTEM '
                f'"http://127.0.0.1:{listener.port}/evil.txt">'
                "]>"
            )
            payload = _docx_with_document_xml(
                _document_xml(doctype, _entity_paragraph("&xxe;"))
            )
            text = _extract_or_corrupted(payload)
            assert listener.hits == 0
            if text is not None:
                assert sentinel not in text
                assert _NORMAL_TEXT in text

    def test_external_dtd_not_fetched(self):
        sentinel = "DTD-CANARY-SENTINEL-c41e77"
        with _LoopbackListener(
            f'<!ENTITY dtdent "{sentinel}">'
        ) as listener:
            doctype = (
                "<!DOCTYPE w:document SYSTEM "
                f'"http://127.0.0.1:{listener.port}/evil.dtd">'
            )
            payload = _docx_with_document_xml(
                _document_xml(doctype, _entity_paragraph("&dtdent;"))
            )
            text = _extract_or_corrupted(payload)
            assert listener.hits == 0
            if text is not None:
                assert sentinel not in text


class TestInternalEntities:
    def test_finite_internal_entity_not_expanded(self):
        # Finite, controlled sample: asserts non-expansion only.
        # This does not prove declaration-parsing resource limits.
        sentinel = "INTERNAL-EXPANSION-SENTINEL-09aa"
        doctype = (
            "<!DOCTYPE w:document ["
            f'<!ENTITY a "{sentinel}">'
            '<!ENTITY b "&a;&a;&a;&a;">'
            '<!ENTITY c "&b;&b;&b;&b;">'
            "]>"
        )
        payload = _docx_with_document_xml(
            _document_xml(doctype, _entity_paragraph("&c;"))
        )
        text = _extract_or_corrupted(payload)
        if text is not None:
            assert sentinel not in text
            assert _NORMAL_TEXT in text


class TestMalformedInputs:
    def test_corrupt_zip_container_is_corrupted_document(self):
        with pytest.raises(CorruptedDocument):
            extract_document(b"not a zip at all", "broken.docx")

    def test_malformed_xml_part_is_corrupted_document(self):
        # Valid zip container, non-well-formed word/document.xml.
        payload = _docx_with_document_xml(
            b'<?xml version="1.0"?><w:document><w:body><w:p>'
        )
        with pytest.raises(CorruptedDocument):
            extract_document(payload, "broken.docx")


class TestSizeLimits:
    def test_default_limit_values(self):
        assert DEFAULT_LIMITS.max_file_bytes == 20 * 1024 * 1024
        assert DEFAULT_LIMITS.max_uncompressed_bytes == 150 * 1024 * 1024

    def test_input_over_20mb_rejected_before_parse(self):
        payload = b"\0" * (20 * 1024 * 1024 + 1)
        with pytest.raises(FileTooLarge):
            extract_document(payload, "big.docx")

    def test_uncompressed_total_over_150mb_rejected_before_parse(self):
        # Small compressed size, >150MB uncompressed total: the cap
        # is on the uncompressed total, not the ZIP file size.
        buffer = io.BytesIO()
        chunk = b"\0" * (1024 * 1024)
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
            with archive.open("word/document.xml", "w") as entry:
                for _ in range(151):
                    entry.write(chunk)
        payload = buffer.getvalue()
        assert len(payload) < 20 * 1024 * 1024
        with pytest.raises(FileTooLarge):
            extract_document(payload, "bomb.docx")
