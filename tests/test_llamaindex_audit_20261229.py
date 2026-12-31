from src.common.ingest_value import (
    document_ingest_may_run, judged_document_ingest)

H1 = "a" * 64
H2 = "0123456789abcdef" * 4


def test_new_document_ingests():
    assert judged_document_ingest("doc-1", H1, None) == "ingest_new"
    assert document_ingest_may_run("doc-1", H1, None) is True


def test_unchanged_document_skips():
    # Same content hash as stored: re-embedding wastes cost and can
    # duplicate nodes; skip, never re-ingest.
    assert judged_document_ingest("doc-1", H1, H1) == "skip_unchanged"
    assert judged_document_ingest("doc-1", H1.upper(), H1) == "skip_unchanged"
    assert document_ingest_may_run("doc-1", H1, H1) is False


def test_changed_document_reingests():
    assert judged_document_ingest("doc-1", H2, H1) == "reingest_changed"
    assert document_ingest_may_run("doc-1", H2, H1) is True


def test_garbage_never_guesses():
    for args in [("", H1, None), (None, H1, None), (123, H1, None),
                 ("doc 1", H1, None), ("doc-1", "short", None),
                 ("doc-1", "z" * 64, None), ("doc-1", None, None),
                 ("doc-1", H1, "garbage"), ("doc-1", H1, 123),
                 ("doc-1", H1, ""), (True, H1, None)]:
        assert judged_document_ingest(*args) is None
        assert document_ingest_may_run(*args) is False
