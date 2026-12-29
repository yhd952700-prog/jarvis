"""task-check-i guards: QP secret in mapping values, garbage list
prefix, encoded vocabulary/keys/owners, token_count kept."""
from src.common.task_value import (
    goal_http_parts, owners_list, task_key_text, task_mapping)

QP = "=73k-" + "a" * 24


def test_qp_secret_mapping_values_drop():
    out = task_mapping({"note": QP, "a": {"note": QP},
                        "b": [QP, "ok"], "prose": "a=20b prose",
                        "chips": "fish & chips"})
    assert out["note"] is None
    assert out["a"]["note"] is None
    assert "ok" in out["b"] and QP not in out["b"]
    assert out["prose"] == "a=20b prose"
    assert out["chips"] == "fish & chips"


def test_garbage_list_prefix_hides_no_real_row():
    secret = "sk-" + "a" * 24
    out = task_mapping({"items": [secret] * 10000 + ["real"]})
    assert "real" in out["items"]
    assert secret not in out["items"]


def test_encoded_vocabulary_reads_true_word():
    assert task_key_text("compl&#101;ted", "") == "completed"
    assert task_key_text("compl%65ted", "") == "completed"
    assert task_key_text("compl=65ted", "") == "completed"
    assert task_key_text("&#97;lice", "fb") == "alice"
    assert task_key_text("alice;bob", "fb") == "fb"
    exc = type("E", (Exception,), {
        "status_code": 400, "code": "bad&#95;input",
        "detail": "x"})()
    assert goal_http_parts(exc)[1] == "bad_input"
    assert owners_list("&#97;lice", ["bob"]) == ["alice", "bob"]


def test_lone_encoded_mapping_key_reads_true_field():
    out = task_mapping({"n&#97;me": "x", "stat&#117;s": "completed",
                        "a": {"n&#97;me": "y"}, "ok": 1})
    assert out["name"] == "x"
    assert out["status"] == "completed"
    assert out["a"]["name"] == "y"
    both = task_mapping({"name": "a", "n&#97;me": "b"})
    assert both == {"name": "a"}
    sens = task_mapping({"api&#95;key": "x", "=61pi_key": "y",
                         "ok": 1})
    assert sens == {"ok": 1}


def test_token_count_keeps_sensitive_synonyms_drop():
    out = task_mapping({"token_count": 3, "author": "me",
                        "country_code": "HK",
                        "database_url": "x", "connection_string": "y"})
    assert out == {"token_count": 3, "author": "me",
                   "country_code": "HK"}


def test_completion_encoded_status_counts_completed():
    from src.dual_engine.task_dimensions import _status_codes
    codes = _status_codes(
        ["compl&#101;ted", "completed", "failed"],
        "completed", "failed", "cancelled", {"open"})
    assert codes == [0, 0, 1]
