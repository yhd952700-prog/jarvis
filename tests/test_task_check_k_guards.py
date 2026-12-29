"""task-check-k guards: bare email, mapping PII, leet shadow
keys, wrapped grouping key, nonascii namespace owners, goal
code/status shadow spellings."""
from src.common.task_value import (
    goal_http_parts, owners_list, task_id_text, task_key_text,
    task_mapping, task_text)


def test_bare_email_identity_keeps():
    assert task_id_text("alice@example.com") == "alice@example.com"
    assert task_id_text("a@b.com") == "a@b.com"
    assert task_text("alice@example.com") == "alice@example.com"
    assert task_key_text("alice@example.com", "fb") == \
        "alice@example.com"
    # Labelled email text still refuses.
    assert task_text("邮箱：alice@example.com") == ""


def test_labelled_pii_rides_no_mapping_value():
    out = task_mapping({
        "a": "身份证号：110101199001011234",
        "b": {"note": "手机号：13800138000"},
        "c": ["voter id: AB123456", "ok"],
        "d": "credit score: 750",
        "e": "信用分：750",
        "prose": "password manager review",
        "mail": "alice@example.com"})
    assert out["a"] is None
    assert out["b"]["note"] is None
    assert out["c"][0] is None and out["c"][1] == "ok"
    assert out["d"] is None and out["e"] is None
    assert out["prose"] == "password manager review"
    assert out["mail"] == "alice@example.com"


def test_leet_shadow_duplicate_keys_one_identity():
    out = task_mapping({"author": "a", "4uthor": "b",
                        "auth0r": "c", "enabled": True,
                        "en4bled": False, "note_text": 1,
                        "notetext": 2, "token_count": 5})
    assert out["author"] == "a"
    assert "4uthor" not in out and "auth0r" not in out
    assert out["enabled"] is True and "en4bled" not in out
    assert out["note_text"] == 1 and out["notetext"] == 2
    assert out["token_count"] == 5
    nested = task_mapping({"o": {"author": "a", "4uthor": "b"}})
    assert nested == {"o": {"author": "a"}}


def test_wrapped_grouping_key_reads_bare():
    for spelling in ("[alice]", "«alice»", "(alice)",
                     "alice•", "alice。"):
        assert task_key_text(spelling, "fb") == "alice"
    assert task_key_text("alice", "fb") == "alice"
    assert task_key_text("alice&ampbob", "unassigned") == \
        "unassigned"


def test_nonascii_namespace_owners_refused():
    owners = owners_list(
        "human密alice",
        ["role😀bob", "agent€carol", "alice密bob", "dave",
         "alice@example.com"])
    assert owners == ["alice@example.com", "alice密bob", "dave"]


def test_goal_code_status_shadow_spellings():
    class Exc(Exception):
        pass
    for code in ("[bad_request]", "bad_request。",
                 "b4d_request", "«bad_request»"):
        exc = Exc()
        exc.status_code = 400
        exc.code = code
        exc.detail = "msg"
        assert goal_http_parts(exc) == (400, "bad_request", "msg")
    exc = Exc()
    exc.status_code = "４００"
    exc.code = "bad_request"
    exc.detail = "msg"
    assert goal_http_parts(exc)[0] == 400
