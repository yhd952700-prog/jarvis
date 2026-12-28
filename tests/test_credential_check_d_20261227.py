"""credential-check-d guards: residual exact/secret/unbounded shapes."""
from src.common import credential_value as cv

SECRET_SHAPED = "sk-" + "a" * 40


def test_identity_invisible_shadow_and_secret_refused():
    for bad in ("alice\u200b", "alice\u202e", "alice\u034f",
                "alice\ufe0f", "alice\u2028bob", "alice\ufffe",
                "\u0301\u0301", SECRET_SHAPED):
        assert cv.principal_or_empty(bad) == "", repr(bad)
        assert cv.vault_name_or_empty(bad) == "", repr(bad)
    # NFC/NFD and Zs spellings fold to one identity.
    assert cv.principal_or_empty("cafe\u0301") == "caf\u00e9"
    assert cv.principal_or_empty("alice\u00a0bob") == "alice bob"
    # Legitimate names keep working (ZWNJ, nested vault name).
    assert cv.principal_or_empty("alice") == "alice"
    assert cv.vault_name_or_empty("connctr/github") == "connctr/github"
    assert cv.permissions_or_empty(
        ["admin\u200b", "admin", " admin ", SECRET_SHAPED]) == ["admin"]


def test_cap_garbage_and_padding_bounded():
    assert cv.session_text_or_empty("alice", cap="x") == ""
    assert cv.session_text_or_empty("a" * 100000, cap=10 ** 9) == ""
    assert cv.session_text_or_empty("alice", cap=-1) == ""
    assert cv.session_text_or_empty(" " * 100000 + "alice") == ""
    # Token text stays secret-shaped-legitimate.
    assert cv.session_text_or_empty(SECRET_SHAPED, 8192) == SECRET_SHAPED


def test_timeout_giant_int_and_loopback_port_zero():
    assert cv.login_timeout_or_none(10 ** 400) is None
    assert cv.login_timeout_or_none(5) == 5.0
    assert cv.loopback_base_or_empty("http://127.0.0.1:0") == ""
    assert cv.loopback_base_or_empty("http://127.0.0.1:8080") == \
        "http://127.0.0.1:8080"
    assert cv.loopback_base_or_empty("http://2130706433") == ""


def test_json_finite_bounded_depth():
    assert cv.json_object_no_dup_or_none('{"a":1e999}') is None
    assert cv.json_object_no_dup_or_none(
        '{"a":"' + "x" * 2000000 + '"}') is None
    assert cv.json_object_no_dup_or_none(
        '{"a":' * 200 + "1" + "}" * 200) is None
    assert cv.json_object_no_dup_or_none('{"a":1,"a":2}') is None
    assert cv.json_object_no_dup_or_none('{"a":[1,2.5,"x"]}') == \
        {"a": [1, 2.5, "x"]}


def test_plain_body_no_alias():
    body = {"a": {"b": 1}, "lst": [1]}
    out = cv.plain_body_or_empty(body)
    out["a"]["b"] = 99
    out["lst"].append(2)
    assert body == {"a": {"b": 1}, "lst": [1]}


def test_payload_saved_at_and_client_judged():
    base = {"version": 1, "principal": "alice", "secret": "pw"}
    out = cv.auto_login_payload_or_none(
        {**base, "saved_at": "banana", "client": SECRET_SHAPED}, 1)
    assert out["saved_at"] == "" and out["client"] == "desktop"
    out = cv.auto_login_payload_or_none(
        {**base, "saved_at": "2999-01-01T00:00:00+0000"}, 1)
    assert out["saved_at"] == ""
    out = cv.auto_login_payload_or_none(
        {**base, "saved_at": "2026-12-27T10:00:00-0800"}, 1)
    assert out["saved_at"] == "2026-12-27T10:00:00-0800"
    assert cv.auto_login_payload_or_none(
        {**base, "principal": "alice\u200b"}, 1) is None


def test_secret_and_data_dir_invisible_refused():
    assert cv.secret_or_empty("\u200b" * 8) == ""
    assert cv.secret_or_empty("pw\x00abc") == ""
    assert cv.secret_or_empty("correct horse") == "correct horse"
    assert cv.data_dir_or_none("/tmp/x\n/etc") is None
    assert cv.data_dir_or_none("/tmp/\u202eevil") is None
    assert cv.data_dir_or_none("/tmp/jarvis-data") == "/tmp/jarvis-data"
