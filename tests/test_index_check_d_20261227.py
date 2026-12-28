"""index-check-d 20261227 guards: shadow identity, split secret,
path alias, false stamps/meta, fingerprint budget, hit/path hooks."""
from pathlib import Path

import pytest

from src.common import index_value as iv

SECRET = "sk-" + "A" * 40


def test_shadow_identity_and_noncharacters():
    assert iv.identity_or_none("cafe\u0301") == iv.identity_or_none("caf\u00e9")
    assert iv.identity_or_none("a\u00a0b") == iv.identity_or_none("a b")
    assert iv.scope_id_or_none("cafe\u0301") == iv.scope_id_or_none("caf\u00e9")
    assert iv.identity_or_none("a\ufdd0b") is None
    assert iv.identity_or_none("a\ufffeb") is None
    assert iv.identity_or_none("\u0301\u0301") is None
    assert iv.identity_or_none("\u200d") is None
    # Legit ZWNJ name and ZWJ emoji family stay.
    assert iv.identity_or_none("\u0645\u06cc\u200c\u062e\u0648\u0627\u0647\u0645")
    assert iv.identity_or_none("\U0001f468\u200d\U0001f469\u200d\U0001f467")
    docs = iv.validated_index_docs(
        [{"doc_id": "cafe\u0301"}, {"doc_id": "caf\u00e9"}])
    assert len(docs) == 1


def test_split_secret_never_rides():
    assert iv.identity_or_none("sk- " + "A" * 40) is None
    assert iv.identity_or_none("sk-\u00a0" + "A" * 40) is None
    assert iv.query_text_or_none("sk- " + "A" * 40) is None
    assert iv.query_text_or_none("   ") is None
    assert iv.bounded_text_or_empty("sk- " + "A" * 40) == ""
    assert iv.meta_extra_or_empty({"note": "sk- " + "A" * 40}) == {}
    with pytest.raises(ValueError):
        iv.validated_index_doc({"doc_id": "d1", "title": "sk- " + "A" * 40})
    assert iv.query_text_or_none("quarterly revenue")


def test_path_key_windows_alias_and_shadow():
    assert iv.path_key_or_none("con .txt") is None
    assert iv.path_key_or_none("a/CON .txt") is None
    assert iv.path_key_or_none('a<b>c"d|e?f*g.txt') is None
    assert iv.path_key_or_none("a" * 300 + ".txt") is None
    assert iv.path_key_or_none("cafe\u0301.txt") == \
        iv.path_key_or_none("caf\u00e9.txt")
    assert iv.path_key_or_none("a/report 2026.pdf") == "a/report 2026.pdf"


def test_recorded_at_and_meta_consistency():
    assert iv.recorded_at_or_empty("9999-01-01T00:00:00Z") == ""
    assert iv.recorded_at_or_empty("0001-01-01") == ""
    assert iv.recorded_at_or_empty("2026-01-01T00:00:00+99:99") == ""
    assert iv.recorded_at_or_empty("2026-12-27T10:00:00Z") != ""
    meta = iv.judged_index_meta({
        "schema": 999999999, "watermark_seq": -5,
        "documents": 10 ** 18, "ratio": 1e308, "neg_zero": -0.0,
        "Schema": 999, "SCOPE_ID": "other",
    })
    assert "schema" not in meta
    assert "watermark_seq" not in meta
    assert "documents" not in meta
    assert "ratio" not in meta
    assert "Schema" not in meta and "SCOPE_ID" not in meta
    assert meta["neg_zero"] == 0.0
    assert str(meta["neg_zero"]) == "0.0"


def test_fingerprint_budget_and_docs_cap():
    with pytest.raises(ValueError):
        iv.fingerprint_bytes(["x" * 100000] * 200)
    assert iv.fingerprint_bytes([-0.0]) == iv.fingerprint_bytes([0.0])
    assert iv.fingerprint_bytes(["cafe\u0301"]) == \
        iv.fingerprint_bytes(["caf\u00e9"])
    with pytest.raises(ValueError):
        iv.fingerprint_bytes([SECRET])
    with pytest.raises(ValueError):
        iv.validated_index_docs([{"doc_id": "a"}], max_docs=10 ** 30)
    assert iv.fingerprint_bytes(["space1", 3, "2026-12-27", 42])


def test_hit_and_path_hooks():
    assert iv.fulltext_hit_or_none(["s"], ["d1", "ghost"], "s", 1.5) is None
    assert iv.fulltext_hit_or_none(["s"], ["d1"], "s", 1e308) is None
    assert iv.fulltext_hit_or_none(["s"], ["d1"], "s", 1.5) == ("d1", 1.5)

    class Evil:
        __module__ = "pathlib"

        def __fspath__(self):
            return "/etc/passwd"

    assert iv.path_text_or_none(Evil()) is None
    assert iv.path_text_or_none(Path("/tmp/idx")) == "/tmp/idx"

    class EvilKey(str):
        def __hash__(self):
            return hash("doc_id")

        def __eq__(self, other):
            raise AssertionError("evil eq hook ran")

    with pytest.raises(ValueError):
        iv.validated_index_doc({EvilKey("x"): "d1"})
    assert iv.judged_index_meta({EvilKey("x"): 1, "schema": 1}) == \
        {"schema": 1}
