"""index-check-c guard: secret/unsafe identity, scope folding,
fake stamps, hit score crash, meta/search consistency."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.common import index_value as iv

S = "sk-" + "a" * 40


def test_secret_unsafe_identity_faces():
    assert iv.identity_or_none(S) is None
    assert iv.task_name_or_none(S) is None
    assert iv.source_or_none(S) is None
    assert iv.scope_id_or_none(S) is None
    assert iv.identity_or_none("alice\u202eadmin") is None
    assert iv.identity_or_none("alice\u200b") is None
    assert iv.identity_or_none("alice\ud800") is None
    assert iv.identity_or_none(" alice ") == "alice"
    assert iv.identity_or_none(" " * 5000 + "alice") is None
    assert iv.sha256_or_none(" " * 5000 + "a" * 64) is None
    assert iv.bounded_text_or_empty(S) == ""
    assert iv.query_text_or_none(S) is None
    assert iv.fingerprint_text_or_none("abc\u202edef") is None
    assert iv.meta_extra_or_empty({"k": "v\u202eevil"}) == {}
    # legitimate shapes survive
    assert iv.identity_or_none("doc-123") == "doc-123"
    assert iv.task_name_or_none("weekly report") == "weekly report"
    assert iv.query_text_or_none("quarterly revenue") is not None


def test_scope_folding_and_doc_faces():
    assert iv.scope_id_or_none(" alice") == "alice"
    assert iv.scope_id_or_none("alice ") == "alice"
    assert iv.scope_id_or_none("") == ""
    for bad in ({"doc_id": S}, {"doc_id": "d", "title": S},
                {"doc_id": "d", "title": "t\u202eevil"},
                {"doc_id": "d", "body": "b\ud800x"}):
        try:
            iv.validated_index_doc(bad)
            raise AssertionError(bad)
        except ValueError:
            pass
    ok = iv.validated_index_doc(
        {"doc_id": "d1", "title": "Report", "body": "line1\nline2"})
    assert ok["group_id"] == "d1"


def test_recorded_at_and_path_key():
    assert iv.recorded_at_or_empty("2026-99-99T99:99:99Z") == ""
    assert iv.recorded_at_or_empty("0000-00-00") == ""
    assert iv.recorded_at_or_empty("2026-02-30") == ""
    assert iv.recorded_at_or_empty("2026-12-27T10:00:00Z") != ""
    assert iv.path_key_or_none("%2e%2e/%2e%2e/etc/passwd") is None
    assert iv.path_key_or_none("a/b:c") is None
    assert iv.path_key_or_none("CON") is None
    assert iv.path_key_or_none("a/file. ") is None
    assert iv.path_key_or_none("a/report.pdf") == "a/report.pdf"


def test_hit_score_and_meta_bounded():
    assert iv.fulltext_hit_or_none(["s"], ["d"], "s", 10 ** 400) is None
    assert iv.fulltext_hit_or_none(["s"], ["d"], "s", -5) is None
    assert iv.fulltext_hit_or_none(["s"], ["d"], "s", 1.5) == ("d", 1.5)
    big = {f"k{i}": i for i in range(200000)}
    assert len(iv.meta_extra_or_empty(big)) <= 64


def test_fulltext_meta_and_status_consistency():
    from src.common import fulltext_search as fs
    with tempfile.TemporaryDirectory() as td:
        idx = fs.ScopedFullTextIndex(os.path.join(td, "root"), " alice ")
        assert idx._scope_id == "alice"
        # planted symlink scope dir must not be written through
        os.makedirs(os.path.join(td, "root"), exist_ok=True)
        outside = os.path.join(td, "outside")
        os.makedirs(outside)
        os.symlink(outside, idx.directory)
        try:
            idx.rebuild([{"doc_id": "d", "title": "t", "body": "b"}],
                        "fp1")
            raise AssertionError("symlink scope dir accepted")
        except Exception:
            pass
        assert os.listdir(outside) == []
