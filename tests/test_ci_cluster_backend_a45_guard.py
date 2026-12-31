"""Backend A45 guards: QP numeric-KV ambiguity, eval summary
sqlite Row producer, labelled training answer refusal."""
import sqlite3


def test_qp_numeric_kv_value_not_decoded_away():
    from src.common.leak_scan import scan_text
    from src.common.redaction import leak_violations, redact_text

    for raw in ("parent_id=42", "root_id=42", "depth=42"):
        cleaned = redact_text(raw)
        assert "parent_id" not in cleaned
        assert "root_id" not in cleaned
        assert "depth" not in cleaned
        assert leak_violations(cleaned) == []
    # Benign numeric KV keeps its separator and value.
    assert redact_text("count=42") == "count=42"
    # Real QP label evasion still decodes and masks / scans.
    assert "hunter2" not in redact_text("pass=77ord=hunter2")
    assert "hunter2" not in redact_text("passwor=64 hunter2")
    assert scan_text("pass=77ord=hunter2")


def test_eval_summary_counts_stored_rows():
    import src.evaluation.llm_eval as le

    def connect():
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.execute(
            "CREATE TABLE llm_eval_scores(created_at TEXT,space_id TEXT,"
            "metric TEXT,value REAL,dataset TEXT,model TEXT,actor TEXT)")
        conn.executemany(
            "INSERT INTO llm_eval_scores VALUES('t',?,?,?,'','','')",
            [("a", "m", 1.0), ("alice", "m", 0.0), ("l", "m", 1.0)])
        conn.commit()
        return conn

    original = le._connect
    le._connect = connect
    try:
        out = le.eval_summary(visible_space_ids="alice")
    finally:
        le._connect = original
    assert out["total"] == 1
    assert out["by_metric"][0]["avg"] == 0.0


def test_labelled_training_answer_refused_even_if_secret_shaped():
    from src.common.distill_value import training_example_or_none

    row = dict(example_id="ex-1", category="summary",
               question="How to summarise a report clearly?",
               answer="Use pin code 1234 to finish.",
               classification="internal", created_at=1700000000)
    assert training_example_or_none(row) is None
    row["answer"] = "Bank account explained, pin count is 3."
    assert training_example_or_none(row) is not None
