"""task-check-e guards: namespace/alias ids, split secret, mapping."""
from src.common import task_value as tv

TOK = "A" * 24


def test_id_namespace_alias_encoded_refused():
    for bad in ("agent:alice", "human/alice", "human:alice",
                "owner:alice", "agent.alice", "CON", "con.txt",
                "nul", "COM1", "alice.", "CON:ads",
                "alice::$DATA", "alice%3aads", "%2e%2e%2falice",
                "a/b", "../alice", "alice:", ":alice",
                "\u0301alice", "null", "global_legacy"):
        assert tv.task_id_text(bad) == "", bad
    for good in ("task-1", "llama3:8b", "read:docs", "café",
                 "中文任务", "task-1.0", "a@b.com", "mary-ann",
                 "console", "auxiliary", "system"):
        assert tv.task_id_text(good) == good, good


def test_text_separator_split_secret_and_leading_mark():
    for sep in "_@#+=~%;!*":
        assert tv.task_text(f"sk{sep}-" + TOK) == "", sep
    for sep in "@#+=~%;!*":
        assert tv.task_text(f"s{sep}k-" + TOK) == "", sep
    assert tv.task_text("\u0301hello") == ""
    assert tv.task_text("café résumé") == "café résumé"
    assert tv.task_text("review the task list") == \
        "review the task list"


def test_mapping_secret_values_and_negative_zero():
    out = tv.task_mapping({
        "title": "sk-" + TOK,
        "nested": {"note": "sk_-" + TOK},
        "rows": ["sk-" + TOK, "open"],
        "agent:alice": 1,
        "x": -0.0,
        "status": "open",
    })
    assert TOK not in repr(out)
    assert "agent:alice" not in out
    assert out["status"] == "open"
    assert out["rows"][1] == "open"
    assert str(out["x"]) == "0.0"


def test_key_text_namespace_falls_back():
    assert tv.task_key_text("agent:alice", "unknown") == "unknown"
    assert tv.task_key_text("open", "unknown") == "open"
