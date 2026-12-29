"""error-check-c 2026-12-28 guards: labelled/space-token/bidi
message, sensitive/shadow extra keys, shadow detail keys, evil
dict/str crash, garbage-prefix hiding true extra keys."""
from src.common.coded_error import CodedError
from src.common.error_value import (
    judged_error_detail, judged_error_extra, judged_error_message)

FB = "服务内部错误"


def test_message_labelled_space_token_bidi_fallback():
    for message in ("my pin is 1234", "teacher account:alice",
                    "team nu11", "credit score 750", "信用分750",
                    "magiclinkAbc123xyz", "bank_account 123456789",
                    "bad\u202egnp.exe", "zero\u200bwidth"):
        assert judged_error_message(message) == FB, message
        err = CodedError(404, "some_code", message)
        assert err.message == FB and err.detail()["message"] == FB
    for message in ("token count 5", "bank account explained",
                    "password manager notes", "重试失败，请稍后再试"):
        assert judged_error_message(message) == message


def test_extra_sensitive_shadow_labelled_dropped():
    out = judged_error_extra({
        "bank_account": "123456", "pin_code": "1234",
        "magic_link": "x", "credit_score": 750,
        "author": "alice", "4uthor": "mallory", "hint": "重试",
        "count": 3, "token_count": 5})
    assert out == {"author": "alice", "hint": "重试",
                   "count": 3, "token_count": 5}
    out = judged_error_extra({
        "note": "my pin is 1234", "who": "teacher account:alice",
        "team": "team nu11", "ok": "token count 5",
        "nested": {"ssh_key": "SECRET", "bank_account": "1",
                   "hint": "ok"}})
    assert out == {"ok": "token count 5", "nested": {"hint": "ok"}}


def test_detail_shadow_keys_and_labelled():
    assert judged_error_detail({
        "code": "x_code", "message": "文案",
        "【code】": "evil_code", "Code": "evil2",
        "【message】": "evil3", "author": "alice",
        "4uthor": "mallory", "bank_account": "123"}) == {
        "code": "x_code", "message": "文案", "author": "alice"}
    assert judged_error_detail({
        "code": "x_code", "message": "my pin is 1234"}) == {
        "code": "x_code", "message": FB}


def test_evil_dict_str_never_crash():
    class EvilDict(dict):
        def get(self, k, d=None):
            raise RuntimeError("SECRET")

        def items(self):
            raise RuntimeError("SECRET")

    assert judged_error_detail(
        EvilDict(code="x_code", message="文案")) == {
        "code": "internal_error", "message": FB}

    class EvilStr(str):
        def strip(self):
            raise RuntimeError("SECRET")

    assert judged_error_message(EvilStr("文案")) == FB


def test_garbage_prefix_does_not_hide_true_extra():
    big = {f"junk{i}": None for i in range(16)}
    big["hint"] = "重试"
    assert judged_error_extra(big) == {"hint": "重试"}


def test_extra_generic_key_value_fields_retained_clean_only():
    assert judged_error_extra({"key": "value"}) == {"key": "value"}
    assert judged_error_extra(
        {"field": "email", "value": "not-an-email"}) == {
        "field": "email", "value": "not-an-email"}
    assert judged_error_extra({"key": "my pin is 1234"}) == {}
