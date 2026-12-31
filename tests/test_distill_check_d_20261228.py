"""distill-check-d guard: residual shapes judged fail-closed
(distill_value sole authority; label pattern delegates to payload,
filler delegates to path, identity delegates to catalog/principal)."""
import sqlite3

import pytest

from src.ai.distill import (
    ExampleStore, ingest_example, normalize_level, sanitize_text)
from src.common import distill_value as dv

S = "abcdefgh12345678"
LEVELS = ("public", "internal", "sensitive")


@pytest.fixture()
def store(tmp_path):
    return ExampleStore(str(tmp_path / "d.db"))


def test_leet_synonym_variant_secret_label_never_stored(store):
    for shaped in (f"p@ssword: {S}", f"s3cret={S}", f"t0ken: {S}",
                   f"api-k3y: {S}", f"reset_code={S}",
                   f"magic_link={S}", f"token\u2236 {S}",
                   f"password\u02f8 {S}"):
        assert dv.secret_shaped(shaped), shaped
        assert dv.meta_text(shaped) is None, shaped
        cleaned, hits = sanitize_text(f"what {shaped}")
        assert S not in cleaned and hits >= 1, shaped
    # Ordinary prose keeps.
    assert sanitize_text("password manager tips, token count is 3") == (
        "password manager tips, token count is 3", 0)
    assert dv.meta_text("seed:teacher-claude") == "seed:teacher-claude"
    out = ingest_example(store, question=f"what p@ssword: {S}",
                         answer="hello answer", category="briefing")
    assert out["stored"] is True
    assert S not in str(store.list_examples())


def test_filler_meta_and_bidi_body_never_stored(store):
    assert dv.meta_text("alice\u17b4\u17b5") is None
    assert dv.meta_text("\u17b4\u17b5") is None
    assert dv.meta_text("alice smith") == "alice smith"
    assert dv.body_text("hello \u202eevil world") is None
    assert dv.body_text("hello \u200eworld") is None
    assert dv.body_text("hello \ufff9world") is None
    assert dv.body_text("hello cafe\u0301 world") is not None
    out = ingest_example(store, question="hello \u202eevil q",
                         answer="hello answer", category="briefing")
    assert out["stored"] is False
    out = ingest_example(store, question="hello q hello",
                         answer="hello answer", category="briefing",
                         teacher="\u17b4\u17b5")
    assert out["stored"] is False


def test_row_identity_second_spelling_never_served(store):
    base = dict(category="briefing", question="hello q hello",
                answer="hello answer", classification="internal",
                created_at=2000)
    for bad_id in ("alice;bob", "alice|bob", "=61lice", "%61lice",
                   "alice\u3002bob", "alice\u2044bob", "\u00abnull\u00bb"):
        row = dict(base, example_id=bad_id)
        assert dv.row_or_none(row, dv.CATEGORY_LABELS,
                              dv.CATEGORY_LABELS, LEVELS) is None, bad_id
    row = dict(base, example_id="ex-abc123")
    assert dv.row_or_none(row, dv.CATEGORY_LABELS,
                          dv.CATEGORY_LABELS, LEVELS) is not None
    conn = sqlite3.connect(store.db_path)
    conn.execute(
        "INSERT INTO distill_examples VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        ("alice;bob", "briefing", "hello q hello", "hello answer",
         "", "", "", "internal", 0, 0, "", 2000))
    conn.commit(); conn.close()
    assert store.get("alice;bob") is None
    assert store.list_examples() == []


def test_shadow_keys_never_second_payload():
    tr = dict(example_id="ex1", category="briefing",
              question="hello q hello", answer="hello answer",
              classification="internal")
    assert dv.training_example_or_none(tr) is not None
    for shadow in ("classific&#97;tion", "c&#97;tegory",
                   "quest&#105;on", "classification\u17b4",
                   "=63lassification"):
        bad = dict(tr)
        bad[shadow] = "sensitive"
        assert dv.training_example_or_none(bad) is None, shadow
    row = dict(tr, created_at=2000)
    row["classific&#97;tion"] = "sensitive"
    assert dv.row_or_none(row, dv.CATEGORY_LABELS,
                          dv.CATEGORY_LABELS, LEVELS) is None


def test_variant_leet_level_and_category_read_true(store):
    assert normalize_level("sensitive\u3002") == "sensitive"
    assert normalize_level("s3nsitive") == "sensitive"
    assert normalize_level("sensitiv=65") == "sensitive"
    assert dv.category_or_none("briefing\u3002",
                               dv.CATEGORY_LABELS) == "briefing"
    out = ingest_example(store, question="hello q hello",
                         answer="hello answer", category="briefing",
                         classification="sensitive\u3002")
    assert out["stored"] is False
    assert out["reason"] == "sensitive_never_stored"
    assert normalize_level("nonsense") is None
