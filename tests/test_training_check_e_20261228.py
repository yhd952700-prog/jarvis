"""training-check-e guards: synonym secret / PII training leak,
wrapped shadow keys, wrapped/leet vocabulary, wrapped/namespace
identity, wrapped/leet harvest role, answer duplicate across
the exam wall and garbage-prefix exam rows."""
from src.ai.distill import sanitize_text
from src.ai.distill_finetune import (
    exam_items_from_heldout, export_dataset, split_train_heldout)
from src.common.distill_value import (
    CATEGORY_LABELS, category_or_none, level_or_none,
    row_or_none, training_example_or_none, training_role_or_none)

BASE = dict(example_id="ex-1", category="summary",
            question="How to summarise a report clearly?",
            answer="Read it, note key points, write a short summary.",
            classification="internal")


def _row(**kw):
    row = dict(BASE)
    row.update(kw)
    return row


class _Fake:
    def __init__(self, rows):
        self._rows = rows

    def list_examples(self, limit=100000):
        return list(self._rows)


def test_synonym_secret_and_pii_never_train_or_export():
    for bad in ("magic_link abcdef123456", "invite_code abcdef123456",
                "reset_code abcdef123456", "p@ssword abcdef123456",
                "voter id: ABC123456", "取件码：123456",
                "身份证号：110101199001011234"):
        assert training_example_or_none(
            _row(question=f"Help with {bad} please?")) is None, bad
        assert training_example_or_none(
            _row(answer=f"Answer uses {bad} and finishes.")) is None, bad
        assert sanitize_text(f"Help with {bad}")[1] >= 1, bad
    leak = _row(question="Help magic_link abcdef123456?",
                answer="Use reset_code abcdef123456 done.")
    assert export_dataset(_Fake([leak]))["count"] == 0
    assert split_train_heldout(_Fake([leak])) == {
        "train": [], "heldout": []}
    assert exam_items_from_heldout([leak]) == []
    # prose keeps
    assert training_example_or_none(_row(
        question="Password manager tips, token count is 3?")) is not None
    assert sanitize_text("password manager tips, token count is 3") == (
        "password manager tips, token count is 3", 0)


def test_wrapped_shadow_keys_are_second_payload():
    for key in ("[classification]", "«classification»",
                "classification。", "[category]", "question。"):
        row = _row()
        row[key] = "sensitive"
        assert training_example_or_none(row) is None, key
    assert training_example_or_none(_row()) is not None


def test_wrapped_leet_vocabulary_reads_true_word():
    assert level_or_none("[sensitive]") == "sensitive"
    assert level_or_none("«sensitive»") == "sensitive"
    assert level_or_none("机密级") == "sensitive"
    assert level_or_none("绝密") == "sensitive"
    assert level_or_none("top_secret") == "sensitive"
    assert level_or_none("[internal]") == "internal"
    assert category_or_none("[summary]", CATEGORY_LABELS) == "summary"
    assert category_or_none("summ@ry", CATEGORY_LABELS) == "summary"
    assert category_or_none("5ummary", CATEGORY_LABELS) == "summary"
    assert category_or_none("nonsense", CATEGORY_LABELS) is None


def test_wrapped_namespace_identity_refused():
    for bad in ("[ex-1]", "ex-1。", "subject:alice", "login:alice",
                "magic_link abc123", "身份证号：110101199001011234"):
        assert training_example_or_none(
            _row(example_id=bad)) is None, bad
    assert training_example_or_none(_row(example_id="ex-1")) is not None
    stock = _row(teacher="voter id: ABC123456", source_kind="manual",
                 source_id="s1", classification_assumed=False,
                 redactions=0, origin_trace="", created_at=1.0,
                 category_label="资料摘要")
    assert row_or_none(stock, CATEGORY_LABELS, CATEGORY_LABELS,
                       ("public", "internal", "sensitive")) is None


def test_harvest_role_wrapped_leet_and_exam_garbage_prefix():
    assert training_role_or_none("[user]") == "user"
    assert training_role_or_none("us3r") == "user"
    assert training_role_or_none("user。") == "user"
    assert training_role_or_none("[assistant]") == "assistant"
    assert training_role_or_none("ass1stant") == "assistant"
    assert training_role_or_none("system") is None
    items = exam_items_from_heldout([None] * 100000 + [_row()])
    assert len(items) == 1


def test_answer_duplicate_never_crosses_exam_wall():
    rows = [_row(example_id=f"ex-{i}",
                 question=f"Question {i} about topic {i}?",
                 answer="Same exact answer text here.")
            for i in range(10)]
    split = split_train_heldout(_Fake(rows))
    assert len(split["train"]) + len(split["heldout"]) == 1
    assert len(exam_items_from_heldout(rows)) == 1
    assert export_dataset(_Fake(rows))["count"] == 1
